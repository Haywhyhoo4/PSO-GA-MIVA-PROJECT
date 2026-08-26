import json
from pathlib import Path
import urllib.request
from urllib.parse import urlencode
import sys

import pandas as pd
import streamlit as st

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from live_backend import LOCAL_LIVE_SOURCE

try:
    from streamlit_autorefresh import st_autorefresh
except ImportError:
    st_autorefresh = None

REPORT_COPY_PATH = Path(__file__).resolve().parents[1] / "data" / "pso_ga_sdn_statistics.json"
SOURCE_REPORT_PATH = Path(__file__).resolve().parents[2] / "pso_ga_statistics" / "output" / "pso_ga_sdn_statistics.json"
LIVE_API_URL = "http://127.0.0.1:8000/api/metrics"
REFRESH_INTERVAL_MS = 2000
SCENARIO_OPTIONS = (
    "Normal Operations",
    "DDoS Attack on Data_Center_1",
    "Fiber Cut on Backup_Trunk",
)


@st.cache_data
def load_report(report_path: str) -> dict:
    with open(report_path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def fetch_live_report(status: str, w1: float, w2: float):
    try:
        query_string = urlencode({"status": status, "w1": f"{w1:.4f}", "w2": f"{w2:.4f}"})
        with urllib.request.urlopen(f"{LIVE_API_URL}?{query_string}", timeout=1) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return {"status": "online", "payload": payload.get("statistics_report", {}), "scenario": payload.get("scenario")}
    except Exception as exc:
        payload = LOCAL_LIVE_SOURCE.get_latest(status, w1, w2)
        return {
            "status": "online",
            "payload": payload.get("statistics_report", {}),
            "scenario": payload.get("scenario"),
            "data_source": "local_fallback",
            "api_error": str(exc),
        }


st.set_page_config(page_title="PSO-GA Statistics", layout="wide")

if st_autorefresh is not None:
    st_autorefresh(interval=REFRESH_INTERVAL_MS, key="statistics_live_refresh")

st.title("📊 PSO-GA SDN Statistical Report")
st.caption("This page uses the generated JSON statistics report from the PSO-GA SDN analysis workflow and presents it as a dashboard-ready table.")

if not REPORT_COPY_PATH.exists() and SOURCE_REPORT_PATH.exists():
    REPORT_COPY_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_COPY_PATH.write_text(SOURCE_REPORT_PATH.read_text(encoding="utf-8"), encoding="utf-8")

status_value = st.session_state.get("active_status", SCENARIO_OPTIONS[0])
w1_value = float(st.session_state.get("active_w1", 0.6))
w2_value = float(st.session_state.get("active_w2", 0.4))
live_report = fetch_live_report(status_value, w1_value, w2_value)
if live_report["status"] == "online":
    summary = live_report["payload"]
    if live_report.get("data_source") == "local_fallback":
        data_source = f"In-app analytics fallback ({live_report.get('scenario', '--')})"
    else:
        data_source = f"Live API feed ({live_report.get('scenario', '--')})"
else:
    report_path = str(REPORT_COPY_PATH if REPORT_COPY_PATH.exists() else SOURCE_REPORT_PATH)
    summary = load_report(report_path)
    data_source = "Copied JSON fallback"

route_summary_df = pd.DataFrame.from_dict(summary.get("route_summary", {}), orient="index")
route_summary_df = route_summary_df.reset_index().rename(columns={"index": "route"})

overall_metric_df = pd.DataFrame(
    [
        {
            "status": summary.get("status"),
            "best_path": summary.get("best_path"),
            "mean_latency_ms": summary.get("overall_mean_latency_ms"),
            "median_latency_ms": summary.get("overall_median_latency_ms"),
            "std_latency_ms": summary.get("overall_std_latency_ms"),
            "variance_latency_ms": summary.get("overall_variance_latency_ms"),
            "mean_packet_loss_percent": summary.get("overall_mean_packet_loss_percent"),
            "route_entropy": summary.get("route_entropy"),
            "latency_loss_correlation": summary.get("latency_loss_correlation"),
            "outlier_count": summary.get("outlier_count"),
        }
    ]
)

st.info(f"The data in this page is linked to {data_source}.")

if st.button("Refresh statistics table"):
    st.cache_data.clear()
    st.rerun()

metric_cols = st.columns(5)
metric_cols[0].metric("Best Path", summary.get("best_path", "--"))
metric_cols[1].metric("Entropy", f"{summary.get('route_entropy', '--'):.4f}" if isinstance(summary.get("route_entropy"), (int, float)) else "--")
metric_cols[2].metric("Latency Correlation", f"{summary.get('latency_loss_correlation', '--'):.4f}" if isinstance(summary.get("latency_loss_correlation"), (int, float)) else "--")
metric_cols[3].metric("Outlier Count", summary.get("outlier_count", 0))
metric_cols[4].metric("Status", summary.get("status", "--"))

st.subheader("Route-Level Statistics Table")
st.dataframe(route_summary_df, width="stretch")

st.subheader("Overall Statistics Snapshot")
st.dataframe(overall_metric_df, width="stretch")

with st.expander("View raw JSON report"):
    st.json(summary)
