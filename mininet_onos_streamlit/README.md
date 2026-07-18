# Mininet-ONOS Real-Time SDN Dashboard

This subfolder contains a Streamlit-based rework of the original PSO-GA SDN resilience web app.

## What this version adds

- Mininet-style emulator narrative for SDN data-plane simulation
- ONOS-style controller orchestration assumptions
- Pyswarms optimization engine integration
- Pandas-based telemetry exploration
- scikit-learn anomaly detection using Isolation Forest
- Real-time statistical indicators such as entropy, variance, and anomaly trigger status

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

## Notes

This implementation simulates the Mininet and ONOS workflow in software so it runs in a standard Python environment while still demonstrating the system structure and analytics flow.
