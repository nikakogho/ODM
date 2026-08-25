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

from odm_sim.integration_i1 import (  # noqa: E402
    convergence_check,
    evaluate_acceptance,
    load_i1_scenario,
    proof_interpretation,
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
        "# Integration Gate I1 run report", "",
        f"- Scenario: `{summary['scenario_id']}`",
        f"- Run: `{summary['run_id']}`",
        f"- Acceptance: **{'PASS' if all(summary['acceptance'].values()) else 'FAIL'}**", "",
        "| Case | terminal state | fault | inherited slack (m) | peak tension (N) | final height (m) |",
        "|---|---|---|---:|---:|---:|",
    ]
    for name, row in summary["cases"].items():
        lines.append(
            f"| {name} | {row['final_supervisor_state']} | {row['fault_code']} | "
            f"{row['inherited_slack_m']:.6f} | {row['peak_line_tension_n']:.1f} | "
            f"{row['final_payload_position_m']:.3f} |"
        )
    p = summary["proof_interpretation"]
    lines.extend([
        "", "## Proof interpretation", "",
        f"- 160 kg payload weight: `{p['payload_weight_n']:.1f} N`",
        f"- A3 prescribed receiver qualification load: `{p['a3_prescribed_proof_n']:.1f} N`",
        f"- Runtime line-path seat check: `{p['runtime_seat_check_n']:.1f} N`",
        f"- Mirrored anchor elevation angle: `{p['anchor_angle_above_horizontal_deg']:.2f} deg`",
        f"- One-side proof horizontal/vertical force: `{p['one_side_proof_horizontal_force_n']:.1f} / {p['one_side_proof_vertical_force_n']:.1f} N`",
        f"- Minimum ground-friction coefficient for an unrestrained one-side proof: `{p['minimum_ground_friction_coefficient_for_unrestrained_one_side_proof']:.2f}`",
        "", "## Acceptance checks", "",
    ])
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in summary["acceptance"].items())
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_continuous_handoff")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "integration_i1_deployment_retraction.json")
    args = parser.parse_args()
    scenario_path = args.scenario.resolve()
    scenario = load_i1_scenario(scenario_path)
    results = run_all_cases(scenario)
    acceptance = evaluate_acceptance(scenario, results)
    output = SIMULATION_ROOT / "results" / "integration_i1" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    for name, result in results.items():
        write_csv(output / f"{name}_time_history.csv", [asdict(row) for row in result.samples])
        write_csv(output / f"{name}_events.csv", list(result.events))
    summary = {
        "scenario_id": scenario.scenario_id, "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(), "python": platform.python_version(),
        "scenario_path": str(scenario_path), "scenario_sha256": sha256(scenario_path),
        "a3_summary_path": str(scenario.a3_summary_path), "a3_summary_sha256": sha256(scenario.a3_summary_path),
        "stage05_scenario_path": str(scenario.stage05_path), "stage05_scenario_sha256": sha256(scenario.stage05_path),
        "model_sha256": sha256(SIMULATION_ROOT / "src" / "odm_sim" / "integration_i1.py"),
        "solver": {"physics_time_step_s": scenario.physics_dt_s, "output_interval_s": scenario.output_interval_s},
        "handoff": asdict(scenario.handoff), "cases": {name: result.summary for name, result in results.items()},
        "events": {name: list(result.events) for name, result in results.items()},
        "proof_interpretation": proof_interpretation(scenario),
        "convergence": convergence_check(scenario), "acceptance": acceptance,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
