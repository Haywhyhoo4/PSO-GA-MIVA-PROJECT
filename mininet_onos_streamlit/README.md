# Mininet-ONOS Real-Time SDN Dashboard

This subfolder contains a Streamlit-based rework of the original PSO-GA SDN resilience web app.

## What this version adds

- Mininet-style emulator narrative for SDN data-plane simulation
- ONOS-style controller orchestration assumptions
- Pyswarms optimization engine integration
- Pandas-based telemetry exploration
- scikit-learn anomaly detection using Isolation Forest
- Real-time statistical indicators such as entropy, variance, and anomaly trigger status
- Live API-driven convergence curves, telemetry tables, and statistics refresh across the dashboard pages
- Restored sidebar controls for scenario selection and route-weight tuning that feed into the live API-backed dashboard state

## Run locally

```bash
cd mininet_onos_streamlit
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Key metrics displayed

- Fitness score
- Estimated latency
- Packet loss
- Entropy estimate
- Packet-loss variance
- Anomaly trigger count
- Route-level telemetry snapshot rows
- Live route statistics table

## Live Data Flow

- `realtime_comparison_dashboard.py` publishes the local JSON payload.
- `app.py` consumes live convergence history, telemetry rows, and anomaly data.
- `app.py` also sends the selected `status`, `w1`, and `w2` values to the API when the trigger button is used.
- `pages/02_Architecture.py` mirrors the current system state from the same payload.
- `pages/03_Statistics.py` renders the live statistics report from the API and falls back to the copied JSON report only if the API is unavailable.

## Notes

This implementation simulates the Mininet and ONOS workflow in software so it runs in a standard Python environment while still demonstrating the system structure and analytics flow.
