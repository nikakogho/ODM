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

from odm_sim.stage08b_coupled_dual_winch_3d import (  # noqa: E402
    convergence_check,
    coordinate_rotation_check,
    evaluate_acceptance,
    load_stage08b_scenario,
    mirror_check,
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
        "# Stage 8B run report", "",
        f"- Scenario: `{summary['scenario_id']}`",
        f"- Run: `{summary['run_id']}`",
        f"- Development acceptance: **{'PASS' if passed == total else 'FAIL'} ({passed}/{total})**",
        "- Hardware predictive: **NO**", "",
        "| Case | State / fault | final COM x / y / z (m) | peak L / R tension (N) | peak L / R current (A) |",
        "|---|---|---:|---:|---:|",
    ]
    for name, row in summary["cases"].items():
        if not row["feasible"]:
            lines.append(f"| {name} | {row['terminal_state']} / {row['fault_code']} | - | - | - |")
            continue
        lines.append(
            f"| {name} | {row['terminal_state']} / {row['fault_code']} | "
            f"{row['final_com_x_m']:.3f} / {row['final_com_y_m']:.3f} / {row['final_com_z_m']:.3f} | "
            f"{row['peak_left_tension_n']:.1f} / {row['peak_right_tension_n']:.1f} | "
            f"{row['peak_left_phase_current_a']:.1f} / {row['peak_right_phase_current_a']:.1f} |"
        )
    lines.extend(["", "## Acceptance checks", ""])
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in summary["acceptance"].items())
    lines.extend([
        "", "## Interpretation", "",
        "Stage 8B couples two independent sampled winch axes to the same 3D cable lengths, rates and tensions used by the Stage 8A articulated body. Operational cases contain no ideal cable-length override.",
        "",
        "The I1 supervisor pattern and Stage 5 actuator states are retained, but the I1 absolute 8.836 m paid-out path is deliberately not injected into the current approximately 4.4 m Stage 8A reduced-harness geometry. That exact 3D deployment-to-harness path transformation remains an Integration I2 gate.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_coupled_dual_winch")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "stage_08b_coupled_dual_winch_3d.json")
    args = parser.parse_args()
    scenario_path = args.scenario.resolve()
    scenario = load_stage08b_scenario(scenario_path)
    results = run_all_cases(scenario)
    convergence = convergence_check(scenario, results)
    acceptance = evaluate_acceptance(scenario, results, convergence=convergence)
    output = SIMULATION_ROOT / "results" / "stage_08b" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    for name, result in results.items():
        write_csv(output / f"{name}_time_history.csv", [asdict(row) for row in result.samples])
        write_csv(output / f"{name}_events.csv", list(result.events))
    model_path = SIMULATION_ROOT / "src" / "odm_sim" / "stage08b_coupled_dual_winch_3d.py"
    summary = {
        "scenario_id": scenario.scenario_id, "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(), "python": platform.python_version(),
        "hardware_predictive": False,
        "scenario_path": str(scenario_path), "scenario_sha256": sha256(scenario_path),
        "model_path": str(model_path), "model_sha256": sha256(model_path),
        "dependencies": {
            "stage08a_scenario_path": str(scenario.mechanics_path), "stage08a_scenario_sha256": sha256(scenario.mechanics_path),
            "stage08a_summary_path": str(scenario.mechanics_summary_path), "stage08a_summary_sha256": sha256(scenario.mechanics_summary_path),
            "stage05_scenario_path": str(scenario.drive_path), "stage05_scenario_sha256": sha256(scenario.drive_path),
            "stage05_summary_path": str(scenario.drive_summary_path), "stage05_summary_sha256": sha256(scenario.drive_summary_path),
            "i1_scenario_path": str(scenario.i1_path), "i1_scenario_sha256": sha256(scenario.i1_path),
            "i1_summary_path": str(scenario.i1_summary_path), "i1_summary_sha256": sha256(scenario.i1_summary_path),
        },
        "solver": {
            "body": "fixed-step classical RK4 with held actuator state",
            "actuators": "semi-implicit fixed-step",
            "controller": "sampled zero-order hold",
            "physics_time_step_s": scenario.physics_dt_s,
            "controller_period_s": scenario.drive.controller_period_s,
            "output_interval_s": scenario.output_interval_s,
        },
        "coupling_contract": {
            "left_rest_length_equation": "initial_static_rest_left - actual_left_rope_transport",
            "right_rest_length_equation": "initial_static_rest_right - actual_right_rope_transport",
            "operational_ideal_rest_command_present": False,
            "coordinated_fault_stop": scenario.coordinated_fault_stop,
            "i1_absolute_paid_out_length_m": scenario.i1.handoff.paid_out_length_m,
            "i1_absolute_length_injected_into_stage08a_geometry": False,
        },
        "cases": {name: result.summary for name, result in results.items()},
        "events": {name: list(result.events) for name, result in results.items()},
        "coordinate_rotation": coordinate_rotation_check(results),
        "out_of_plane_mirror": mirror_check(results),
        "convergence": convergence,
        "acceptance": acceptance,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
