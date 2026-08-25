from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import platform
from pathlib import Path
import sys
from typing import Any


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.stage08a_multibody_3d import (  # noqa: E402
    command_plan,
    convergence_check,
    coordinate_rotation_check,
    evaluate_acceptance,
    free_fall_hand_check,
    load_stage08a_scenario,
    run_all_cases,
    stage07_reduction_check,
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_report(path: Path, summary: dict[str, Any]) -> None:
    lines = [
        "# Stage 8A run report", "",
        f"- Scenario: `{summary['scenario_id']}`",
        f"- Run: `{summary['run_id']}`",
        f"- Development acceptance: **{'PASS' if all(summary['acceptance'].values()) else 'FAIL'}**",
        "- Hardware predictive: **NO**", "",
        "| Case | Status | final COM x / y / z (m) | peak L / R tension (N) | peak relative rotation (deg) | max joint gap (mm) |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for name, row in summary["cases"].items():
        if not row["feasible"]:
            lines.append(f"| {name} | deliberately rejected | - | - | - | - |")
            continue
        lines.append(
            f"| {name} | completed | {row['final_com_x_m']:.3f} / {row['final_com_y_m']:.3f} / {row['final_com_z_m']:.3f} | "
            f"{row['peak_left_tension_n']:.1f} / {row['peak_right_tension_n']:.1f} | "
            f"{row['peak_relative_rotation_rad'] * 180.0 / 3.141592653589793:.2f} | "
            f"{row['maximum_joint_position_gap_m'] * 1000.0:.4f} |"
        )
    lines.extend(["", "## Acceptance checks", ""])
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in summary["acceptance"].items())
    lines.extend([
        "", "## Interpretation", "",
        "Stage 8A verifies the 3D mechanics kernel only. It does not yet couple the Stage 5 motor, battery, brake, clutch, controller or thermal states, and it does not represent the detailed harness or launch system.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_mechanics_kernel")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "stage_08a_multibody_3d.json")
    args = parser.parse_args()
    scenario_path = args.scenario.resolve()
    scenario = load_stage08a_scenario(scenario_path)
    results = run_all_cases(scenario)
    convergence = convergence_check(scenario, results)
    acceptance = evaluate_acceptance(scenario, results, convergence=convergence)
    output = SIMULATION_ROOT / "results" / "stage_08a" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    for name, result in results.items():
        write_csv(output / f"{name}_time_history.csv", [asdict(row) for row in result.samples])
        write_csv(output / f"{name}_events.csv", list(result.events))
    model_path = SIMULATION_ROOT / "src" / "odm_sim" / "stage08a_multibody_3d.py"
    summary = {
        "scenario_id": scenario.scenario_id,
        "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "hardware_predictive": False,
        "scenario_path": str(scenario_path),
        "scenario_sha256": sha256(scenario_path),
        "model_path": str(model_path),
        "model_sha256": sha256(model_path),
        "stage07_scenario_path": str(scenario.stage07_scenario_path),
        "stage07_scenario_sha256": sha256(scenario.stage07_scenario_path),
        "stage07_summary_path": str(scenario.stage07_summary_path),
        "stage07_summary_sha256": sha256(scenario.stage07_summary_path),
        "solver": {"method": "fixed-step classical RK4", "physics_time_step_s": scenario.physics_dt_s, "output_interval_s": scenario.output_interval_s},
        "body": {"total_mass_kg": scenario.total_mass_kg, "lower_mass_kg": scenario.lower_mass_kg, "upper_mass_kg": scenario.upper_mass_kg},
        "command_plans": {case.name: asdict(command_plan(scenario, case)) for case in scenario.cases},
        "cases": {name: result.summary for name, result in results.items()},
        "stage07_reduction": stage07_reduction_check(scenario, results),
        "coordinate_rotation": coordinate_rotation_check(scenario, results),
        "free_fall_hand_check": free_fall_hand_check(scenario, results["free_fall_3d"]),
        "convergence": convergence,
        "acceptance": acceptance,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
