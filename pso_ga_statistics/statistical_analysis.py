#!/usr/bin/env python3
"""PSO-GA SDN statistical analysis helper.

This script models the core statistical concepts that sit behind a PSO-GA-based
SDN optimisation workflow. The focus is on translating raw route telemetry into
useful indicators that explain route resilience, stability, and optimisation
quality.

The script intentionally keeps the implementation readable and educational:

- it simulates route telemetry for a small SDN topology,
- it aggregates the data into route statistics,
- it computes descriptive statistics and information-theoretic signals,
- and it writes a structured JSON summary that can be consumed by a dashboard or
  notebook.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd


PATHS = {
    "Path A (Via Data_Center_1)": ["Core_Switch", "Data_Center_1", "Edge_Router"],
    "Path B (Via Data_Center_2)": ["Core_Switch", "Data_Center_2", "Edge_Router"],
    "Path C (Direct Fiber Link)": ["Core_Switch", "Backup_Trunk", "Edge_Router"],
    "Path D (Legacy MPLS Mesh)": ["Core_Switch", "Old_Gateway", "Edge_Router"],
}


def simulate_sdn_telemetry(status: str = "Normal Operations", samples_per_path: int = 12) -> pd.DataFrame:
    """Create a synthetic telemetry table for SDN path evaluation.

    The telemetry models the kind of latency and packet-loss signal a controller
    would observe while evaluating candidate routes in a live network.
    """

    rows: List[Dict[str, float | str | int]] = []

    for path_name, nodes in PATHS.items():
        for trial in range(samples_per_path):
            if status == "DDoS Attack on Data_Center_1" and "Data_Center_1" in nodes:
                latency = np.random.uniform(250, 450)
                packet_loss = np.random.uniform(0.12, 0.35)
            elif status == "Fiber Cut on Backup_Trunk" and "Backup_Trunk" in nodes:
                latency = np.random.uniform(500, 999)
                packet_loss = np.random.uniform(0.90, 1.00)
            else:
                latency = np.random.uniform(15, 45)
                packet_loss = np.random.uniform(0.001, 0.015)

            rows.append(
                {
                    "path": path_name,
                    "latency_ms": float(latency),
                    "packet_loss_percent": float(packet_loss * 100),
                    "status": status,
                    "trial": trial + 1,
                }
            )

    return pd.DataFrame(rows)


def rounded(value: float, digits: int = 4) -> float:
    """Small helper that keeps output readable."""

    return round(float(value), digits)


def shannon_entropy(series: pd.Series) -> float:
    """Compute the Shannon entropy of a categorical series.

    In an SDN optimisation context, entropy captures how evenly the candidate
    routes are being selected or observed. Higher entropy means a wider spread of
    outcomes, while lower entropy suggests a more concentrated route pattern.
    """

    probabilities = series.value_counts(normalize=True)
    entropy = -(probabilities * np.log2(probabilities)).sum()
    return float(entropy)


def summarize_route_statistics(df: pd.DataFrame) -> Dict[str, Dict[str, float]]:
    """Return descriptive statistics per route in the simulation data."""

    summary: Dict[str, Dict[str, float]] = {}

    for path_name, group in df.groupby("path"):
        latency = group["latency_ms"].to_numpy(dtype=float)
        loss = group["packet_loss_percent"].to_numpy(dtype=float)

        summary[path_name] = {
            "mean_latency_ms": rounded(latency.mean()),
            "median_latency_ms": rounded(np.median(latency)),
            "std_latency_ms": rounded(latency.std(ddof=1)),
            "variance_latency_ms": rounded(latency.var(ddof=1)),
            "mean_packet_loss_percent": rounded(loss.mean()),
            "std_packet_loss_percent": rounded(loss.std(ddof=1)),
            "variance_packet_loss_percent": rounded(loss.var(ddof=1)),
            "coefficient_of_variation_latency": rounded((latency.std(ddof=1) / latency.mean()) * 100),
            "coefficient_of_variation_loss": rounded((loss.std(ddof=1) / loss.mean()) * 100),
            "p25_latency_ms": rounded(np.percentile(latency, 25)),
            "p75_latency_ms": rounded(np.percentile(latency, 75)),
            "p90_latency_ms": rounded(np.percentile(latency, 90)),
        }

    return summary


def compute_correlation(df: pd.DataFrame) -> float:
    """Compute Pearson correlation between latency and packet loss.

    A large positive correlation means that if latency increases, packet loss also
    tends to increase. This is useful in SDN analysis because it indicates whether
    the route behaves consistently under stress rather than chaotically.
    """

    return float(df["latency_ms"].corr(df["packet_loss_percent"]))


def detect_outliers(df: pd.DataFrame) -> pd.DataFrame:
    """Use robust z-score style detection to mark outliers.

    Outliers are important for SDN optimisation because they can reveal a route
    that becomes unstable under transient traffic spikes or failures.
    """

    latency_mean = df["latency_ms"].mean()
    latency_std = df["latency_ms"].std(ddof=1)
    loss_mean = df["packet_loss_percent"].mean()
    loss_std = df["packet_loss_percent"].std(ddof=1)

    latency_z = np.abs((df["latency_ms"] - latency_mean) / latency_std) if latency_std else 0
    loss_z = np.abs((df["packet_loss_percent"] - loss_mean) / loss_std) if loss_std else 0

    outlier_mask = (latency_z > 2.5) | (loss_z > 2.5)
    return df.loc[outlier_mask].copy()


def build_summary(status: str = "Normal Operations", samples_per_path: int = 12) -> Dict[str, object]:
    """Create the full statistical summary for the simulated SDN optimisation context."""

    telemetry = simulate_sdn_telemetry(status=status, samples_per_path=samples_per_path)
    route_summary = summarize_route_statistics(telemetry)
    best_path = min(
        route_summary,
        key=lambda name: (route_summary[name]["mean_latency_ms"], route_summary[name]["mean_packet_loss_percent"]),
    )

    entropy = shannon_entropy(telemetry["path"])
    correlation = compute_correlation(telemetry)
    outliers = detect_outliers(telemetry)

    return {
        "status": status,
        "samples_per_path": samples_per_path,
        "best_path": best_path,
        "best_path_summary": route_summary[best_path],
        "overall_mean_latency_ms": rounded(telemetry["latency_ms"].mean()),
        "overall_median_latency_ms": rounded(telemetry["latency_ms"].median()),
        "overall_std_latency_ms": rounded(telemetry["latency_ms"].std(ddof=1)),
        "overall_variance_latency_ms": rounded(telemetry["latency_ms"].var(ddof=1)),
        "overall_mean_packet_loss_percent": rounded(telemetry["packet_loss_percent"].mean()),
        "overall_std_packet_loss_percent": rounded(telemetry["packet_loss_percent"].std(ddof=1)),
        "overall_variance_packet_loss_percent": rounded(telemetry["packet_loss_percent"].var(ddof=1)),
        "route_entropy": rounded(entropy),
        "latency_loss_correlation": rounded(correlation),
        "outlier_count": int(len(outliers)),
        "outlier_rows": outliers.to_dict(orient="records"),
        "route_summary": route_summary,
    }


def write_output(summary: Dict[str, object], output_path: Path) -> None:
    """Persist the final statistical analysis as JSON."""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")


def main() -> None:
    """Run the analysis and save the report."""

    status = "Normal Operations"
    summary = build_summary(status=status, samples_per_path=12)
    output_path = Path(__file__).resolve().parent / "output" / "pso_ga_sdn_statistics.json"
    write_output(summary, output_path)

    print("PSO-GA SDN Statistical Analysis Report")
    print("=" * 44)
    print(json.dumps(summary, indent=2))
    print(f"\nSaved summary to: {output_path}")


if __name__ == "__main__":
    main()
