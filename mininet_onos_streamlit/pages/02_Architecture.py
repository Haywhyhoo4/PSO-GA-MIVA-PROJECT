import json
import urllib.request
from pathlib import Path

import streamlit as st

try:
    from streamlit_autorefresh import st_autorefresh
except ImportError:
    st_autorefresh = None

LIVE_API_URL = "http://127.0.0.1:8000/api/metrics"
ARCHITECTURE_IMAGE = Path(__file__).resolve().parents[1] / "assets" / "architecture_overview.svg"
REFRESH_INTERVAL_MS = 2000


def fetch_live_metrics():
    try:
        with urllib.request.urlopen(LIVE_API_URL, timeout=1) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return {"status": "online", "payload": payload}
    except Exception as exc:
        return {"status": "fallback", "error": str(exc)}


st.set_page_config(page_title="Architecture Overview", layout="wide")

if st_autorefresh is not None:
    st_autorefresh(interval=REFRESH_INTERVAL_MS, key="architecture_live_refresh")

st.title("🏗️ SDN Architecture View")
st.caption("This page presents the Mininet → ONOS → Pyswarms control loop and mirrors the current live telemetry state from the local API.")

live_feed = fetch_live_metrics()

if live_feed["status"] == "online":
    payload = live_feed["payload"]
    pso_ga = payload.get("pso_ga", {})
    mininet = payload.get("mininet", {})
    analytics = payload.get("live_analytics", {})

    st.success("Live telemetry connected")
    st.image(str(ARCHITECTURE_IMAGE), caption="Architecture of the simulated SDN resilience control loop")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("PSO-GA Fitness", f"{pso_ga.get('fitness_score', '--'):.2f}" if isinstance(pso_ga.get('fitness_score'), (int, float)) else "--")
    c2.metric("Avg Latency", f"{pso_ga.get('avg_latency_ms', '--'):.2f}" if isinstance(pso_ga.get('avg_latency_ms'), (int, float)) else "--")
    c3.metric("Packet Loss", f"{pso_ga.get('avg_packet_loss_percent', '--'):.4f}%" if isinstance(pso_ga.get('avg_packet_loss_percent'), (int, float)) else "--")
    c4.metric("Mininet Std Dev", f"{mininet.get('std_latency_ms', '--'):.2f}" if isinstance(mininet.get('std_latency_ms'), (int, float)) else "--")

    st.caption(f"Active scenario: {payload.get('scenario', '--')} | Best live route: {analytics.get('best_path', '--')}")

    st.markdown("### Live Interaction Zones")
    left, middle, right = st.columns(3)

    with left:
        st.markdown("**Telemetry Feed**")
        st.write("Receives the local JSON snapshot and keeps the dashboard synchronized.")

    with middle:
        st.markdown("**Mininet / ONOS Cycle**")
        st.write("The simulated data plane produces latency and loss behavior for the controller policy layer.")

    with right:
        st.markdown("**Pyswarms Optimization**")
        st.write("Searches route weights and returns the best route recommendation from the current telemetry values.")

    st.markdown("### Live Interaction Summary")
    summary_left, summary_right = st.columns(2)
    with summary_left:
        st.metric("Anomaly Count", analytics.get("anomaly_count", 0))
        st.metric("Entropy", f"{analytics.get('entropy', 0):.4f}")
    with summary_right:
        st.metric("Packet-Loss Variance", f"{analytics.get('variance', 0):.6f}")
        st.metric("Refresh Cycle", payload.get("refresh_index", 0))

    st.markdown("### Current API Snapshot")
    st.json(payload)
else:
    st.warning("Live API is unavailable. The architecture page is shown in fallback mode.")
    st.image(str(ARCHITECTURE_IMAGE), caption="Architecture of the simulated SDN resilience control loop")
    st.write(live_feed["error"])
