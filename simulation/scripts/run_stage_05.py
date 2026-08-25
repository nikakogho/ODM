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

from odm_sim.stage05_control import (  # noqa: E402
    convergence_check,
    evaluate_acceptance,
    external_backdrive_screen,
    load_stage05_scenario,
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
        "# Stage 5 run report", "",
        f"- Scenario: `{result['scenario_id']}`",
        f"- Run: `{result['run_id']}`",
        f"- Acceptance: **{'PASS' if all(result['acceptance'].values()) else 'FAIL'}**", "",
        "| Case | terminal state | fault | peak tension (N) | peak phase current (A) | regen (J) | brake (J) |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for name, row in result["cases"].items():
        lines.append(
            f"| {name} | {row['final_supervisor_state']} | {row['fault_code']} | "
            f"{row['peak_line_tension_n']:.1f} | {row['peak_phase_current_a']:.2f} | "
            f"{row['regenerated_energy_j']:.2f} | {row['brake_energy_j']:.2f} |"
        )
    lines.extend(["", "## Acceptance checks", ""])
    lines.extend(f"- [{'x' if passed else ' '}] `{name}`" for name, passed in result["acceptance"].items())
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_sampled_controller")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "stage_05_controller_thermal.json")
    args = parser.parse_args()
    scenario_path = args.scenario.resolve()
    scenario = load_stage05_scenario(scenario_path)
    results = run_all_cases(scenario)
    acceptance = evaluate_acceptance(scenario, results)
    output = SIMULATION_ROOT / "results" / "stage_05" / args.run_id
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
        "model_sha256": sha256(SIMULATION_ROOT / "src" / "odm_sim" / "stage05_control.py"),
        "solver": {"physics_time_step_s": scenario.physics_dt_s, "controller_period_s": scenario.controller_period_s, "output_interval_s": scenario.output_interval_s},
        "cases": {name: result.summary for name, result in results.items()},
        "acceptance": acceptance,
        "external_backdrive_screen": external_backdrive_screen(scenario),
        "convergence": convergence_check(scenario),
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
