import json
import time
import urllib.request

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.ensemble import IsolationForest
from pyswarms.single.global_best import GlobalBestPSO

try:
    from streamlit_autorefresh import st_autorefresh
except ImportError:
    st_autorefresh = None


st.set_page_config(page_title="Mininet-ONOS SDN Resilience Dashboard", layout="wide")

LIVE_API_URL = "http://127.0.0.1:8000/api/metrics"
REFRESH_INTERVAL_MS = 2000

if st_autorefresh is not None:
    st_autorefresh(interval=REFRESH_INTERVAL_MS, key="live_api_refresh")

PATHS = {
    "Path A (Via Data_Center_1)": ["Core_Switch", "Data_Center_1", "Edge_Router"],
    "Path B (Via Data_Center_2)": ["Core_Switch", "Data_Center_2", "Edge_Router"],
    "Path C (Direct Fiber Link)": ["Core_Switch", "Backup_Trunk", "Edge_Router"],
    "Path D (Legacy MPLS Mesh)": ["Core_Switch", "Old_Gateway", "Edge_Router"],
}


def get_mininet_statistics(path_name: str, status: str, samples: int = 10) -> pd.DataFrame:
    rows = []
    for attempt in range(samples):
        if status == "DDoS Attack on Data_Center_1" and "Data_Center_1" in PATHS[path_name]:
            latency = np.random.uniform(250, 450)
            packet_loss = np.random.uniform(0.12, 0.35)
        elif status == "Fiber Cut on Backup_Trunk" and "Backup_Trunk" in PATHS[path_name]:
            latency = np.random.uniform(500, 999)
            packet_loss = np.random.uniform(0.90, 1.00)
        else:
            latency = np.random.uniform(15, 45)
            packet_loss = np.random.uniform(0.001, 0.015)

        rows.append(
            {
                "path": path_name,
                "latency": latency,
                "packet_loss": packet_loss,
                "status": status,
                "trial": attempt + 1,
            }
        )

    return pd.DataFrame(rows)


def shannon_entropy(series: pd.Series) -> float:
    probabilities = series.value_counts(normalize=True)
    return float(-(probabilities * np.log2(probabilities)).sum())


def run_pso_optimization(status: str, w1: float, w2: float):
    telemetry_frames = []
    for path_name in PATHS:
        telemetry_frames.append(get_mininet_statistics(path_name, status, samples=12))

    telemetry = pd.concat(telemetry_frames, ignore_index=True)
    telemetry["route_score"] = (w1 * telemetry["latency"]) + (w2 * (telemetry["packet_loss"] * 1000))

    latency_values = telemetry["latency"].to_numpy(dtype=float)
    loss_values = telemetry["packet_loss"].to_numpy(dtype=float)

    def objective(weights):
        weights = np.asarray(weights, dtype=float)
        if weights.ndim == 1:
            weights = weights.reshape(1, -1)

        w_latency = weights[:, 0][:, None]
        w_loss = weights[:, 1][:, None]

        particle_costs = (w_latency * latency_values[None, :]) + (w_loss * (loss_values[None, :] * 1000))
        return particle_costs.mean(axis=1)

    optimizer = GlobalBestPSO(
        n_particles=10,
        dimensions=2,
        options={"c1": 0.5, "c2": 0.3, "w": 0.9},
    )
    cost, pos = optimizer.optimize(objective, iters=8)

    weighted_score = telemetry["route_score"]
    best_row = telemetry.loc[weighted_score.idxmin()]
    cost_history = [float(value) for value in np.asarray(optimizer.cost_history).flatten()]

    return {
        "best_path": best_row["path"],
        "fitness_score": round(float(best_row["route_score"]), 2),
        "latency": round(float(best_row["latency"]), 2),
        "packet_loss": round(float(best_row["packet_loss"] * 100), 4),
        "optimizer_weights": [round(float(pos[0]), 4), round(float(pos[1]), 4)],
        "telemetry_frame": telemetry,
        "cost_history": cost_history,
        "entropy": round(shannon_entropy(telemetry["path"]), 4),
        "variance": round(float(telemetry["packet_loss"].var()), 6),
    }


def detect_anomaly(telemetry: pd.DataFrame):
    features = telemetry[["latency", "packet_loss"]]
    model = IsolationForest(contamination=0.15, random_state=42)
    model.fit(features)
    predictions = model.predict(features)
    anomaly_mask = predictions == -1
    return anomaly_mask.sum(), telemetry.loc[anomaly_mask]


def fetch_live_metrics():
    try:
        with urllib.request.urlopen(LIVE_API_URL, timeout=1) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return {"status": "online", "payload": payload}
    except Exception as exc:
        return {"status": "fallback", "error": str(exc)}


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


