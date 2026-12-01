# GEMINI.md — Workspace Engineering Rules (`dc-critical-power-pdm`)

## 1. Project Context & Domain Scope
This repository implements an end-to-end Operational Technology (OT) to Cloud **Predictive Maintenance (PdM) & IIoT Telemetry Pipeline** for mission-critical data center infrastructure, targeting **500 kVA double-conversion UPS systems** and **secondary chilled-water / liquid cooling loops**.

**Reference Architecture Flow:**
`OT Field Sensors (Modbus TCP / 4–20 mA simulation)` -> `MQTT (Mosquitto / TLS 1.2+)` -> `AWS IoT Core -> Amazon S3 / Amazon Athena (& Amazon SNS alerts)` -> `Python Isolation Forest Anomaly Detection` -> `Enterprise CMMS Preventive Work Orders (IBM Maximo / SIGMA MANSIS)`

## 2. Python & Software Engineering Standards
- **Runtime:** Target **Python 3.11+** exclusively.
- **Environment Isolation:** Always execute Python scripts, linters, and test runners inside a local virtual environment (`.venv/`).
- **Type Safety:** Enforce strict static type annotations (`typing`, `dataclasses`, `TypedDict`, `Literal`) on every function signature, class attribute, and return value.
- **Style & Documentation:** Adhere strictly to **PEP 8** naming and formatting conventions. Include concise, technical Google-style or PEP 257 docstrings on all modules, classes, and public functions.
- **Modularity & Iteration:** Favor small, single-responsibility functions with explicit inputs/outputs over monolithic classes or premature abstractions. Mark deferred physical modeling, cloud provisioning, or ML calibration logic with structured `# TODO:` milestones.
- **Language:** Maintain all source code, inline comments, commit messages, SQL definitions, and documentation in professional technical English.

## 3. Security & Credential Invariants
- **Zero Hardcoded Secrets:** NEVER hardcode AWS access keys, secret keys, account IDs, custom AWS IoT Core ATS endpoints, SNS ARNs, CMMS API tokens, or X.509 certificate payloads anywhere in source code, SQL scripts, or tests.
- **Configuration Injection:** Load all environment-specific endpoints, ports, topics, and file paths exclusively via environment variables or `.env` (using `python-dotenv`), keeping `.env.example` sanitized with placeholder values only.
- **Certificate Hygiene:** Store device certificates, private keys, and Root CA bundles strictly inside `certs/` (gitignored). Never commit `*.pem`, `*.key`, `*.crt`, or `.env` files to version control.

## 4. Testing & Quality Invariants
- **Unit Test Coverage:** Every new Python module introduced under `edge_simulator/`, `ml_pdm_analytics/`, or future packages MUST have a corresponding unit test module under `tests/` (e.g., `tests/test_<module>.py`).
- **Test Execution:** All unit tests must be deterministic, offline-capable (mocking external MQTT brokers or AWS APIs where needed), and pass via `pytest` prior to committing changes.
