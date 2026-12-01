# Data Center Critical Power & Cooling Predictive Maintenance (`dc-critical-power-pdm`)

An end-to-end Operational Technology (OT) to Cloud **IIoT Telemetry & Predictive Maintenance (PdM)** reference pipeline targeting mission-critical **500 kVA double-conversion UPS** units and **secondary cooling loops**.

---

## Architecture Summary

The pipeline bridges industrial field telemetry with cloud lakehouse storage, unsupervised anomaly detection, and automated enterprise maintenance workflows:

1. **OT & Edge Simulation (`edge_simulator/`)**: Simulates Modbus TCP / 4–20 mA telemetry across Electrical Power Monitoring System (EPMS), Battery/Thermal Management (BMS), and Cooling subsystems, publishing structured JSON payloads over MQTT (local Eclipse Mosquitto on port `1883` or AWS IoT Core mTLS on port `8883`).
2. **Cloud Ingestion & Lakehouse (`cloud_pipeline/`)**: AWS IoT Core SQL topic rules route continuous telemetry streams to partitioned Amazon S3 storage (queried via Amazon Athena) while dispatching deterministic critical threshold breaches directly to Amazon SNS.
3. **PdM Analytics & CMMS Trigger (`ml_pdm_analytics/`)**: Rolling-window feature engineering in `pandas` feeds a `scikit-learn` `IsolationForest` detector to detect subtle multi-variate degradation (IGBT thermal drift, DC bus capacitor ESR/THD rise, cooling pump cavitation) and generate preventive maintenance work orders compatible with **IBM Maximo** and **SIGMA MANSIS**.

See [`docs/architecture.md`](docs/architecture.md) for the full Mermaid data-flow diagram and SLD documentation.

---

## Repository Layout

```text
dc-critical-power-pdm/
├── edge_simulator/
│   ├── mosquitto/mosquitto.conf    # Minimal offline MQTT broker config
│   ├── schemas.py                  # Typed OT telemetry dataclasses & serializer
│   └── ot_telemetry_simulator.py   # Edge CLI simulator (local & AWS mTLS modes)
├── cloud_pipeline/
│   ├── iot_rule_query.sql          # AWS IoT Core SQL routing & alert queries
│   └── athena_schema.sql           # Amazon Athena external table DDL over S3
├── ml_pdm_analytics/
│   ├── pdm_anomaly_detector.py     # Rolling features & IsolationForest scorer
│   └── cmms_work_order_trigger.py  # Maximo / SIGMA MANSIS work order formatter
├── docs/
│   └── architecture.md             # System data flow & SLD placeholder
└── tests/
    └── test_schemas.py             # Pytest unit tests for schemas & simulator
```

---

## Local Setup

### Prerequisites
- **Python 3.11+**
- **Docker & Docker Compose** *(optional, or native Mosquitto broker for offline MQTT testing)*

### 1. Clone & Configure Environment

**macOS (Homebrew) & Debian/Ubuntu:**
```bash
# macOS optional native Mosquitto install:
# brew install python@3.11 mosquitto

# Debian/Ubuntu system prerequisites:
# sudo apt-get update && sudo apt-get install -y python3 python3-venv mosquitto-clients

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

cp .env.example .env
```

> **Security Note:** Never store X.509 certificates or AWS secrets outside gitignored paths (`certs/`, `.env`).

### 2. Start Local MQTT Broker (Optional)
```bash
docker compose up -d mosquitto
```
*(Alternatively, run `mosquitto -c edge_simulator/mosquitto/mosquitto.conf` natively.)*

### 3. Run Simulator Skeleton & Unit Tests
```bash
# Run unit test suite
pytest

# Dry-run edge telemetry generation (3 cycles, local mode)
python -m edge_simulator.ot_telemetry_simulator --mode local --cycles 3

# Dry-run with fault flag enabled
python -m edge_simulator.ot_telemetry_simulator --mode local --cycles 3 --inject-fault igbt_overtemp
```

---

## Project Roadmap

- [x] **Phase 1 — Modular Repository Scaffolding**: Typed OT telemetry contracts, CLI skeleton, SQL templates, and `pytest` baseline.
- [ ] **Phase 2 — Physical Degradation Modeling**: Implement thermodynamic IGBT heat-sink drift, capacitor harmonic distortion (`thd_current_pct`), and pump bearing/cavitation vibration curves in `ot_telemetry_simulator.py`.
- [ ] **Phase 3 — MQTT Transport & mTLS Hardening**: Wire `paho-mqtt` QoS 1 publishing for local Mosquitto and X.509 mutual TLS for AWS IoT Core.
- [ ] **Phase 4 — Cloud Lakehouse Provisioning**: Deploy AWS IoT Topic Rules, S3 raw telemetry partitioning, SNS alert topics, and Athena DDL tables.
- [ ] **Phase 5 — Unsupervised PdM Calibration**: Implement rolling-window feature engineering, train/evaluate `IsolationForest` health scoring, and visualize degradation trajectories.
- [ ] **Phase 6 — Automated CMMS Dispatch**: Connect anomaly thresholds to Maximo / SIGMA MANSIS REST/webhook payloads with standardized MOP mappings.