st.title("🛡️ Mininet-ONOS Statistical SDN Optimisation Dashboard")
st.subheader("Enterprise Resilience Simulation using Mininet, ONOS, Pyswarms, Pandas, and scikit-learn")
st.markdown("---")

st.sidebar.header("🛠️ Simulation Control Center")
network_status = st.sidebar.selectbox(
    "Select Network Security State",
    ("Normal Operations", "DDoS Attack on Data_Center_1", "Fiber Cut on Backup_Trunk"),
)

w1 = st.sidebar.slider("Latency Weight (w1)", 0.0, 1.0, 0.6)
w2 = st.sidebar.slider("Packet Loss Weight (w2)", 0.0, 1.0, 0.4)

st.sidebar.markdown("### Emulator Assumptions")
st.sidebar.write("- Mininet acts as the programmable data-plane emulator.")
st.sidebar.write("- ONOS is treated as the SDN controller orchestrator.")
st.sidebar.write("- Pyswarms performs continuous route-weight optimisation.")
st.sidebar.write("- Real-time telemetry is analysed with pandas and scikit-learn.")

live_feed = fetch_live_metrics()

if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "last_anomaly_count" not in st.session_state:
    st.session_state.last_anomaly_count = 0
if "last_anomaly_rows" not in st.session_state:
    st.session_state.last_anomaly_rows = pd.DataFrame()
if "last_elapsed_ms" not in st.session_state:
    st.session_state.last_elapsed_ms = None

col_left, col_right = st.columns([1, 2])

with col_left:
    st.markdown(f"### Current Status: `{network_status}`")
    st.markdown("### 🔍 Simulated Topology")
    for name, route in PATHS.items():
        st.write(f"**{name}:** {' -> '.join(route)}")

    render_live_snapshot(live_feed)

    trigger_btn = st.button("🚀 Trigger Mininet-ONOS Re-routing", type="primary")

    if trigger_btn:
        with st.spinner("Running ONOS-informed Mininet telemetry + Pyswarms optimisation..."):
            start_time = time.time()
            result = run_pso_optimization(network_status, w1, w2)
            anomaly_count, anomaly_rows = detect_anomaly(result["telemetry_frame"])
            elapsed_ms = round((time.time() - start_time) * 1000, 2)

        st.session_state.last_result = result
        st.session_state.last_anomaly_count = anomaly_count
        st.session_state.last_anomaly_rows = anomaly_rows
        st.session_state.last_elapsed_ms = elapsed_ms

        st.success("✅ ONOS re-routing simulation complete")
        st.metric("Selected Path", result["best_path"])
        st.metric("Execution Time", f"{elapsed_ms} ms")

if st.session_state.last_result is not None:
    result = st.session_state.last_result
    anomaly_count = st.session_state.last_anomaly_count
    anomaly_rows = st.session_state.last_anomaly_rows
    elapsed_ms = st.session_state.last_elapsed_ms

    with col_right:
        st.markdown("### 📊 Live Network Analytics")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Fitness Score", f"{result['fitness_score']:.2f}")
        m2.metric("Estimated Latency", f"{result['latency']:.2f} ms")
        m3.metric("Packet Loss", f"{result['packet_loss']:.4f}%")
        m4.metric("Anomaly Count", anomaly_count)

        st.markdown("### 🧠 Statistical Interpretation")
        st.write(f"- Entropy Estimate: **{result['entropy']:.4f}**")
        st.write(f"- Variance of Packet Loss: **{result['variance']:.6f}**")
        st.write("- Anomaly Trigger: " + ("Detected" if anomaly_count > 0 else "No anomaly detected"))

        st.markdown("### 📈 Optimization Convergence")
        fig, ax = plt.subplots(figsize=(6, 3))
        ax.plot(range(1, len(result["cost_history"]) + 1), result["cost_history"], marker="o", color="#1E88E5", linewidth=2)
        ax.set_title("Pyswarms Convergence")
        ax.set_xlabel("Iteration")
        ax.set_ylabel("Objective Cost")
        ax.grid(True, linestyle="--", alpha=0.6)
        st.pyplot(fig)

        st.markdown("### 🗂️ Telemetry Snapshot")
        st.dataframe(result["telemetry_frame"].sort_values(["path", "trial"]))

        if anomaly_count > 0:
            st.warning("🚨 Anomaly signatures detected. ONOS policy recommendation: isolate route and re-route traffic.")
            st.dataframe(anomaly_rows)
else:
    with col_right:
        st.info("👈 Select a security scenario and click the button to run the Mininet-ONOS live telemetry simulation.")
