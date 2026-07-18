# PSO-GA MIVA SDN Optimizer

This project contains a lightweight Python simulation of a hybrid PSO-GA optimization workflow for selecting a resilient SDN path in an enterprise networking environment.

## Project Goal

The script models a simple SDN controller decision pipeline that:

1. gathers simulated live telemetry for candidate network paths,
2. scores each path using a weighted fitness function,
3. uses a Genetic Algorithm (GA) phase to identify promising routes,
4. uses a Particle Swarm Optimization (PSO)-style local search to refine the best candidate.

## What Was Implemented

The following work was completed in the workspace:

1. Confirmed the target project folder for the PSO-GA MIVA work.
2. Created a runnable Python entrypoint named `sdn_optimizer.py`.
3. Configured a local Python virtual environment inside the project folder.
4. Executed the script to verify that the optimization flow runs successfully.

## File Structure

- `sdn_optimizer.py` — main simulation and optimization script
- `README.md` — project documentation
- `requirements.txt` — dependency manifest for reproducibility

## How the Code Works

### 1. Network Telemetry Simulation

`EnterpriseNetwork` defines a small set of enterprise nodes and candidate paths. The `get_live_telemetry()` method simulates SDN telemetry values such as:

- latency
- packet loss

The telemetry intentionally models a higher-latency, higher-loss route when `Data_Center_A` appears in the path.

### 2. Fitness Function

`calculate_fitness(path, network)` produces a weighted score using:

- latency as the primary factor
- packet loss as a secondary factor

A lower score means a more resilient and more optimal route.

### 3. Hybrid Optimization Logic

The script uses a two-stage strategy:

- GA exploration phase: select the best two candidate paths from the available set
- PSO exploitation phase: run rapid local iterations on those candidates to identify the best route

## How to Run the Project

### Prerequisites

- Python 3.9+
- A local virtual environment

### Setup

From the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Execute the Script

```bash
python sdn_optimizer.py
```

## Verification

The project has been validated with fresh verification commands:

- `python -m py_compile mininet_onos_streamlit/app.py mininet_onos_streamlit/pages/02_Architecture.py`
- `streamlit run mininet_onos_streamlit/app.py`
- `python -m py_compile realtime_comparison_dashboard.py mininet_onos_streamlit/app.py mininet_onos_streamlit/pages/02_Architecture.py mininet_onos_streamlit/pages/03_Statistics.py`
- `curl -s http://127.0.0.1:8000/api/metrics`

These checks confirm the dashboard pages and live API server are syntactically valid and can be served locally.

## Process Self-Documentation

A full execution and verification trail is recorded in [PROCESS_LOG.md](PROCESS_LOG.md).

## Dashboard Pages

- Main analytics dashboard in the Streamlit app.
- Architecture overview page in the Streamlit multipage app showing the Mininet → ONOS → Pyswarms control loop with a live telemetry-backed system diagram.
- The architecture page is packaged as a dedicated multipage Streamlit entry and loads the diagram from the local app asset store.
- Statistics report page that reads the generated PSO-GA SDN JSON report, copies it into the dashboard data folder, and renders it as a live table for the app.
- The local API now acts as the source of truth for live convergence curves, telemetry snapshot rows, and route statistics across the dashboard pages.
- The status dropdown, weight sliders, and trigger button remain available in the main dashboard and now apply the chosen scenario and weights to the live API refresh loop.

## Current Verified Status

- The optimizer and dashboard sources compile successfully.
- The Streamlit dashboard is serving locally and was verified on `http://localhost:8509`.
- The live telemetry API is serving JSON on `http://127.0.0.1:8000/api/metrics`.
- The API payload now includes moving cost-history data, 48 telemetry rows per refresh cycle, and live route statistics for the dashboard pages.
- The API also accepts `status`, `w1`, and `w2` query parameters so sidebar control changes can drive live analytics updates.

## Notes

This implementation uses only Python's standard library, so the dependency list is intentionally minimal.

## Future Enhancements

Possible extensions include:

- replacing simulated telemetry with real SDN controller data,
- adding multiple optimization iterations and parameter tuning,
- visualizing network path performance,
- integrating the controller logic with OpenFlow or gNMI-based monitoring.
