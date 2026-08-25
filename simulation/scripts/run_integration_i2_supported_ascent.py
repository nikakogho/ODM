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

from odm_sim.integration_i2_supported_ascent_3d import (  # noqa: E402
    convergence_check,
    evaluate_acceptance,
    load_scenario,
    run_all_cases,
    seal_checkpoint,
    stress_sweep,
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
    nominal = summary["cases"]["nominal_short_supported_ascent"]
    acceptance = summary["acceptance"]
    events = summary["events"]["nominal_short_supported_ascent"]
    event_times = {row["event"]: row["elapsed_i2_2c_s"] for row in events}
    lines = [
        "# Integration Gate I2-2C short wall-supported ascent report",
        "",
        f"- Development acceptance: **{'PASS' if all(acceptance.values()) else 'FAIL'} ({sum(acceptance.values())}/{len(acceptance)})**",
        "- Hardware predictive: **NO**",
        "- Real-world motion or support release authorized: **NO**",
        "",
        "I2-2C imports every runtime field from the sealed I2-2B state, then models a 0.50 m force-driven rise. Both receivers and drive clutches remain retained, the compliant wall pad remains loaded, and ground load is forbidden during ascent.",
        "",
        "## Nominal sequence",
        "",
        "| Event | Elapsed I2-2C time (s) |",
        "|---|---:|",
    ]
    for name in (
        "sealed_i2_2b_checkpoint_imported_field_exact",
        "wall_contact_two_receivers_and_both_brakes_verified",
        "state_brake_release_clutches_retained",
        "state_force_driven_wall_supported_ascent",
        "commanded_height_band_entered",
        "target_settled_begin_spring_brake_application",
        "short_ascent_brake_hold_observation_complete",
    ):
        if name in event_times:
            lines.append(f"| `{name}` | {event_times[name]:.3f} |")
    lines.extend([
        "",
        "## Nominal result",
        "",
        f"- Rise: `{nominal['achieved_rise_m']:.4f} m` requested `{nominal['commanded_rise_m']:.4f} m`; final error `{1000.0 * nominal['final_rise_error_m']:.2f} mm`; maximum transient height overshoot `{1000.0 * nominal['maximum_height_overshoot_m']:.2f} mm`.",
        f"- Final line tension: `{nominal['final_left_tension_n']:.2f} / {nominal['final_right_tension_n']:.2f} N`; peak `{nominal['maximum_tension_n']:.2f} N`.",
        f"- Wall normal: minimum during motion `{nominal['minimum_wall_normal_during_motion_n']:.2f} N`, peak `{nominal['maximum_wall_contact_force_n']:.2f} N`; maximum penetration `{1000.0 * nominal['maximum_wall_penetration_m']:.2f} mm`.",
        f"- Ground normal: peak `{nominal['maximum_ground_normal_n']:.6f} N`.",
        f"- Final COM/angular speed: `{nominal['final_com_speed_m_per_s']:.3e} m/s`, `{nominal['final_body_angular_speed_rad_per_s']:.3e} rad/s`.",
        f"- Peak body speed/current: `{nominal['maximum_body_speed_m_per_s']:.3f} m/s`, `{nominal['maximum_phase_current_a']:.2f} A`.",
        "",
        "## Numerical and conservation checks",
        "",
        f"- Checkpoint import/diagnostic mismatch: `{nominal['checkpoint_import_max_abs_error']:.3e}`, `{nominal['runtime_tension_diagnostic_mismatch_n']:.3e} N`.",
        f"- Cable/endpoint residual: `{nominal['maximum_cable_transport_or_endpoint_residual']:.3e}`.",
        f"- Linear/angular momentum residual: `{nominal['maximum_linear_momentum_residual_n_s']:.3e} N s`, `{nominal['maximum_angular_momentum_residual_n_m_s']:.3e} N m s`.",
        f"- Mechanical/electrical/thermal residual maxima: `{nominal['maximum_mechanical_energy_residual_j']:.3e} J`, `{nominal['maximum_electrical_power_residual_w']:.3e} W`, `{nominal['maximum_thermal_energy_residual_j']:.3e} J`.",
        f"- Half-step final-position/peak-tension/ascent-duration differences: `{summary['convergence']['final_position_difference_m']:.3e} m`, `{summary['convergence']['peak_tension_difference_n']:.3e} N`, `{summary['convergence']['ascent_duration_difference_s']:.3e} s`.",
        "",
        "## Injected faults",
        "",
        "| Case | Detected fault | Terminal | Maximum post-fault descent (m) |",
        "|---|---|---|---:|",
    ])
    for name, row in summary["cases"].items():
        if name == "nominal_short_supported_ascent":
            continue
        lines.append(f"| `{name}` | `{row['fault_code']}` | `{row['terminal_state']}` | {row['fault_descent_m']:.4f} |")
    lines.extend(["", "## Bounded stress sweep", "", "| Variant | Completed | Rise (m) | Minimum wall normal (N) | Peak tension (N) |", "|---|---:|---:|---:|---:|"])
    for name, row in summary["stress_sweep"].items():
        lines.append(f"| `{name}` | {'yes' if row['completed'] else 'no'} | {row['achieved_rise_m']:.4f} | {row['minimum_wall_normal_during_motion_n']:.1f} | {row['maximum_tension_n']:.1f} |")
    lines.extend(["", "## Acceptance checks", ""])
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in acceptance.items())
    lines.extend([
        "",
        "## Boundary and remaining work",
        "",
        "This gate demonstrates a numerically consistent short supported ascent only inside the declared lumped-parameter model. It does not validate a person-carrying device. Detailed harness routing, strap contact and anatomy; distributed cable mass, sag and guide contact; measured drivetrain inertias and maps; receiver/wall/chassis structure; environmental loads; tolerance, wear and common-cause analysis remain outside this gate and must be integrated before the final 3D digital twin.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_short_supported_ascent_3d")
    parser.add_argument(
        "--scenario", type=Path,
        default=SIMULATION_ROOT / "scenarios" / "integration_i2_supported_ascent_3d.json",
    )
    args = parser.parse_args()
    scenario = load_scenario(args.scenario)
    results = run_all_cases(scenario)
    nominal = results["nominal_short_supported_ascent"]
    convergence = convergence_check(scenario, nominal)
    stress = stress_sweep(scenario)
    acceptance = evaluate_acceptance(scenario, results, convergence, stress)
    sealed = seal_checkpoint(nominal.checkpoint, acceptance)

    output = SIMULATION_ROOT / "results" / "integration_i2_supported_ascent" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    for name, result in results.items():
        (output / f"{name}_time_history.json").write_text(
            json.dumps(json_safe(result.samples), indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
        (output / f"{name}_events.json").write_text(
            json.dumps(json_safe(result.events), indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
    checkpoint_path = output / "i2_2c_checkpoint.json"
    if sealed is not None:
        checkpoint_path.write_text(json.dumps(json_safe(sealed), indent=2, allow_nan=False) + "\n", encoding="utf-8")
    else:
        checkpoint_path.unlink(missing_ok=True)

    model_path = SIMULATION_ROOT / "src" / "odm_sim" / "integration_i2_supported_ascent_3d.py"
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
            "i2_2b_scenario": {"path": str(scenario.i22b_scenario_path), "sha256": sha256(scenario.i22b_scenario_path)},
            "i2_2b_model": {"path": str(scenario.i22b_model_path), "sha256": sha256(scenario.i22b_model_path)},
            "i2_2b_checkpoint": {"path": str(scenario.checkpoint_path), "sha256": sha256(scenario.checkpoint_path), "integrity_sha256": scenario.checkpoint["integrity_sha256"]},
        },
        "solver": {
            "physics_time_step_s": scenario.physics_dt_s,
            "fine_physics_time_step_s": 0.5 * scenario.physics_dt_s,
            "controller_period_s": scenario.controller_period_s,
            "output_interval_s": scenario.output_interval_s,
            "duration_s": scenario.duration_s,
            "body_state_dimension": 26,
            "retained_projectile_mode": "rigid_keeper_constraint_at_exact_sealed_pose",
            "integration_method": "classical RK4 body dynamics plus cable transport, drive, electrical, battery and thermal state integration",
        },
        "cases": {name: result.summary for name, result in results.items()},
        "events": {name: list(result.events) for name, result in results.items()},
        "convergence": convergence,
        "stress_sweep": stress,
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
        "faults": {name: row.summary for name, row in results.items() if name != "nominal_short_supported_ascent"},
        "stress_sweep": stress,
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
