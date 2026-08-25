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

from odm_sim.integration_i2_braced_hold_3d import (  # noqa: E402
    convergence_check,
    drivetrain_algebraic_fixture,
    evaluate_acceptance,
    load_scenario,
    run_all_cases,
    seal_checkpoint,
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_safe(value: Any) -> Any:
    """Represent unevaluated fault-case extrema as JSON null, never Infinity/NaN."""

    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    return value


def write_report(path: Path, summary: dict[str, Any]) -> None:
    nominal = summary["cases"]["nominal_braced_zero_command_hold"]
    acceptance = summary["acceptance"]
    lines = [
        "# Integration Gate I2-1 run report",
        "",
        f"- Development acceptance: **{'PASS' if all(acceptance.values()) else 'FAIL'} ({sum(acceptance.values())}/{len(acceptance)})**",
        "- Hardware predictive: **NO**",
        "- Motion or support release authorized: **NO**",
        "",
        "I2-1 starts from the field-exact A5B checkpoint, retains the provisional braced fixture, locks both holding brakes, commands zero capstan motion, and advances the coupled 3D physics for two seconds.",
        "",
        "| Case | Terminal | Fault | Simulated I2 time (s) | RHS evaluations |",
        "|---|---|---|---:|---:|",
    ]
    for name, row in summary["cases"].items():
        lines.append(
            f"| {name} | {row['terminal_state']} | {row['fault_code']} | "
            f"{row['elapsed_time_s']:.3f} | {row['rhs_evaluations']} |"
        )
    lines.extend([
        "",
        "## What moved",
        "",
        f"- Body COM maximum excursion: `{nominal['maximum_body_com_excursion_m'] * 1000.0:.9f} mm`",
        f"- Projectile maximum excursion: `{nominal['maximum_projectile_position_excursion_m'] * 1000.0:.9f} mm`",
        f"- Maximum tension span: `{nominal['maximum_tension_span_n']:.9f} N`",
        f"- Paid cable-length change: `{nominal['maximum_paid_length_change_m']:.12f} m`",
        f"- Capstan angular displacement: `{nominal['maximum_axis_displacement_rad']:.12f} rad`",
        "",
        "## Loads and margins",
        "",
        f"- Final left/right line tension: `{nominal['final_left_tension_n']:.6f} / {nominal['final_right_tension_n']:.6f} N`",
        f"- Maximum braced-fixture horizontal utilization: `{100.0 * nominal['maximum_support_horizontal_utilization']:.2f}%` (development gate 80%)",
        f"- Maximum braced-fixture moment utilization: `{100.0 * nominal['maximum_support_moment_utilization']:.2f}%` (development gate 80%)",
        f"- Minimum static holding-brake capacity factor: `{nominal['minimum_holding_brake_capacity_factor']:.2f}`",
        "",
        "## Conservation and numerical checks",
        "",
        f"- Maximum step force/moment residual: `{nominal['maximum_step_force_residual_n']:.3e} N / {nominal['maximum_step_moment_residual_n_m']:.3e} N m`",
        f"- Maximum sampled mechanical-energy residual: `{nominal['maximum_sampled_mechanical_energy_residual_j']:.3e} J`",
        f"- Maximum electrical-power residual: `{nominal['maximum_electrical_power_residual_w']:.3e} W`",
        f"- Half-step final tension difference: `{summary['convergence']['final_tension_difference_n']:.3e} N`",
        f"- Half-step final temperature difference: `{summary['convergence']['final_temperature_difference_deg_c']:.3e} deg C`",
        "",
        "## Acceptance checks",
        "",
    ])
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in acceptance.items())
    lines.extend([
        "",
        "## Boundary",
        "",
        "This is a braced, zero-motion continuation—not a lift. It validates checkpoint continuity, coupled body/projectile/receiver/cable statics, locked drivetrain algebra, idle electrical and thermal evolution, support margin, conservation ledgers, interlocks, faults, and half-step convergence.",
        "",
        "It does not validate real drivetrain angular momentum during motion, distributed cable mass/sag/waves, measured capstan packaging, harness pressure, receiver or wall structure, support release, traversal, or human use. The Stage 5 output-referred inertia remains a generalized controller-axis value and is not counted as a measured physical rotating inertia.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_braced_hold_3d")
    parser.add_argument(
        "--scenario",
        type=Path,
        default=SIMULATION_ROOT / "scenarios" / "integration_i2_braced_hold_3d.json",
    )
    args = parser.parse_args()
    scenario = load_scenario(args.scenario)
    results = run_all_cases(scenario)
    nominal = results["nominal_braced_zero_command_hold"]
    convergence = convergence_check(scenario, nominal)
    acceptance = evaluate_acceptance(scenario, results, convergence)

    output = SIMULATION_ROOT / "results" / "integration_i2" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    for name, result in results.items():
        (output / f"{name}_time_history.json").write_text(
            json.dumps(result.samples, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        (output / f"{name}_events.json").write_text(
            json.dumps(result.events, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
    checkpoint_path = output / "i2_1_checkpoint.json"
    sealed_checkpoint = seal_checkpoint(nominal.checkpoint, acceptance)
    if sealed_checkpoint is not None:
        checkpoint_path.write_text(
            json.dumps(sealed_checkpoint, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
    else:
        checkpoint_path.unlink(missing_ok=True)

    model_path = SIMULATION_ROOT / "src" / "odm_sim" / "integration_i2_braced_hold_3d.py"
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
            "a5b_scenario": {
                "path": str(scenario.a5b_scenario_path),
                "sha256": sha256(scenario.a5b_scenario_path),
            },
            "a5b_snapshot": {
                "path": str(scenario.snapshot_path),
                "sha256": sha256(scenario.snapshot_path),
                "integrity_sha256": scenario.input_snapshot["integrity_sha256"],
            },
        },
        "solver": {
            "physics_time_step_s": scenario.physics_dt_s,
            "fine_physics_time_step_s": 0.5 * scenario.physics_dt_s,
            "output_interval_s": scenario.output_interval_s,
            "duration_s": scenario.duration_s,
            "common_coupled_state_dimension": 52,
            "integration_method": "classical RK4 with all coupled forces recomputed at every stage",
        },
        "drivetrain_algebraic_fixture": drivetrain_algebraic_fixture(scenario),
        "cases": {name: result.summary for name, result in results.items()},
        "events": {name: list(result.events) for name, result in results.items()},
        "convergence": convergence,
        "acceptance": acceptance,
        "checkpoint_written": sealed_checkpoint is not None,
        "checkpoint_path": str(checkpoint_path) if sealed_checkpoint is not None else None,
    }
    (output / "summary.json").write_text(
        json.dumps(json_safe(summary), indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
