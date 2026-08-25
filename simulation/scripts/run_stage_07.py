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

from odm_sim.stage07_articulated_body_2d import (  # noqa: E402
    command_plan,
    convergence_check,
    evaluate_acceptance,
    free_fall_hand_check,
    load_stage07_scenario,
    run_all_cases,
    simple_pendulum_benchmark,
    stage06_reduction_check,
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


def write_report(path: Path, result: dict[str, Any]) -> None:
    lines = [
        "# Stage 7 run report", "",
        f"- Scenario: `{result['scenario_id']}`",
        f"- Run: `{result['run_id']}`",
        f"- Acceptance: **{'PASS' if all(result['acceptance'].values()) else 'FAIL'}**", "",
        "| Case | final COM x / y (m) | peak upper angle (deg) | peak relative joint angle (deg) | peak L / R tension (N) | peak joint force (N) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, row in result["cases"].items():
        lines.append(
            f"| {name} | {row['final_com_x_m']:.3f} / {row['final_com_y_m']:.3f} | "
            f"{row['peak_absolute_upper_angle_rad'] * 180.0 / 3.141592653589793:.2f} | "
            f"{row['peak_absolute_relative_joint_angle_rad'] * 180.0 / 3.141592653589793:.2f} | "
            f"{row['peak_left_tension_n']:.1f} / {row['peak_right_tension_n']:.1f} | {row['peak_joint_force_n']:.1f} |"
        )
    lines.extend(["", "## Acceptance checks", ""])
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in result["acceptance"].items())
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_reduced_harness")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "stage_07_articulated_body_2d.json")
    args = parser.parse_args()
    scenario_path = args.scenario.resolve()
    scenario = load_stage07_scenario(scenario_path)
    results = run_all_cases(scenario)
    convergence = convergence_check(scenario, results)
    acceptance = evaluate_acceptance(scenario, results, convergence=convergence)
    output = SIMULATION_ROOT / "results" / "stage_07" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    for name, result in results.items():
        write_csv(output / f"{name}_time_history.csv", [asdict(row) for row in result.samples])
        write_csv(output / f"{name}_events.csv", list(result.events))
    summary = {
        "scenario_id": scenario.scenario_id,
        "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "scenario_path": str(scenario_path),
        "scenario_sha256": sha256(scenario_path),
        "stage06_scenario_path": str(scenario.stage06_scenario_path),
        "stage06_scenario_sha256": sha256(scenario.stage06_scenario_path),
        "stage06_summary_path": str(scenario.stage06_summary_path),
        "stage06_summary_sha256": sha256(scenario.stage06_summary_path),
        "model_sha256": sha256(SIMULATION_ROOT / "src" / "odm_sim" / "stage07_articulated_body_2d.py"),
        "solver": {"physics_time_step_s": scenario.physics_dt_s, "output_interval_s": scenario.output_interval_s},
        "body": {"total_mass_kg": scenario.total_mass_kg, "lower_mass_kg": scenario.lower_mass_kg, "upper_mass_kg": scenario.upper_mass_kg},
        "command_plans": {case.name: asdict(command_plan(scenario, case)) for case in scenario.cases},
        "cases": {name: result.summary for name, result in results.items()},
        "stage06_reduction": stage06_reduction_check(scenario, results["com_attachment_stage06_reduction"]),
        "free_fall_hand_check": free_fall_hand_check(scenario, results["free_fall_articulated_body"]),
        "pendulum_benchmark": simple_pendulum_benchmark(scenario),
        "convergence": convergence,
        "acceptance": acceptance,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
