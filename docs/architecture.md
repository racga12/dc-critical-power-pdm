# System Architecture — `dc-critical-power-pdm`

## 1. End-to-End OT-to-Cloud Data Flow

The pipeline decouples deterministic Operational Technology (OT) polling from asynchronous cloud storage, unsupervised Machine Learning (ML) health scoring, and Computerized Maintenance Management System (CMMS) dispatch.

```mermaid
flowchart LR
    subgraph OT["OT Field Layer (Data Hall & Electrical Room)"]
        UPS["500 kVA Double-Conversion UPS (Modbus TCP: EPMS & BMS)"]
        COOL["Secondary Cooling Loop (4-20 mA: dP & Pump Vibration)"]
    end

    subgraph EDGE["Edge IIoT Gateway"]
        SIM["Python Edge Simulator / Poller (ot_telemetry_simulator.py)"]
        LOCAL_MQTT["Local Mosquitto Broker (TCP 1883 - Offline Dev)"]
    end

    subgraph AWS["AWS Cloud Telemetry Pipeline"]
        IOT["AWS IoT Core (MQTT over mTLS 8883 + SQL Topic Rules)"]
        S3["Amazon S3 Raw Telemetry Lakehouse"]
        ATHENA["Amazon Athena (SQL Historical Queries)"]
        SNS["Amazon SNS (Deterministic Critical Threshold Alerts)"]
    end

    subgraph ML["PdM Analytics Layer"]
        FE["Pandas Preprocessing & Rolling Feature Engineering"]
        IF["Scikit-Learn IsolationForest Health Scorer"]
    end

    subgraph CMMS["Enterprise Maintenance Operations"]
        WO["CMMS Preventive Work Order Trigger (MOP + Priority)"]
        MAXIMO["IBM Maximo / SIGMA MANSIS (WAPPR Work Order)"]
    end

    UPS --> SIM
    COOL --> SIM
    SIM -. "mode=local" .-> LOCAL_MQTT
    SIM -- "mode=aws (X.509 mTLS)" --> IOT
    IOT -- "Rule 1: Continuous Ingestion" --> S3
    IOT -- "Rule 2: High-Severity Breach" --> SNS
    S3 --> ATHENA
    ATHENA --> FE
    FE --> IF
    IF -- "Anomaly / Health Degradation" --> WO
    WO --> MAXIMO
```

---

## 2. Telemetry Domain Mapping

| Subsystem | Protocol Archetype | Field Name | Unit | Target Failure Mode |
| :--- | :--- | :--- | :--- | :--- |
| **EPMS** | Modbus TCP | `voltage` | V (RMS) | Inverter regulation instability |
| **EPMS** | Modbus TCP | `load_pct` | % | Overload / thermal normalization baseline |
| **EPMS** | Modbus TCP | `thd_current_pct` | % | DC-link / AC filter capacitor aging |
| **BMS** | Modbus TCP / RTD | `ambient_temp_c` | °C | Electrical room cooling loss |
| **BMS** | Modbus TCP / NTC | `igbt_temp_c` | °C | IGBT thermal paste dry-out / heatsink fan failure |
| **BMS** | Modbus TCP | `battery_bank_temp_c` | °C | VRLA / Li-ion thermal runaway precursor |
| **Cooling** | 4–20 mA Analog | `coolant_dp_bar` | bar | Strainer fouling / valve restriction / cavitation |
| **Cooling** | 4–20 mA IEPE | `pump_vibration_rms_mms` | mm/s RMS | Bearing wear / impeller cavitation (ISO 10816) |

---

## 3. Electrical Single-Line Diagram (SLD) + Hybrid Cloud Diagram (Placeholder)

> **TODO (Documentation Milestone):** Embed the integrated **Electrical Single-Line Diagram (SLD) & Hybrid Cloud Architecture** schematic (`docs/assets/ups_500kva_sld_cloud.png` / `.svg`) illustrating:
> - Utility MV/LV transformer feed (`480 V AC`), automatic transfer switch (ATS), 500 kVA double-conversion UPS topology (rectifier, DC bus + battery bank, IGBT inverter, static bypass), and critical PDU busway.
> - Exact physical tap points for EPMS CTs/PTs, IGBT NTC thermistors, battery string sensors, and cooling loop differential pressure / vibration transmitters across the OT/IT DMZ boundary (IEC 62443).
