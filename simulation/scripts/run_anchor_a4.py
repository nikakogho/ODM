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

from odm_sim.anchor_a4_control import (  # noqa: E402
    convergence_check,
    evaluate_acceptance,
    load_anchor_a4_scenario,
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
        "# Track A4 run report", "",
        f"- Scenario: `{summary['scenario_id']}`",
        f"- Run: `{summary['run_id']}`",
        f"- Acceptance: **{'PASS' if all(summary['acceptance'].values()) else 'FAIL'}**", "",
        "| Case | final global state | left / right | rewind denied | retraction | final height (m) |",
        "|---|---|---|---:|---|---:|",
    ]
    for name, row in summary["cases"].items():
        lines.append(
            f"| {name} | {row['final_global_state']} | {row['final_left_state']} / {row['final_right_state']} | "
            f"{row['rewind_denied_count']} | {'yes' if row['retraction_started'] else 'no'} | {row['final_payload_height_m']:.3f} |"
        )
    lines.extend(["", "## Acceptance checks", ""])
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in summary["acceptance"].items())
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_dual_command_interlocks")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "anchor_a4_remote_faults.json")
    args = parser.parse_args()
    scenario_path = args.scenario.resolve()
    scenario = load_anchor_a4_scenario(scenario_path)
    results = run_all_cases(scenario)
    acceptance = evaluate_acceptance(scenario, results)
    output = SIMULATION_ROOT / "results" / "anchor_a4" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    for name, result in results.items():
        write_csv(output / f"{name}_time_history.csv", [asdict(row) for row in result.samples])
        write_csv(output / f"{name}_events.csv", list(result.events))
    summary = {
        "scenario_id": scenario.scenario_id, "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(), "python": platform.python_version(),
        "scenario_path": str(scenario_path), "scenario_sha256": sha256(scenario_path),
        "a2_summary_path": str(scenario.a2_summary_path), "a2_summary_sha256": sha256(scenario.a2_summary_path),
        "a3_summary_path": str(scenario.a3_summary_path), "a3_summary_sha256": sha256(scenario.a3_summary_path),
        "i1_scenario_path": str(scenario.i1_scenario_path), "i1_scenario_sha256": sha256(scenario.i1_scenario_path),
        "model_sha256": sha256(SIMULATION_ROOT / "src" / "odm_sim" / "anchor_a4_control.py"),
        "controller": {"period_s": scenario.controller_period_s, "output_interval_s": scenario.output_interval_s},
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
