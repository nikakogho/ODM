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

from odm_sim.stage06_two_cable_2d import (  # noqa: E402
    ballistic_hand_check,
    command_plan,
    convergence_check,
    evaluate_acceptance,
    load_stage06_scenario,
    pendulum_hand_check,
    run_all_cases,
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
        "# Stage 6 run report", "",
        f"- Scenario: `{result['scenario_id']}`",
        f"- Run: `{result['run_id']}`",
        f"- Acceptance: **{'PASS' if all(result['acceptance'].values()) else 'FAIL'}**", "",
        "| Case | outcome | final x (m) | final y (m) | peak left (N) | peak right (N) | peak speed (m/s) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for name, row in result["cases"].items():
        if not row["feasible"]:
            lines.append(f"| {name} | {row['terminal_state']} | — | — | — | — | — |")
            continue
        lines.append(
            f"| {name} | {row['terminal_state']} | {row['final_position_x_m']:.4f} | "
            f"{row['final_position_y_m']:.4f} | {row['peak_left_tension_n']:.1f} | "
            f"{row['peak_right_tension_n']:.1f} | {row['peak_speed_m_per_s']:.3f} |"
        )
    lines.extend(["", "## Acceptance checks", ""])
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in result["acceptance"].items())
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_two_cable_geometry")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "stage_06_two_cable_2d.json")
    args = parser.parse_args()
    scenario_path = args.scenario.resolve()
    scenario = load_stage06_scenario(scenario_path)
    results = run_all_cases(scenario)
    acceptance = evaluate_acceptance(scenario, results)
    output = SIMULATION_ROOT / "results" / "stage_06" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    for name, result in results.items():
        if result.samples:
            write_csv(output / f"{name}_time_history.csv", [asdict(row) for row in result.samples])
        write_csv(output / f"{name}_events.csv", list(result.events))
    ballistic = results["both_lines_slack_ballistic"]
    pendulum = results["single_left_line_pendulum"]
    summary = {
        "scenario_id": scenario.scenario_id,
        "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "scenario_path": str(scenario_path),
        "scenario_sha256": sha256(scenario_path),
        "model_sha256": sha256(SIMULATION_ROOT / "src" / "odm_sim" / "stage06_two_cable_2d.py"),
        "solver": {"physics_time_step_s": scenario.physics_dt_s, "output_interval_s": scenario.output_interval_s},
        "command_plans": {case.name: asdict(command_plan(scenario, case)) for case in scenario.cases},
        "cases": {name: result.summary for name, result in results.items()},
        "ballistic_hand_check": ballistic_hand_check(scenario, ballistic),
        "pendulum_hand_check": pendulum_hand_check(scenario, pendulum),
        "convergence": convergence_check(scenario),
        "acceptance": acceptance,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
