"""Run the parameter-driven Stage 4A sizing screen."""

from __future__ import annotations

import argparse
import csv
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

from odm_sim.stage04_sizing import (  # noqa: E402
    evaluate_design,
    load_stage04_sizing_scenario,
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def flatten_rows(result: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for case in result["load_cases"]:
        for state in case["states"]:
            rows.append(
                {
                    "case": case["case"],
                    "active_lines": case["active_lines"],
                    "moving_mass_kg": case["moving_mass_kg"],
                    "battery_current_a": case["battery_current_a"],
                    "loaded_bus_voltage_v": case["loaded_bus_voltage_v"],
                    **state,
                }
            )
    return rows


def write_report(path: Path, result: dict[str, Any]) -> None:
    checks = "\n".join(
        f"- [{'x' if passed else ' '}] `{name}`"
        for name, passed in result["checks"].items()
    )
    cases = {row["case"]: row for row in result["load_cases"]}
    transient = cases["single_line_conservative_transient"]
    full = transient["states"][1]
    text = f"""# Stage 4A Parameterized Sizing Screen

**Development checks:** {'PASS' if result['development_checks_passed'] else 'FAIL'}  
**Hardware-prediction gate:** OPEN  
**User gate:** PENDING

This algebraic screen consumes the scenario file rather than hard-coding mass,
gear ratio, battery, drum, cable, or operating requirements. Replacing an input
changes the forces, torque, current, speed, voltage, capacity, and pass/fail
checks without changing model code.

## Current provisional requirement and candidate

- Maximum person mass: 120 kg
- Provisional carried system allowance: 15 kg
- Evaluated moving mass: {result['moving_mass_kg']:.3f} kg
- Candidate battery: synthetic 18S
- Candidate gearbox: synthetic 30:1, 80% worst-case motoring efficiency
- Drum: 25 mm core, 65 mm flange radius, 120 mm usable width
- Cable: synthetic 4 mm, 2500 N working-load input

These are design variables, not selected products or safety-approved values.

## Most demanding declared case

The provisional single-line transient case requests
`{transient['required_force_per_line_n']:.3f} N` per line. At a full drum it
requires:

| Quantity | Value |
| --- | ---: |
| Gearbox output torque | {full['required_gearbox_output_torque_n_m']:.3f} N m |
| Motor torque | {full['required_motor_torque_n_m']:.3f} N m |
| Motor current | {full['required_motor_current_a']:.3f} A |
| Motor speed | {full['motor_speed_rpm']:.3f} rpm |
| Loaded battery current | {transient['battery_current_a']:.3f} A |

The approximate discrete-layer spool capacity is
`{result['spool_capacity_m']:.3f} m` per side versus a provisional 25 m
requirement.

## Checks

{checks}

## Meaning of the pass

This pass establishes only that one provisional parameter set clears the
declared algebraic envelopes. The transient multiplier, cable working load,
gearbox rating, battery model, thermal capacity, fatigue, anchor capacity,
harness loads, redundancy, and human-injury criteria are not validated.

Exact unknown inputs remain machine-visible and keep the hardware-prediction
gate open.
"""
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_baseline")
    args = parser.parse_args()
    if re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id) is None:
        raise SystemExit("invalid run-id")
    scenario_path = SIMULATION_ROOT / "scenarios" / "stage_04_parameterized_sizing.json"
    code_path = SIMULATION_ROOT / "src" / "odm_sim" / "stage04_sizing.py"
    scenario = load_stage04_sizing_scenario(scenario_path)
    result = evaluate_design(scenario)
    result.update(
        {
            "run_id": args.run_id,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "scenario_sha256": sha256(scenario_path),
            "code_sha256": sha256(code_path),
            "python": sys.version,
            "platform": platform.platform(),
            "user_approval": "pending",
        }
    )
    output = SIMULATION_ROOT / "results" / "stage_04" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    (output / "summary.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    rows = flatten_rows(result)
    with (output / "load_case_screen.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_report(output / "report.md", result)
    print(json.dumps({
        "development_checks_passed": result["development_checks_passed"],
        "hardware_prediction_gate_passed": result["hardware_prediction_gate_passed"],
        "results": str(output),
    }, indent=2))
    return 0 if result["development_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
