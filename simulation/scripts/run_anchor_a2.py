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

from odm_sim.anchor_a2_trajectory import (  # noqa: E402
    convergence_check,
    evaluate_acceptance,
    load_anchor_a2_scenario,
    mirror_check,
    run_all_cases,
    vacuum_ballistic_check,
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
        "# Track A2 run report", "",
        f"- Scenario: `{result['scenario_id']}`",
        f"- Run: `{result['run_id']}`",
        f"- Acceptance: **{'PASS' if all(result['acceptance'].values()) else 'FAIL'}**", "",
        "| Case | outcome | time (s) | terminal y (m) | speed (m/s) | incidence (deg) | peak tension (N) | max sag (m) |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, row in result["cases"].items():
        lines.append(
            f"| {name} | {row['terminal_state']} | {row['terminal_time_s']:.4f} | "
            f"{row['terminal_y_m']:.4f} | {row['terminal_speed_m_per_s']:.3f} | "
            f"{row['incidence_angle_from_target_normal_deg']:.2f} | {row['peak_tether_tension_n']:.2f} | "
            f"{row['maximum_estimated_sag_m']:.3f} |"
        )
    lines.extend(["", "## Verification", "",
                  f"- Vacuum analytic position error: `{result['vacuum_ballistic_check']['absolute_difference_m']:.3e} m`",
                  f"- Zero-gravity mirror error: `{result['mirror_check']['absolute_difference_m']:.3e} m`",
                  f"- Refined-step target-y difference: `{result['convergence']['target_y_difference_m']:.3e} m`",
                  f"- Refined-step terminal-speed difference: `{result['convergence']['terminal_speed_difference_m_per_s']:.3e} m/s`",
                  "", "## Acceptance checks", ""])
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in result["acceptance"].items())
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_reduced_tether")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "anchor_a2_trajectory.json")
    args = parser.parse_args()
    scenario_path = args.scenario.resolve()
    scenario = load_anchor_a2_scenario(scenario_path)
    results = run_all_cases(scenario)
    acceptance = evaluate_acceptance(scenario, results)
    output = SIMULATION_ROOT / "results" / "anchor_a2" / args.run_id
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
        "model_sha256": sha256(SIMULATION_ROOT / "src" / "odm_sim" / "anchor_a2_trajectory.py"),
        "solver": {"physics_time_step_s": scenario.physics_dt_s, "output_interval_s": scenario.output_interval_s},
        "cases": {name: result.summary for name, result in results.items()},
        "vacuum_ballistic_check": vacuum_ballistic_check(scenario),
        "mirror_check": mirror_check(scenario),
        "convergence": convergence_check(scenario),
        "acceptance": acceptance,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
