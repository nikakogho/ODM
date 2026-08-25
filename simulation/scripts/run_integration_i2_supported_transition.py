from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import platform
from pathlib import Path
import sys
from typing import Any


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.integration_i2_supported_transition_3d import (  # noqa: E402
    convergence_check,
    evaluate_acceptance,
    load_scenario,
    run_all_cases,
    seal_checkpoint,
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_safe(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    return value


def write_report(path: Path, summary: dict[str, Any]) -> None:
    nominal = summary["cases"]["nominal_supported_transition"]
    acceptance = summary["acceptance"]
    events = summary["events"]["nominal_supported_transition"]
    event_times = {row["event"]: row["elapsed_i2_2b_s"] for row in events}
    lines = [
        "# Integration Gate I2-2B supported transition report",
        "",
        f"- Development acceptance: **{'PASS' if all(acceptance.values()) else 'FAIL'} ({sum(acceptance.values())}/{len(acceptance)})**",
        "- Hardware predictive: **NO**",
        "- Support release or unsupported ascent authorized: **NO**",
        "",
        "I2-2B starts at the sealed I2-1 state and performs the first force-driven motion. It retains a declared support boundary throughout: braced fixture, finite ground contact, or finite compliant wall pad.",
        "",
        "## Nominal sequence",
        "",
        "| Event | Elapsed I2-2B time (s) |",
        "|---|---:|",
    ]
    for name in (
        "state_brake_release_clutch_retained",
        "state_controlled_proof_tension_reduction",
        "low_tension_settled",
        "state_brace_to_ground_transfer",
        "brace_load_zero_ground_support_and_low_tension_verified",
        "state_force_driven_ground_approach",
        "compliant_wall_contact_confirmed",
        "state_ground_to_cable_wall_load_transfer",
        "full_vertical_cable_load_and_wall_contact_settled",
        "state_supported_brake_hold",
    ):
        if name in event_times:
            lines.append(f"| `{name}` | {event_times[name]:.3f} |")
    lines.extend([
        "",
        "## Final supported state",
        "",
        f"- Final line tension: `{nominal['final_left_tension_n']:.3f} / {nominal['final_right_tension_n']:.3f} N`; recomputed full-support target `{nominal['final_full_support_target_n']:.3f} N`.",
        f"- Final wall normal and penetration: `{nominal['final_wall_normal_n']:.3f} N`, `{1000.0 * nominal['final_wall_penetration_m']:.3f} mm`.",
        f"- Final ground normal: `{nominal['final_ground_normal_n']:.6f} N`; the ground boundary remains available but unloaded.",
        f"- Final COM speed and body angular speed: `{nominal['final_com_speed_m_per_s']:.3e} m/s`, `{nominal['final_body_angular_speed_rad_per_s']:.3e} rad/s`.",
        "",
        "## Dynamic maxima",
        "",
        f"- Peak line tension/current: `{nominal['maximum_tension_n']:.2f} N`, `{nominal['maximum_phase_current_a']:.2f} A`.",
        f"- Ground/wall utilization: `{100.0 * nominal['maximum_ground_utilization']:.1f}%`, `{100.0 * nominal['maximum_wall_utilization']:.1f}%`.",
        f"- Wall force/penetration: `{nominal['maximum_wall_contact_force_n']:.1f} N`, `{1000.0 * nominal['maximum_wall_penetration_m']:.2f} mm`.",
        f"- Body speed/angular speed: `{nominal['maximum_body_speed_m_per_s']:.3f} m/s`, `{nominal['maximum_body_angular_speed_rad_per_s']:.3f} rad/s`.",
        f"- Motor/ESC temperature: `{nominal['peak_motor_temperature_deg_c']:.2f} / {nominal['peak_esc_temperature_deg_c']:.2f} deg C`.",
        "",
        "## Numerical and invariant checks",
        "",
        f"- State import max error: `{nominal['checkpoint_import_max_abs_error']:.3e}`.",
        f"- Cable/endpoint residual: `{nominal['maximum_cable_transport_or_endpoint_residual']:.3e}`.",
        f"- Linear/angular momentum residual: `{nominal['maximum_linear_momentum_residual_n_s']:.3e} N s`, `{nominal['maximum_angular_momentum_residual_n_m_s']:.3e} N m s`.",
        f"- Mechanical-energy residual: `{nominal['maximum_mechanical_energy_residual_j']:.3e} J`.",
        f"- Half-step final-position/peak-tension/event-time differences: `{summary['convergence']['final_position_difference_m']:.3e} m`, `{summary['convergence']['peak_tension_difference_n']:.3e} N`, `{summary['convergence']['wall_contact_event_time_difference_s']:.3e} s`.",
        "",
        "## Fault cases",
        "",
        "| Case | Detected fault | Terminal | Observed duration (s) |",
        "|---|---|---|---:|",
    ])
    for name, row in summary["cases"].items():
        if name == "nominal_supported_transition":
            continue
        lines.append(f"| `{name}` | `{row['fault_code']}` | `{row['terminal_state']}` | {row['elapsed_time_s']:.3f} |")
    lines.extend(["", "## Acceptance checks", ""])
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in acceptance.items())
    lines.extend([
        "",
        "## Model boundary",
        "",
        "The articulated body remains a continuous 26-state 3D model. A5B already resolved projectile impact and keeper closure at microsecond-scale contact steps; I2-2B therefore uses an explicit rigid keeper constraint at each exact sealed projectile pose and recomputes receiver reactions at every force evaluation. The body-to-wall pad remains compliant and unilateral.",
        "",
        "The 0.33 kg m^2 output inertia remains a generalized controller coordinate. Separate motor, gear, capstan and brake inertias are not known, so physical drivetrain angular momentum and housing reaction are not claimed. Distributed cable physics, gait/feet, anatomical wall-pad pressure, actual harness routing, and structure remain future gates.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_supported_transition_3d")
    parser.add_argument(
        "--scenario", type=Path,
        default=SIMULATION_ROOT / "scenarios" / "integration_i2_supported_transition_3d.json",
    )
    args = parser.parse_args()
    scenario = load_scenario(args.scenario)
    results = run_all_cases(scenario)
    nominal = results["nominal_supported_transition"]
    convergence = convergence_check(scenario, nominal)
    acceptance = evaluate_acceptance(scenario, results, convergence)
    sealed = seal_checkpoint(nominal.checkpoint, acceptance)

    output = SIMULATION_ROOT / "results" / "integration_i2_supported_transition" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    for name, result in results.items():
        (output / f"{name}_time_history.json").write_text(
            json.dumps(json_safe(result.samples), indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
        (output / f"{name}_events.json").write_text(
            json.dumps(json_safe(result.events), indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
    checkpoint_path = output / "i2_2b_checkpoint.json"
    if sealed is not None:
        checkpoint_path.write_text(json.dumps(json_safe(sealed), indent=2, allow_nan=False) + "\n", encoding="utf-8")
    else:
        checkpoint_path.unlink(missing_ok=True)

    model_path = SIMULATION_ROOT / "src" / "odm_sim" / "integration_i2_supported_transition_3d.py"
    summary = {
        "scenario_id": scenario.scenario_id,
        "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "hardware_predictive": False,
        "motion_authorized": False,
        "support_release_authorized": False,
        "scenario_path": str(scenario.source_path),
        "scenario_sha256": sha256(scenario.source_path),
        "model_path": str(model_path),
        "model_sha256": sha256(model_path),
        "dependencies": {
            "i2_1_scenario": {"path": str(scenario.i21_scenario_path), "sha256": sha256(scenario.i21_scenario_path)},
            "i2_1_model": {"path": str(scenario.i21_model_path), "sha256": sha256(scenario.i21_model_path)},
            "i2_1_checkpoint": {"path": str(scenario.checkpoint_path), "sha256": sha256(scenario.checkpoint_path), "integrity_sha256": scenario.checkpoint["integrity_sha256"]},
            "i2_2a_scenario": {"path": str(scenario.i22a_scenario_path), "sha256": sha256(scenario.i22a_scenario_path)},
            "i2_2a_model": {"path": str(scenario.i22a_model_path), "sha256": sha256(scenario.i22a_model_path)},
            "i2_2a_summary": {"path": str(scenario.i22a_summary_path), "sha256": sha256(scenario.i22a_summary_path)},
        },
        "solver": {
            "physics_time_step_s": scenario.physics_dt_s,
            "fine_physics_time_step_s": 0.5 * scenario.physics_dt_s,
            "controller_period_s": scenario.controller_period_s,
            "output_interval_s": scenario.output_interval_s,
            "duration_s": scenario.duration_s,
            "body_state_dimension": 26,
            "retained_projectile_mode": "rigid_keeper_constraint_at_exact_sealed_pose",
            "integration_method": "classical RK4 body dynamics with paid-length transport evaluated at every RK stage; generalized axes and electrical states at physics step",
        },
        "cases": {name: result.summary for name, result in results.items()},
        "events": {name: list(result.events) for name, result in results.items()},
        "convergence": convergence,
        "acceptance": acceptance,
        "checkpoint_written": sealed is not None,
        "checkpoint_path": str(checkpoint_path) if sealed is not None else None,
    }
    (output / "summary.json").write_text(
        json.dumps(json_safe(summary), indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    visual = {
        "status": "PASS" if all(acceptance.values()) else "FAIL",
        "nominal_summary": nominal.summary,
        "nominal_events": list(nominal.events),
        "nominal_samples": list(nominal.samples),
        "faults": {name: row.summary for name, row in results.items() if name != "nominal_supported_transition"},
        "acceptance": acceptance,
        "convergence": convergence,
    }
    (output / "visualization_data.json").write_text(
        json.dumps(json_safe(visual), indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
