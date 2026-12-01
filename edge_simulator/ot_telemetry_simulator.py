"""Edge OT Telemetry Simulator for 500 kVA UPS and Cooling Loop Assets.

Simulates periodic Modbus TCP / 4-20 mA polling cycles and prepares structured
JSON telemetry envelopes for either a local Eclipse Mosquitto broker or
AWS IoT Core over mutual TLS (X.509).
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import logging
import os
from typing import Literal, Sequence

from dotenv import load_dotenv

from edge_simulator.schemas import (
    BMSTelemetry,
    CoolingTelemetry,
    EPMSTelemetry,
    FaultMode,
    OTTelemetryPayload,
)

LOGGER = logging.getLogger("edge_simulator")

BrokerMode = Literal["local", "aws"]
VALID_FAULT_MODES: tuple[FaultMode, ...] = (
    "none",
    "igbt_overtemp",
    "capacitor_thd",
    "pump_cavitation",
)


@dataclass(slots=True, frozen=True)
class BrokerConfig:
    """Runtime MQTT connection settings loaded strictly from environment variables."""

    mode: BrokerMode
    host: str
    port: int
    topic: str
    aws_region: str
    cert_path: str | None = None
    private_key_path: str | None = None
    root_ca_path: str | None = None


def load_broker_config(mode: BrokerMode) -> BrokerConfig:
    """Load MQTT broker and TLS file paths from environment variables / `.env`.

    Args:
        mode: Target transport mode (`"local"` or `"aws"`).

    Returns:
        Validated `BrokerConfig` instance without hardcoded secrets or endpoints.
    """
    load_dotenv()

    default_port = 8883 if mode == "aws" else 1883
    host = os.getenv("MQTT_BROKER_HOST", "127.0.0.1")
    port = int(os.getenv("MQTT_BROKER_PORT", str(default_port)))
    topic = os.getenv(
        "MQTT_TOPIC", "dc/site01/critical-power/ups-500kva-01/telemetry"
    )
    aws_region = os.getenv("AWS_REGION", "us-east-1")

    cert_path = os.getenv("AWS_IOT_CERT_PATH") if mode == "aws" else None
    private_key_path = (
        os.getenv("AWS_IOT_PRIVATE_KEY_PATH") if mode == "aws" else None
    )
    root_ca_path = os.getenv("AWS_IOT_ROOT_CA_PATH") if mode == "aws" else None

    return BrokerConfig(
        mode=mode,
        host=host,
        port=port,
        topic=topic,
        aws_region=aws_region,
        cert_path=cert_path,
        private_key_path=private_key_path,
        root_ca_path=root_ca_path,
    )


def generate_telemetry_sample(
    cycle_index: int,
    fault_mode: FaultMode = "none",
    asset_id: str = "ups-500kva-01",
    site_id: str = "dc-site-01",
) -> OTTelemetryPayload:
    """Generate a single OT telemetry snapshot for the given simulation cycle.

    Args:
        cycle_index: Zero-based sequential polling cycle counter.
        fault_mode: Optional fault scenario identifier for degradation injection.
        asset_id: Unique critical power asset identifier.
        site_id: Data center facility identifier.

    Returns:
        Populated `OTTelemetryPayload` instance.
    """
    # Nominal steady-state baseline values for a 500 kVA double-conversion UPS
    voltage = 480.0
    load_pct = 68.5
    thd_current_pct = 3.2
    ambient_temp_c = 23.5
    igbt_temp_c = 61.0
    battery_bank_temp_c = 24.8
    coolant_dp_bar = 1.85
    pump_vibration_rms_mms = 1.9

    # TODO(Milestone 1 - Physical Degradation Curves):
    # Replace static nominal baselines with stochastic sensor noise and
    # physics-informed progressive degradation trajectories indexed by `cycle_index`:
    #   1. `igbt_overtemp`: Thermal paste dry-out / fan degradation driving non-linear
    #      `igbt_temp_c` rise decoupled from `load_pct` and `ambient_temp_c`.
    #   2. `capacitor_thd`: DC-link / AC filter capacitor aging increasing
    #      `thd_current_pct` and minor output `voltage` ripple.
    #   3. `pump_cavitation`: Strainer fouling / impeller cavitation reducing
    #      `coolant_dp_bar` while elevating `pump_vibration_rms_mms` (ISO 10816).

    timestamp = datetime.now(timezone.utc).isoformat()
    return OTTelemetryPayload(
        asset_id=asset_id,
        site_id=site_id,
        timestamp=timestamp,
        cycle_index=cycle_index,
        fault_mode=fault_mode,
        epms=EPMSTelemetry(
            voltage=voltage,
            load_pct=load_pct,
            thd_current_pct=thd_current_pct,
        ),
        bms=BMSTelemetry(
            ambient_temp_c=ambient_temp_c,
            igbt_temp_c=igbt_temp_c,
            battery_bank_temp_c=battery_bank_temp_c,
        ),
        cooling=CoolingTelemetry(
            coolant_dp_bar=coolant_dp_bar,
            pump_vibration_rms_mms=pump_vibration_rms_mms,
        ),
    )


def publish_telemetry(payload: OTTelemetryPayload, config: BrokerConfig) -> None:
    """Publish a serialized telemetry payload to the configured MQTT broker.

    Args:
        payload: Structured OT telemetry envelope to publish.
        config: Target MQTT broker configuration (`local` or `aws`).
    """
    serialized = payload.to_json()

    # TODO(Milestone 2 - MQTT & Mutual-TLS Transport):
    # Implement `paho.mqtt.client.Client(CallbackAPIVersion.VERSION2)` connection:
    #   - If `config.mode == "local"`: connect to `config.host:config.port` (TCP 1883).
    #   - If `config.mode == "aws"`: validate existence of `config.root_ca_path`,
    #     `config.cert_path`, and `config.private_key_path`, configure TLS 1.2+ via
    #     `client.tls_set(...)`, and publish with QoS=1 and exponential backoff.
    LOGGER.info(
        "[%s] Prepared cycle=%d fault=%s topic=%s payload=%s",
        config.mode.upper(),
        payload.cycle_index,
        payload.fault_mode,
        config.topic,
        serialized,
    )


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse CLI flags for the edge OT telemetry simulator."""
    parser = argparse.ArgumentParser(
        description="500 kVA UPS & Cooling Loop OT Telemetry Simulator"
    )
    parser.add_argument(
        "--mode",
        choices=("local", "aws"),
        default="local",
        help="Target MQTT broker environment ('local' Mosquitto or 'aws' IoT Core).",
    )
    parser.add_argument(
        "--cycles",
        type=int,
        default=5,
        help="Number of sequential polling cycles to simulate (default: 5).",
    )
    parser.add_argument(
        "--inject-fault",
        nargs="?",
        const="igbt_overtemp",
        default="none",
        choices=VALID_FAULT_MODES,
        help=(
            "Optional fault degradation mode to inject. If passed without a value, "
            "defaults to 'igbt_overtemp'."
        ),
    )
    return parser.parse_args(argv)


