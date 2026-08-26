import json
import urllib.request
from urllib.parse import urlencode

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from live_backend import LOCAL_LIVE_SOURCE

try:
    from streamlit_autorefresh import st_autorefresh
except ImportError:
    st_autorefresh = None


st.set_page_config(page_title="Mininet-ONOS SDN Resilience Dashboard", layout="wide")

LIVE_API_URL = "http://127.0.0.1:8000/api/metrics"
REFRESH_INTERVAL_MS = 2000
SCENARIO_OPTIONS = (
    "Normal Operations",
    "DDoS Attack on Data_Center_1",
    "Fiber Cut on Backup_Trunk",
)

if st_autorefresh is not None:
    st_autorefresh(interval=REFRESH_INTERVAL_MS, key="live_api_refresh")

PATHS = {
    "Path A (Via Data_Center_1)": ["Core_Switch", "Data_Center_1", "Edge_Router"],
    "Path B (Via Data_Center_2)": ["Core_Switch", "Data_Center_2", "Edge_Router"],
    "Path C (Direct Fiber Link)": ["Core_Switch", "Backup_Trunk", "Edge_Router"],
    "Path D (Legacy MPLS Mesh)": ["Core_Switch", "Old_Gateway", "Edge_Router"],
}


def fetch_live_metrics(status: str, w1: float, w2: float):
    try:
        query_string = urlencode({"status": status, "w1": f"{w1:.4f}", "w2": f"{w2:.4f}"})
        request_url = f"{LIVE_API_URL}?{query_string}"
        with urllib.request.urlopen(request_url, timeout=1) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return {"status": "online", "payload": payload}
    except Exception as exc:
        payload = LOCAL_LIVE_SOURCE.get_latest(status, w1, w2)
        return {
            "status": "online",
            "payload": payload,
            "data_source": "local_fallback",
            "api_error": str(exc),
        }


def render_live_snapshot(live_feed):
    if live_feed["status"] != "online":
        return

    payload = live_feed["payload"]
    pso_ga = payload.get("pso_ga", {})
    mininet = payload.get("mininet", {})

    st.markdown("### 🛰️ Live Network Snapshot")
    snapshot_cols = st.columns(4)
    snapshot_cols[0].metric("PSO-GA Fitness", f"{pso_ga.get('fitness_score', '--'):.2f}" if isinstance(pso_ga.get('fitness_score'), (int, float)) else "--")
    snapshot_cols[1].metric("Avg Latency", f"{pso_ga.get('avg_latency_ms', '--'):.2f}" if isinstance(pso_ga.get('avg_latency_ms'), (int, float)) else "--")
    snapshot_cols[2].metric("Packet Loss", f"{pso_ga.get('avg_packet_loss_percent', '--'):.4f}%" if isinstance(pso_ga.get('avg_packet_loss_percent'), (int, float)) else "--")
    snapshot_cols[3].metric("Mininet Std Dev", f"{mininet.get('std_latency_ms', '--'):.2f}" if isinstance(mininet.get('std_latency_ms'), (int, float)) else "--")


def render_live_analytics(live_feed):
    if live_feed["status"] != "online":
        payload = LOCAL_LIVE_SOURCE.get_latest(
            st.session_state.active_status,
            float(st.session_state.active_w1),
            float(st.session_state.active_w2),
        )
        live_feed = {
            "status": "online",
            "payload": payload,
            "data_source": "local_fallback",
        }

    payload = live_feed["payload"]
    analytics = payload.get("live_analytics", {})
    statistics = payload.get("statistics_report", {})
    telemetry_rows = analytics.get("telemetry_rows", [])
    telemetry_df = pd.DataFrame(telemetry_rows)

    st.markdown("### 📊 Live Network Analytics")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Fitness Score", f"{analytics.get('fitness_score', 0):.2f}")
    m2.metric("Estimated Latency", f"{analytics.get('latency', 0):.2f} ms")
    m3.metric("Packet Loss", f"{analytics.get('packet_loss', 0):.4f}%")
    m4.metric("Anomaly Count", analytics.get("anomaly_count", 0))

    st.markdown("### 🧠 Statistical Interpretation")
    st.write(f"- Entropy Estimate: **{analytics.get('entropy', 0):.4f}**")
    st.write(f"- Variance of Packet Loss: **{analytics.get('variance', 0):.6f}**")
    st.write(f"- Active Scenario: **{payload.get('scenario', '--')}**")
    st.write(f"- Latest Refresh Cycle: **{payload.get('refresh_index', 0)}**")

    st.markdown("### 📈 Optimization Convergence")
    fig, ax = plt.subplots(figsize=(6, 3))
    cost_history = analytics.get("cost_history", [])
    ax.plot(range(1, len(cost_history) + 1), cost_history, marker="o", color="#1E88E5", linewidth=2)
    ax.set_title("Pyswarms-Inspired Convergence")
    ax.set_xlabel("Iteration")
    ax.set_ylabel("Objective Cost")
    ax.grid(True, linestyle="--", alpha=0.6)
    st.pyplot(fig)

    if not telemetry_df.empty:
        latency_curve = telemetry_df.pivot(index="trial", columns="path", values="latency")
        packet_loss_curve = (telemetry_df.assign(packet_loss_percent=telemetry_df["packet_loss"] * 100)
            .pivot(index="trial", columns="path", values="packet_loss_percent"))

        st.markdown("### 📉 Moving Curves")
        curve_left, curve_right = st.columns(2)
        with curve_left:
            st.caption("Latency by route and trial")
            st.line_chart(latency_curve)
        with curve_right:
            st.caption("Packet loss by route and trial")
            st.line_chart(packet_loss_curve)

        st.markdown("### 🗂️ Live Telemetry Snapshot")
        telemetry_df["packet_loss_percent"] = (telemetry_df["packet_loss"] * 100).round(4)
        st.dataframe(
            telemetry_df[["path", "trial", "status", "latency", "packet_loss_percent", "route_score"]]
            .sort_values(["path", "trial"]),
            width="stretch",
        )

    route_summary = statistics.get("route_summary", {})
    if route_summary:
        st.markdown("### 📚 Live Route Statistics")
        route_summary_df = pd.DataFrame.from_dict(route_summary, orient="index").reset_index().rename(columns={"index": "route"})
        st.dataframe(route_summary_df, width="stretch")

    anomaly_rows = analytics.get("anomaly_rows", [])
    if anomaly_rows:
        st.warning("Anomaly signatures detected in the live telemetry stream.")
        st.dataframe(pd.DataFrame(anomaly_rows), width="stretch")


