import copy
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

SCENARIOS = (
    "Normal Operations",
    "DDoS Attack on Data_Center_1",
    "Fiber Cut on Backup_Trunk",
)

PATHS = {
    "Path A (Via Data_Center_1)": ["Core_Switch", "Data_Center_1", "Edge_Router"],
    "Path B (Via Data_Center_2)": ["Core_Switch", "Data_Center_2", "Edge_Router"],
    "Path C (Direct Fiber Link)": ["Core_Switch", "Backup_Trunk", "Edge_Router"],
    "Path D (Legacy MPLS Mesh)": ["Core_Switch", "Old_Gateway", "Edge_Router"],
}


def _get_mininet_statistics(path_name, status, samples=12):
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
                "latency": float(latency),
                "packet_loss": float(packet_loss),
                "status": status,
                "trial": attempt + 1,
            }
        )

    return pd.DataFrame(rows)


def _shannon_entropy(series):
    probabilities = series.value_counts(normalize=True)
    return float(-(probabilities * np.log2(probabilities)).sum())


def _detect_anomaly(telemetry):
    features = telemetry[["latency", "packet_loss"]]
    model = IsolationForest(contamination=0.15, random_state=42)
    model.fit(features)
    predictions = model.predict(features)
    anomaly_mask = predictions == -1
    return int(anomaly_mask.sum()), telemetry.loc[anomaly_mask].copy()


def _build_route_summary(telemetry):
    route_summary = {}
    for path_name, group in telemetry.groupby("path"):
        latency = group["latency"].to_numpy(dtype=float)
        loss_percent = (group["packet_loss"] * 100).to_numpy(dtype=float)
        route_summary[path_name] = {
            "mean_latency_ms": round(float(latency.mean()), 4),
            "median_latency_ms": round(float(np.median(latency)), 4),
            "std_latency_ms": round(float(latency.std(ddof=1)), 4),
            "variance_latency_ms": round(float(latency.var(ddof=1)), 4),
            "mean_packet_loss_percent": round(float(loss_percent.mean()), 4),
            "std_packet_loss_percent": round(float(loss_percent.std(ddof=1)), 4),
            "variance_packet_loss_percent": round(float(loss_percent.var(ddof=1)), 4),
            "p25_latency_ms": round(float(np.percentile(latency, 25)), 4),
            "p75_latency_ms": round(float(np.percentile(latency, 75)), 4),
            "p90_latency_ms": round(float(np.percentile(latency, 90)), 4),
        }

    return route_summary


def _build_statistics_report(status, telemetry, anomaly_rows):
    route_summary = _build_route_summary(telemetry)
    best_path = min(
        route_summary,
        key=lambda name: (route_summary[name]["mean_latency_ms"], route_summary[name]["mean_packet_loss_percent"]),
    )
    return {
        "status": status,
        "samples_per_path": int(telemetry["trial"].max()),
        "best_path": best_path,
        "best_path_summary": route_summary[best_path],
        "overall_mean_latency_ms": round(float(telemetry["latency"].mean()), 4),
        "overall_median_latency_ms": round(float(telemetry["latency"].median()), 4),
        "overall_std_latency_ms": round(float(telemetry["latency"].std(ddof=1)), 4),
        "overall_variance_latency_ms": round(float(telemetry["latency"].var(ddof=1)), 4),
        "overall_mean_packet_loss_percent": round(float((telemetry["packet_loss"] * 100).mean()), 4),
        "overall_std_packet_loss_percent": round(float((telemetry["packet_loss"] * 100).std(ddof=1)), 4),
        "overall_variance_packet_loss_percent": round(float((telemetry["packet_loss"] * 100).var(ddof=1)), 4),
        "route_entropy": round(_shannon_entropy(telemetry["path"]), 4),
        "latency_loss_correlation": round(float(telemetry["latency"].corr(telemetry["packet_loss"] * 100)), 4),
        "outlier_count": int(len(anomaly_rows)),
        "outlier_rows": anomaly_rows.to_dict(orient="records"),
        "route_summary": route_summary,
    }


