"""Run the Stage 4B constant-radius traction architecture screen."""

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

from odm_sim.stage04_architecture import (  # noqa: E402
    evaluate_architecture,
    load_stage04_architecture_scenario,
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_report(path: Path, result: dict[str, Any]) -> None:
    cases = {case["case"]: case for case in result["load_cases"]}
    worst = cases["single_line_conservative_transient"]
    checks = "\n".join(
        f"- [{'x' if passed else ' '}] `{name}`" for name, passed in result["checks"].items()
    )
    unresolved = "\n".join(f"- `{item}`" for item in result["unresolved_safety_critical_inputs"])
    text = f"""# Stage 4B Constant-radius Traction Architecture

**Active drivetrain development screen:** {'PASS' if result['development_checks_passed'] else 'FAIL'}  
**Hardware-prediction gate:** OPEN  
**Human-suspension gate:** OPEN / NOT APPROVED

The high-tension variable-radius storage drum from Stage 4A is removed from the
load path. A constant-radius traction capstan carries line tension; a separate
spool handles only the low-tension tail. A disconnect permits launch payout
without back-driving the motor and gearbox.

## Screened operating point

The scenario includes a 120 kg person plus a deliberately larger 40 kg carried
system allowance. The worst declared active case is one loaded line at
`{worst['required_line_force_n']:.1f} N`.

| Quantity | Result |
| --- | ---: |
| Effective capstan radius | 30 mm |
| Gear ratio | 16:1 |
| Gearbox output torque | {worst['required_gearbox_output_torque_n_m']:.1f} N m |
| Motor current | {worst['required_motor_current_a']:.1f} A |
| Motor speed | {worst['motor_speed_rpm']:.0f} rpm |
| Loaded battery current | {worst['battery_current_a']:.1f} A |
| Storage capacity per side | {result['storage_capacity_m']:.1f} m |
| Working line mass per side | {result['line_mass_per_side_kg']:.2f} kg |
| Provisional capstan traction capacity | {result['provisional_traction_capacity_n']:.0f} N |

The battery screen is `{result['battery']['topology']}`, 9 Ah, with
`{result['battery']['cell_mass_only_kg']:.2f} kg` of cells before BMS, conductors,
fusing, contactors, insulation, structure, and enclosure.

## Development checks

{checks}

## Safety boundary

The active drive pass is not a human-use pass. The low-stretch working line is
not treated as a fall-arrest system. A separate backup rope, fall arrester,
energy-management path, independently adequate anchor, compatible harness, and
rescue plan remain mandatory. The spring brake holds normal drivetrain load but
does not remove the need for that independent path.

The attachment baseline is restricted to a known engineered structural receiver
with a positive latch. The model does not claim that a hook can safely attach to
an arbitrary wall.

## Open safety-critical inputs

{unresolved}
"""
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_capstan")
    args = parser.parse_args()
    if re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id) is None:
        raise SystemExit("invalid run-id")
    scenario_path = SIMULATION_ROOT / "scenarios" / "stage_04b_feasible_architecture.json"
    code_path = SIMULATION_ROOT / "src" / "odm_sim" / "stage04_architecture.py"
    scenario = load_stage04_architecture_scenario(scenario_path)
    result = evaluate_architecture(scenario)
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
    output = SIMULATION_ROOT / "results" / "stage_04b" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    (output / "summary.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with (output / "load_case_screen.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(result["load_cases"][0]))
        writer.writeheader()
        writer.writerows(result["load_cases"])
    with (output / "friction_sensitivity.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(result["friction_sensitivity"][0]))
        writer.writeheader()
        writer.writerows(result["friction_sensitivity"])
    write_report(output / "report.md", result)
    print(
        json.dumps(
            {
                "development_checks_passed": result["development_checks_passed"],
                "hardware_prediction_gate_passed": result["hardware_prediction_gate_passed"],
                "human_suspension_gate_passed": result["human_suspension_gate_passed"],
                "results": str(output),
            },
            indent=2,
        )
    )
    return 0 if result["development_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
