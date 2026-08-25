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

from odm_sim.anchor_a1_launch import (  # noqa: E402
    convergence_check,
    evaluate_acceptance,
    load_anchor_a1_scenario,
    run_all_cases,
    zero_tether_hand_check,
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
        "# Track A1 run report", "",
        f"- Scenario: `{result['scenario_id']}`",
        f"- Run: `{result['run_id']}`",
        f"- Acceptance: **{'PASS' if all(result['acceptance'].values()) else 'FAIL'}**", "",
        "| Case | outcome | arrival (s) | arrival speed (m/s) | peak capstan (rpm) | peak tether tension (N) | energy residual (J) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for name, row in result["cases"].items():
        arrival = "—" if float(row["arrival_time_s"]) < 0 else f"{row['arrival_time_s']:.4f}"
        lines.append(
            f"| {name} | {row['terminal_state']} | {arrival} | "
            f"{row['arrival_projectile_speed_m_per_s']:.3f} | {row['peak_capstan_output_speed_rpm']:.1f} | "
            f"{row['peak_projectile_tether_tension_n']:.1f} | {row['maximum_absolute_energy_residual_j']:.6f} |"
        )
    lines.extend(["", "## Acceptance checks", ""])
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in result["acceptance"].items())
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_flaked_rope")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "anchor_a1_launch.json")
    args = parser.parse_args()
    scenario_path = args.scenario.resolve()
    scenario = load_anchor_a1_scenario(scenario_path)
    results = run_all_cases(scenario)
    acceptance = evaluate_acceptance(scenario, results)
    output = SIMULATION_ROOT / "results" / "anchor_a1" / args.run_id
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
        "model_sha256": sha256(SIMULATION_ROOT / "src" / "odm_sim" / "anchor_a1_launch.py"),
        "solver": {"physics_time_step_s": scenario.physics_dt_s, "output_interval_s": scenario.output_interval_s},
        "cases": {name: result.summary for name, result in results.items()},
        "zero_tether_hand_check": zero_tether_hand_check(scenario),
        "convergence": convergence_check(scenario),
        "acceptance": acceptance,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
