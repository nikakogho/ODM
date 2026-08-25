"""Run Stage 3 and write a reproducible electrical-model result bundle."""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import sys
from typing import Any


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.stage03 import (  # noqa: E402
    evaluate_stage03_acceptance,
    load_stage03_scenario,
    result_summary,
    run_envelope_sweep,
    run_stage03_convergence,
    simulate_stage03,
    validate_motor_curve,
)
from odm_sim.stage03_plot import (  # noqa: E402
    write_stage03_envelope_svg,
    write_stage03_time_history_svg,
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_report(path: Path, summary: dict[str, Any]) -> None:
    p = summary["primary_case"]
    v = summary["voltage_case"]
    checks = summary["acceptance"]["checks"]
    status = "PASS" if summary["acceptance"]["passed"] else "FAIL"
    check_lines = "\n".join(
        f"- [{'x' if passed else ' '}] `{name}`" for name, passed in checks.items()
    )
    hardware_lines = "\n".join(
        f"- [{'x' if passed else ' '}] `{name}`"
        for name, passed in summary["acceptance"]["hardware_gate"].items()
    )
    text = f"""# Stage 3 Numerical Result - {status}

**Machine/model checks:** {status}  
**Hardware-data gate:** OPEN  
**Stage 3 user gate:** PENDING

## Question

Can a provisional battery, inverter, and curve-calibrated Flipsky 63100 140KV
motor produce the Stage 2 torque command as speed rises, and which electrical
limit becomes active first?

## Model added

The Stage 2 mechanics are unchanged. Stage 3 adds a synthetic 12S battery with
voltage sag and state of charge, an averaged inverter, motor back EMF,
curve-calibrated resistance, provisional inductance, a first-order current loop,
explicit current/voltage limits, and a battery-to-payload energy ledger.

This remains a positive-motoring teaching model. It excludes regeneration,
backdriving, thermal states, phase-resolved commutation, wiring losses, and real
cell/BMS behavior.

## Primary two-second case

| Quantity | Result |
| --- | ---: |
| Initial hold current | {p['initial_current_a']:.6f} A |
| Final motor current / torque | {p['endpoint_motor_current_a']:.6f} A / {p['endpoint_motor_torque_n_m']:.6f} N m |
| Final speed | {p['endpoint_velocity_m_per_s']:.6f} m/s ({p['endpoint_motor_speed_rpm']:.3f} rpm motor) |
| Final position | {p['endpoint_position_m']:.6f} m |
| Final bus voltage / battery current | {p['endpoint_bus_voltage_v']:.6f} V / {p['endpoint_battery_current_a']:.6f} A |
| Final line tension | {p['endpoint_payload_line_tension_n']:.6f} N |
| First active limit | none |

Stage 3 ends slightly behind the ideal Stage 2 position because the current
loop starts at the gravity-hold current and takes finite time to reach the
commanded torque current.

## Deliberate voltage-ceiling case

The same torque command is held for five seconds. The requested motor voltage
first exceeds the inverter's provisional voltage budget at
`t = {v['first_voltage_limit_time_s']:.3f} s`. At five seconds the current has
fallen to {v['endpoint_motor_current_a']:.6f} A and the acceleration is
{v['endpoint_acceleration_m_per_s2']:.6f} m/s^2, so the system approaches the
speed at which it can only support the payload against gravity.

## Five-second energy audit

| Destination | Energy |
| --- | ---: |
| Battery chemical energy | {v['endpoint_battery_chemical_energy_j']:.6f} J |
| Battery internal loss | {v['endpoint_battery_internal_loss_j']:.6f} J |
| Inverter loss | {v['endpoint_esc_loss_j']:.6f} J |
| Motor internal loss | {v['endpoint_motor_internal_loss_j']:.6f} J |
| Gearbox loss | {v['endpoint_gearbox_loss_j']:.6f} J |
| Stored mechanical + magnetic energy | {v['endpoint_stored_energy_change_j']:.6f} J |
| Residual | {v['endpoint_energy_residual_j']:.3e} J |

## Machine acceptance checks

{check_lines}

## Hardware-data gate (intentionally not passed)

{hardware_lines}

The exact owned ESC variant/revision, exact battery cells and topology, motor
inductance, and motor pole-pair count are still unknown. The current results
therefore validate the model structure and example arithmetic, not the final
hardware design.

The manufacturer maximum-output curve point is used only as a calibration
check. Its 163 A exceeds the product-page 100 A maximum and is never treated as
an allowed operating point.
"""
    path.write_text(text, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_baseline")
    parser.add_argument("--dt", type=float, default=0.001)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id) is None:
        raise SystemExit("run-id may contain only letters, numbers, '_' and '-'.")
    scenario_path = SIMULATION_ROOT / "scenarios" / "stage_03_electrical_1d.json"
    scenario = load_stage03_scenario(scenario_path)
    primary = simulate_stage03(scenario, "primary_stage_2_torque", args.dt)
    voltage_case = simulate_stage03(scenario, "voltage_ceiling", args.dt)
    curve_rows = validate_motor_curve(scenario)
    envelope_rows = run_envelope_sweep(scenario)
    convergence = run_stage03_convergence(scenario)
    acceptance = evaluate_stage03_acceptance(
        scenario, primary, voltage_case, curve_rows, convergence
    )

    output_dir = SIMULATION_ROOT / "results" / "stage_03" / args.run_id
    output_dir.mkdir(parents=True, exist_ok=True)
    write_rows(output_dir / "primary_time_history.csv", [asdict(row) for row in primary.samples])
    write_rows(output_dir / "voltage_ceiling_time_history.csv", [asdict(row) for row in voltage_case.samples])
    write_rows(output_dir / "motor_curve_validation.csv", curve_rows)
    write_rows(output_dir / "steady_envelope.csv", envelope_rows)
    write_rows(output_dir / "convergence.csv", convergence)
    write_stage03_time_history_svg(primary, voltage_case, output_dir / "time_histories.svg")
    write_stage03_envelope_svg(envelope_rows, output_dir / "steady_envelope.svg")

    code_paths = [
        SIMULATION_ROOT / "src" / "odm_sim" / "stage03.py",
        SIMULATION_ROOT / "src" / "odm_sim" / "stage03_plot.py",
        Path(__file__).resolve(),
    ]
    summary: dict[str, Any] = {
        "run_id": args.run_id,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scenario_id": scenario.scenario_id,
        "hardware_predictive": scenario.hardware_predictive,
        "scenario_sha256": sha256(scenario_path),
        "code_sha256": {path.name: sha256(path) for path in code_paths},
        "solver": {
            "name": "classical_fixed_step_rk4",
            "baseline_dt_s": args.dt,
            "convergence_dt_s": [0.001, 0.0005, 0.00025],
            "python": sys.version,
            "platform": platform.platform(),
            "random_seed": None,
        },
        "model_domain": "positive_motoring_only",
        "primary_case": result_summary(primary),
        "voltage_case": result_summary(voltage_case),
        "curve_validation": curve_rows,
        "envelope_rows": len(envelope_rows),
        "convergence": convergence,
        "acceptance": acceptance,
        "stage_gate": {
            "machine_checks_passed": acceptance["passed"],
            "hardware_data_gate_passed": acceptance["hardware_gate_passed"],
            "user_approval": "pending",
            "status": "awaiting_hardware_data_and_user_approval",
        },
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    write_report(output_dir / "report.md", summary)
    print(json.dumps(summary["stage_gate"], indent=2, sort_keys=True))
    print(f"Results: {output_dir}")
    return 0 if acceptance["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