st.title("🛡️ Mininet-ONOS Statistical SDN Optimisation Dashboard")
st.subheader("Enterprise Resilience Simulation using Mininet, ONOS, Pyswarms, Pandas, and scikit-learn")
st.markdown("---")

if "active_status" not in st.session_state:
    st.session_state.active_status = SCENARIO_OPTIONS[0]
if "active_w1" not in st.session_state:
    st.session_state.active_w1 = 0.6
if "active_w2" not in st.session_state:
    st.session_state.active_w2 = 0.4

st.sidebar.header("🛠️ Simulation Control Center")
st.sidebar.write("The live dashboard now uses the local API as its source of truth.")
st.sidebar.write("Telemetry, curves, telemetry tables, and route statistics refresh automatically every 2 seconds.")
selected_status = st.sidebar.selectbox(
    "Select Network Security State",
    SCENARIO_OPTIONS,
    index=SCENARIO_OPTIONS.index(st.session_state.active_status),
)
selected_w1 = st.sidebar.slider("Latency Weight (w1)", 0.0, 1.0, float(st.session_state.active_w1), 0.05)
selected_w2 = st.sidebar.slider("Packet Loss Weight (w2)", 0.0, 1.0, float(st.session_state.active_w2), 0.05)
trigger_btn = st.sidebar.button("🚀 Trigger Mininet-ONOS Re-routing", type="primary")

if trigger_btn:
    st.session_state.active_status = selected_status
    st.session_state.active_w1 = selected_w1
    st.session_state.active_w2 = selected_w2
    st.rerun()

st.sidebar.markdown("### Emulator Assumptions")
st.sidebar.write("- Mininet acts as the programmable data-plane emulator.")
st.sidebar.write("- ONOS is treated as the SDN controller orchestrator.")
st.sidebar.write("- Pyswarms performs continuous route-weight optimisation.")
st.sidebar.write("- Real-time telemetry is analysed with pandas and scikit-learn.")

live_feed = fetch_live_metrics(
    st.session_state.active_status,
    float(st.session_state.active_w1),
    float(st.session_state.active_w2),
)

col_left, col_right = st.columns([1, 2])

with col_left:
    payload = live_feed.get("payload", {}) if isinstance(live_feed, dict) else {}
    status_text = payload.get("scenario", st.session_state.active_status)
    st.markdown(f"### Current Status: `{status_text}`")
    if live_feed.get("data_source") == "local_fallback":
        st.info("Deployment mode: using in-app analytics fallback because localhost APIs are not reachable on Streamlit Cloud.")
    st.caption(
        f"Active weights: latency={st.session_state.active_w1:.2f}, packet_loss={st.session_state.active_w2:.2f}"
    )
    st.markdown("### 🔍 Simulated Topology")
    for name, route in PATHS.items():
        st.write(f"**{name}:** {' -> '.join(route)}")

    render_live_snapshot(live_feed)
    if live_feed["status"] == "online":
        analytics = live_feed["payload"].get("live_analytics", {})
        success_message = "In-app optimisation loop is running"
        if live_feed.get("data_source") != "local_fallback":
            success_message = "Live optimisation loop is running from the local API"
        st.success(success_message)
        st.metric("Selected Path", analytics.get("best_path", "--"))
        st.metric("Execution Time", f"{analytics.get('execution_time_ms', 0):.2f} ms")
    else:
        st.warning("The dashboard could not initialize its analytics state.")

with col_right:
    render_live_analytics(live_feed)
