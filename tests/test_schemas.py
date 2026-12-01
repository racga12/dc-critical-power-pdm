"""Smoke tests for OT telemetry schemas and edge simulator output structure."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from edge_simulator.ot_telemetry_simulator import (
    generate_telemetry_sample,
    parse_args,
    run_simulation,
)
from edge_simulator.schemas import (
    BMSTelemetry,
    CoolingTelemetry,
    EPMSTelemetry,
    OTTelemetryPayload,
)


def test_telemetry_payload_serialization_structure() -> None:
    """Validate `OTTelemetryPayload` fields, types, and JSON round-trip."""
    payload = OTTelemetryPayload(
        asset_id="ups-500kva-01",
        site_id="dc-site-01",
        timestamp="2026-12-01T00:00:00+00:00",
        cycle_index=0,
        fault_mode="none",
        epms=EPMSTelemetry(voltage=480.0, load_pct=65.0, thd_current_pct=3.1),
        bms=BMSTelemetry(
            ambient_temp_c=23.0,
            igbt_temp_c=60.5,
            battery_bank_temp_c=24.5,
        ),
        cooling=CoolingTelemetry(
            coolant_dp_bar=1.85,
            pump_vibration_rms_mms=1.8,
        ),
    )

    as_dict = payload.to_dict()
    assert set(as_dict.keys()) == {
        "asset_id",
        "site_id",
        "timestamp",
        "cycle_index",
        "fault_mode",
        "epms",
        "bms",
        "cooling",
    }
    assert set(as_dict["epms"].keys()) == {"voltage", "load_pct", "thd_current_pct"}
    assert set(as_dict["bms"].keys()) == {
        "ambient_temp_c",
        "igbt_temp_c",
        "battery_bank_temp_c",
    }
    assert set(as_dict["cooling"].keys()) == {
        "coolant_dp_bar",
        "pump_vibration_rms_mms",
    }

    deserialized = json.loads(payload.to_json())
    assert deserialized == as_dict


def test_generate_telemetry_sample_and_simulation_cycles() -> None:
    """Verify simulator generates expected cycle count and respects fault flags."""
    single = generate_telemetry_sample(cycle_index=2, fault_mode="igbt_overtemp")
    assert isinstance(single, OTTelemetryPayload)
    assert single.cycle_index == 2
    assert single.fault_mode == "igbt_overtemp"
    assert single.epms.voltage > 0.0
    assert 0.0 <= single.epms.load_pct <= 150.0

    batch = run_simulation(mode="local", cycles=3, fault_mode="pump_cavitation")
    assert len(batch) == 3
    assert [sample.cycle_index for sample in batch] == [0, 1, 2]
    assert all(sample.fault_mode == "pump_cavitation" for sample in batch)


def test_simulator_cli_arg_parsing_and_validation() -> None:
    """Verify CLI flags (`--mode`, `--cycles`, `--inject-fault`) and cycle bounds."""
    default_args = parse_args([])
    assert default_args.mode == "local"
    assert default_args.cycles == 5
    assert default_args.inject_fault == "none"

    bare_fault_args = parse_args(["--mode", "aws", "--cycles", "2", "--inject-fault"])
    assert bare_fault_args.mode == "aws"
    assert bare_fault_args.cycles == 2
    assert bare_fault_args.inject_fault == "igbt_overtemp"

    with pytest.raises(ValueError, match="cycles"):
        run_simulation(mode="local", cycles=0)