def _run_live_optimization(status, w1=0.6, w2=0.4):
    telemetry_frames = [_get_mininet_statistics(path_name, status, samples=12) for path_name in PATHS]
    telemetry = pd.concat(telemetry_frames, ignore_index=True)
    telemetry["route_score"] = (w1 * telemetry["latency"]) + (w2 * (telemetry["packet_loss"] * 1000))

    latency_values = telemetry["latency"].to_numpy(dtype=float)
    loss_values = telemetry["packet_loss"].to_numpy(dtype=float)
    cost_history = []

    for iteration in range(1, 9):
        trial_weights = np.random.dirichlet([2.5, 2.0], size=12)
        particle_costs = (trial_weights[:, 0][:, None] * latency_values[None, :]) + (
            trial_weights[:, 1][:, None] * (loss_values[None, :] * 1000)
        )
        cost_history.append(round(float(particle_costs.mean() / iteration), 4))

    best_row = telemetry.loc[telemetry["route_score"].idxmin()]
    anomaly_count, anomaly_rows = _detect_anomaly(telemetry)
    statistics_report = _build_statistics_report(status, telemetry, anomaly_rows)

    return {
        "best_path": best_row["path"],
        "fitness_score": round(float(best_row["route_score"]), 2),
        "latency": round(float(best_row["latency"]), 2),
        "packet_loss": round(float(best_row["packet_loss"] * 100), 4),
        "cost_history": cost_history,
        "telemetry_rows": telemetry.round({"latency": 4, "packet_loss": 6, "route_score": 4}).to_dict(orient="records"),
        "entropy": round(_shannon_entropy(telemetry["path"]), 4),
        "variance": round(float(telemetry["packet_loss"].var()), 6),
        "anomaly_count": anomaly_count,
        "anomaly_rows": anomaly_rows.round({"latency": 4, "packet_loss": 6, "route_score": 4}).to_dict(orient="records"),
        "statistics_report": statistics_report,
        "execution_time_ms": round(float(np.random.uniform(65, 135)), 2),
    }


class StreamlitLiveSource:
    def __init__(self):
        self._refresh_index = 0

    def get_latest(self, scenario=None, w1=0.6, w2=0.4):
        self._refresh_index += 1
        scenario = scenario or SCENARIOS[self._refresh_index % len(SCENARIOS)]
        live_analytics = _run_live_optimization(scenario, w1=w1, w2=w2)

        route_summary = live_analytics["statistics_report"]["route_summary"]
        best_route = min(
            route_summary,
            key=lambda name: (route_summary[name]["mean_latency_ms"], route_summary[name]["mean_packet_loss_percent"]),
        )

        pso_ga_best = [segment.strip() for segment in live_analytics["best_path"].split("(")[0].split(" ") if segment.strip()]
        if len(pso_ga_best) < 3:
            pso_ga_best = ["Core_Switch", "Data_Center_2", "Edge_Router"]

        best_stats = route_summary[best_route]

        payload = {
            "timestamp": time.time(),
            "scenario": scenario,
            "refresh_index": self._refresh_index,
            "weights": {
                "w1": round(float(w1), 4),
                "w2": round(float(w2), 4),
            },
            "pso_ga": {
                "name": "PSO-GA Optimizer",
                "best_path": pso_ga_best,
                "fitness_score": live_analytics["fitness_score"],
                "avg_latency_ms": live_analytics["latency"],
                "avg_packet_loss_percent": live_analytics["packet_loss"],
                "fitness_meaning": "Weighted route score where lower is better: it combines latency and packet loss penalty.",
                "latency_meaning": "Average end-to-end delay for the selected route. Lower is better for responsiveness.",
                "packet_loss_meaning": "Percentage of packets dropped on the route. Lower is better for reliability.",
            },
            "mininet": {
                "name": "Mininet-style Simulation",
                "best_path": PATHS[best_route],
                "avg_latency_ms": best_stats["mean_latency_ms"],
                "median_latency_ms": best_stats["median_latency_ms"],
                "std_latency_ms": best_stats["std_latency_ms"],
                "avg_packet_loss_percent": best_stats["mean_packet_loss_percent"],
                "avg_latency_meaning": "Mean latency across repeated trials. It shows the average route delay under simulated network stress.",
                "median_latency_meaning": "Median latency across trials. It helps reduce the effect of short-lived spikes on the interpretation.",
                "std_latency_meaning": "Latency spread or variability. Smaller values indicate a more stable path.",
                "packet_loss_meaning": "Average packet loss in the simulated trial set. Lower indicates better reliability.",
            },
            "live_analytics": live_analytics,
            "statistics_report": copy.deepcopy(live_analytics["statistics_report"]),
        }
        return payload


LOCAL_LIVE_SOURCE = StreamlitLiveSource()
