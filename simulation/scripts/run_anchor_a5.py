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

from odm_sim.anchor_a5_dual_projectile_3d import (  # noqa: E402
    convergence_check,
    coordinate_rotation_check,
    evaluate_acceptance,
    geometry_gate_activity_check,
    load_anchor_a5_scenario,
    mirror_check,
    planar_reduction_check,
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
    passed = sum(bool(value) for value in summary["acceptance"].values())
    total = len(summary["acceptance"])
    lines = [
        "# Anchor Track A5 run report", "",
        f"- Scenario: `{summary['scenario_id']}`",
        f"- Run: `{summary['run_id']}`",
        f"- Development acceptance: **{'PASS' if passed == total else 'FAIL'} ({passed}/{total})**",
        "- Hardware predictive: **NO**", "",
        "| Case | Left result | Right result | dual candidate capture | peak body rotation (deg) | peak L / R tether (N) |",
        "|---|---|---|---:|---:|---:|",
    ]
    for name, row in summary["cases"].items():
        lines.append(
            f"| {name} | {row['left_terminal_state']} | {row['right_terminal_state']} | "
            f"{'yes' if row['dual_capture_classified'] else 'no'} | "
            f"{float(row['peak_body_rotation_rad']) * 180.0 / 3.141592653589793:.3f} | "
            f"{row['peak_left_tension_n']:.2f} / {row['peak_right_tension_n']:.2f} |"
        )
    lines.extend(["", "## Acceptance checks", ""])
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in summary["acceptance"].items())
    lines.extend([
        "", "## Interpretation", "",
        "A5 puts two independent A1 muzzle-exit handoffs, body-mounted guide points, rigid projectile attitudes, tension-only reduced tethers, body recoil moments, wind and oriented receiver planes on one continuous 3D flight timeline. Each receiver-frame impact is checked against four independent geometry gates, then passed to A3 only as a detached response estimate with prescribed proof disabled.",
        "",
        "A5 records the actual contact pose, velocity, attitude, spin, guide state, paid length, payout speed, tension and reduced effective mass. It deliberately does not call this an I2 handoff: A5B must couple contact, one canonical cable, proof, output rotor, drivetrain, controller and the Stage 8B body/harness without resetting any field.",
        "",
        "The internal launcher energy source remains the approved A1 muzzle-exit boundary. Flexible tether waves, detailed guide contact, wall structure, the articulated harness body and physical validation remain outside A5.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_dual_projectile_3d")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "anchor_a5_dual_projectile_3d.json")
    args = parser.parse_args()
    scenario_path = args.scenario.resolve()
    scenario = load_anchor_a5_scenario(scenario_path)
    results = run_all_cases(scenario)
    convergence = convergence_check(scenario, results)
    acceptance = evaluate_acceptance(scenario, results, convergence=convergence)
    output = SIMULATION_ROOT / "results" / "anchor_a5" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    for name, result in results.items():
        write_csv(output / f"{name}_time_history.csv", [asdict(row) for row in result.samples])
        write_csv(output / f"{name}_events.csv", list(result.events))
    model_path = SIMULATION_ROOT / "src" / "odm_sim" / "anchor_a5_dual_projectile_3d.py"
    dependency_paths = {
        "a2_scenario": scenario.a2_scenario_path,
        "a2_summary": scenario.a2_summary_path,
        "a3_scenario": scenario.a3_scenario_path,
        "a3_summary": scenario.a3_summary_path,
        "a4_summary": scenario.a4_summary_path,
        "stage08b_summary": scenario.stage08b_summary_path,
    }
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
        "dependencies": {
            name: {"path": str(path), "sha256": sha256(path)} for name, path in dependency_paths.items()
        },
        "solver": {
            "flight": "fixed-step classical RK4",
            "contact_capture": "detached A3 response estimate with proof disabled; not on the A5 event clock",
            "physics_time_step_s": scenario.physics_dt_s,
            "output_interval_s": scenario.output_interval_s,
        },
        "coupling_contract": {
            "launcher_boundary": "approved A1 muzzle-exit state at each body-mounted guide",
            "same_3d_guide_used_for_tether_force_and_body_moment": True,
            "same_3d_impact_used_for_receiver_geometry_gates": True,
            "a3_receives_complete_a5_contact_state": False,
            "one_canonical_cable_shared_with_stage04c": False,
            "proof_generated_by_common_drivetrain": False,
            "complete_i2_handoff_snapshot_available": False,
            "i2_handoff_ready": False,
        },
        "cases": {name: result.summary for name, result in results.items()},
        "events": {name: list(result.events) for name, result in results.items()},
        "planar_reduction": planar_reduction_check(scenario, results),
        "coordinate_rotation": coordinate_rotation_check(results),
        "mirror": mirror_check(results),
        "geometry_gate_activity": geometry_gate_activity_check(scenario),
        "convergence": convergence,
        "acceptance": acceptance,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
