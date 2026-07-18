import json
import time
from pathlib import Path
import urllib.request

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

LIVE_API_URL = "http://127.0.0.1:8000/api/metrics"
ARCHITECTURE_IMAGE = Path(__file__).resolve().parents[1] / "assets" / "architecture_overview.svg"


def fetch_live_metrics():
    try:
        with urllib.request.urlopen(LIVE_API_URL, timeout=1) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return {"status": "online", "payload": payload}
    except Exception as exc:
        return {"status": "fallback", "error": str(exc)}


st.set_page_config(page_title="Architecture Overview", layout="wide")

st.title("🏗️ SDN Architecture View")
st.caption("This page presents the Mininet → ONOS → Pyswarms system design and reflects the current telemetry state from the local API.")

live_feed = fetch_live_metrics()

if live_feed["status"] == "online":
    payload = live_feed["payload"]
    pso_ga = payload.get("pso_ga", {})
    mininet = payload.get("mininet", {})

    st.success("Live telemetry connected")
    st.image(str(ARCHITECTURE_IMAGE), caption="Architecture of the simulated SDN resilience control loop")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("PSO-GA Fitness", f"{pso_ga.get('fitness_score', '--'):.2f}" if isinstance(pso_ga.get('fitness_score'), (int, float)) else "--")
    col2.metric("Avg Latency", f"{pso_ga.get('avg_latency_ms', '--'):.2f}" if isinstance(pso_ga.get('avg_latency_ms'), (int, float)) else "--")
    col3.metric("Packet Loss", f"{pso_ga.get('avg_packet_loss_percent', '--'):.4f}%" if isinstance(pso_ga.get('avg_packet_loss_percent'), (int, float)) else "--")
    col4.metric("Mininet Std Dev", f"{mininet.get('std_latency_ms', '--'):.2f}" if isinstance(mininet.get('std_latency_ms'), (int, float)) else "--")

    st.markdown("### Live Interaction Zones")
    left, center, right = st.columns(3)

    with left:
        st.markdown("**Telemetry Feed**")
        st.write("Receives the local JSON snapshot and keeps the dashboard synchronized.")
        st.info("Source: `realtime_comparison_dashboard.py`")

    with center:
        st.markdown("**Mininet / ONOS Cycle**")
        st.write("The simulated data plane produces latency and loss behavior for the controller policy layer.")
        st.info("Status: active simulation path")

    with right:
        st.markdown("**Pyswarms Optimization**")
        st.write("Weights are adjusted and the best route is selected based on the current telemetry values.")
        st.info("Status: route-search active")

    st.markdown("### Current API Snapshot")
    st.json(payload)
else:
    st.warning("Live API is unavailable. The architecture page is shown in fallback mode.")
    st.image(str(ARCHITECTURE_IMAGE), caption="Architecture of the simulated SDN resilience control loop")
    st.write(live_feed["error"])
