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

from odm_sim.anchor_a3_contact import (  # noqa: E402
    convergence_check,
    evaluate_acceptance,
    load_anchor_a3_scenario,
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


def write_report(path: Path, summary: dict[str, Any]) -> None:
    lines = [
        "# Track A3 run report", "",
        f"- Scenario: `{summary['scenario_id']}`",
        f"- Run: `{summary['run_id']}`",
        f"- Acceptance: **{'PASS' if all(summary['acceptance'].values()) else 'FAIL'}**", "",
        "| Case | terminal state | contact peak (N) | keeper peak (N) | added slack (m) | final output (rpm) |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for name, row in summary["cases"].items():
        lines.append(
            f"| {name} | {row['terminal_state']} | {row['peak_normal_contact_force_n']:.1f} | "
            f"{row['peak_keeper_force_n']:.1f} | {row['added_slack_after_impact_m']:.3f} | "
            f"{row['final_capstan_output_speed_rpm']:.1f} |"
        )
    lines.extend(["", "## Convergence", "",
                  f"- Peak contact difference: `{summary['convergence']['peak_contact_force_difference_n']:.4f} N`",
                  f"- Peak keeper difference: `{summary['convergence']['peak_keeper_force_difference_n']:.4f} N`",
                  f"- Added-slack difference: `{summary['convergence']['added_slack_difference_m']:.6f} m`",
                  "", "## Acceptance checks", ""])
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in summary["acceptance"].items())
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_engineered_receiver")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "anchor_a3_contact_capture.json")
    args = parser.parse_args()
    scenario_path = args.scenario.resolve()
    scenario = load_anchor_a3_scenario(scenario_path)
    results = run_all_cases(scenario)
    acceptance = evaluate_acceptance(scenario, results)
    output = SIMULATION_ROOT / "results" / "anchor_a3" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    for name, result in results.items():
        write_csv(output / f"{name}_time_history.csv", [asdict(row) for row in result.samples])
        write_csv(output / f"{name}_events.csv", list(result.events))
    summary = {
        "scenario_id": scenario.scenario_id, "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(), "python": platform.python_version(),
        "scenario_path": str(scenario_path), "scenario_sha256": sha256(scenario_path),
        "model_sha256": sha256(SIMULATION_ROOT / "src" / "odm_sim" / "anchor_a3_contact.py"),
        "solver": {"physics_time_step_s": scenario.physics_dt_s, "output_interval_s": scenario.output_interval_s},
        "cases": {name: result.summary for name, result in results.items()},
        "events": {name: list(result.events) for name, result in results.items()},
        "convergence": convergence_check(scenario), "acceptance": acceptance,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