def run_simulation(
    mode: BrokerMode,
    cycles: int,
    fault_mode: FaultMode = "none",
) -> list[OTTelemetryPayload]:
    """Execute a bounded simulation run and return generated telemetry samples.

    Args:
        mode: Target broker mode (`"local"` or `"aws"`).
        cycles: Number of polling cycles to execute (must be >= 1).
        fault_mode: Selected fault degradation scenario.

    Returns:
        Ordered list of generated `OTTelemetryPayload` snapshots.

    Raises:
        ValueError: If `cycles` is less than 1.
    """
    if cycles < 1:
        raise ValueError("`cycles` must be greater than or equal to 1.")

    config = load_broker_config(mode)
    LOGGER.info(
        "Starting OT telemetry simulation: mode=%s broker=%s:%d cycles=%d fault=%s",
        config.mode,
        config.host,
        config.port,
        cycles,
        fault_mode,
    )

    samples: list[OTTelemetryPayload] = []
    for cycle_idx in range(cycles):
        sample = generate_telemetry_sample(
            cycle_index=cycle_idx,
            fault_mode=fault_mode,
        )
        publish_telemetry(sample, config)
        samples.append(sample)

    return samples


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for `ot_telemetry_simulator`."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    args = parse_args(argv)
    run_simulation(
        mode=args.mode,
        cycles=args.cycles,
        fault_mode=args.inject_fault,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
