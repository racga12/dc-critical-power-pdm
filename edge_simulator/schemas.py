"""Data contracts for Data Center OT telemetry payloads.

Defines strongly typed dataclasses and TypedDict representations covering
Electrical Power Monitoring System (EPMS), Battery/Thermal Management (BMS),
and Secondary Cooling Loop instrumentation for a 500 kVA UPS asset.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from typing import Literal, TypedDict

FaultMode = Literal["none", "igbt_overtemp", "capacitor_thd", "pump_cavitation"]


class EPMSTelemetryDict(TypedDict):
    """Serialized dictionary schema for EPMS electrical measurements."""

    voltage: float
    load_pct: float
    thd_current_pct: float


class BMSTelemetryDict(TypedDict):
    """Serialized dictionary schema for BMS and power-electronics temperatures."""

    ambient_temp_c: float
    igbt_temp_c: float
    battery_bank_temp_c: float


class CoolingTelemetryDict(TypedDict):
    """Serialized dictionary schema for cooling loop hydraulic/vibration sensors."""

    coolant_dp_bar: float
    pump_vibration_rms_mms: float


class OTTelemetryPayloadDict(TypedDict):
    """Top-level serialized OT telemetry envelope published over MQTT."""

    asset_id: str
    site_id: str
    timestamp: str
    cycle_index: int
    fault_mode: FaultMode
    epms: EPMSTelemetryDict
    bms: BMSTelemetryDict
    cooling: CoolingTelemetryDict


@dataclass(slots=True, frozen=True)
class EPMSTelemetry:
    """Electrical Power Monitoring System (Modbus TCP) telemetry readings.

    Attributes:
        voltage: RMS phase-to-phase output bus voltage in Volts (nominal ~480.0 V).
        load_pct: Active UPS output load percentage [0.0 - 100.0+].
        thd_current_pct: Total Harmonic Distortion of current in percent (%).
    """

    voltage: float
    load_pct: float
    thd_current_pct: float


@dataclass(slots=True, frozen=True)
class BMSTelemetry:
    """Thermal and battery bank telemetry readings (Modbus / RTD sensors).

    Attributes:
        ambient_temp_c: UPS electrical room ambient intake temperature (°C).
        igbt_temp_c: Inverter IGBT module heat-sink temperature (°C).
        battery_bank_temp_c: VRLA / Li-ion battery string temperature (°C).
    """

    ambient_temp_c: float
    igbt_temp_c: float
    battery_bank_temp_c: float


@dataclass(slots=True, frozen=True)
class CoolingTelemetry:
    """Secondary cooling loop 4-20 mA transmitter readings.

    Attributes:
        coolant_dp_bar: Differential pressure across supply/return headers (bar).
        pump_vibration_rms_mms: Circulation pump RMS vibration velocity (mm/s).
    """

    coolant_dp_bar: float
    pump_vibration_rms_mms: float


@dataclass(slots=True, frozen=True)
class OTTelemetryPayload:
    """Complete OT telemetry message envelope for an edge polling cycle."""

    asset_id: str
    site_id: str
    timestamp: str
    cycle_index: int
    fault_mode: FaultMode
    epms: EPMSTelemetry
    bms: BMSTelemetry
    cooling: CoolingTelemetry

    def to_dict(self) -> OTTelemetryPayloadDict:
        """Convert the dataclass hierarchy into a JSON-serializable TypedDict."""
        raw = asdict(self)
        return raw  # type: ignore[return-value]

    def to_json(self) -> str:
        """Serialize the telemetry envelope into a compact UTF-8 JSON string."""
        return json.dumps(self.to_dict(), separators=(",", ":"))
