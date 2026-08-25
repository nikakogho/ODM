from __future__ import annotations

import argparse
from copy import deepcopy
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

from odm_sim import stage09b3_changed_geometry_motion_3d as model  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json_clean(value: Any) -> Any:
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: _json_clean(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_clean(item) for item in value]
    return value


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(_json_clean(value), indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_report(path: Path, summary: dict[str, Any]) -> None:
    a, acceptance = summary["audit"], summary["acceptance"]
    n, mass = a["nominal"], a["mass_properties"]
    compare = a["comparison_to_stale_baseline"]
    settle = a["supported_settle"]
    lines = [
        "# Stage 9B-3 changed-geometry supported-motion report", "",
        f"- Development acceptance: **{'PASS' if all(acceptance.values()) else 'FAIL'} ({sum(acceptance.values())}/{len(acceptance)})**",
        "- Physical motion authorization: **NO**", "- Support release: **NO**",
        "- Hardware prediction or human-use conclusion: **NO**", "",
        "The old I2-2C motion is comparison data only. Stage 9B-3 reconstructs the same pre-ascent supported pose with the moved physical yoke eyes, explicit yoke mass distribution and a new cable pretension state, settles that state, and only then repeats the bounded motion.", "",
        "## Reconstructed boundary", "",
        f"- Worst-case person/system mass remains `{mass['aggregate_total_mass_kg']:.3f} kg` (`120 kg` person + `40 kg` total equipment).",
        f"- Stage 9B-2 yoke mass: `{mass['mass_kg']:.3f} kg`; remaining lower equipment allowance: `{mass['residual_lower_carried_equipment_mass_kg']:.3f} kg`.",
        f"- Lower-body COM moves `{1000.0 * sum(v*v for v in mass['lower_com_shift_local_m']) ** 0.5:.1f} mm` after replacing the old point-mass placeholder.",
        f"- Nominal cable-eye halfspan: `{1000.0 * a['geometry_local']['halfspan_m']:.0f} mm`.",
        f"- Omitted product-of-inertia ratio: `{100.0 * mass['discarded_product_inertia_ratio']:.2f}%`.", "",
        "The yoke is rigidly reduced to the lower/pelvic body. Stage 9B-1 already established static cable-to-webbing wrench closure, but dynamic strap stretch, slip and body contact migration remain absent.", "",
        "## Supported reconstruction and numerical reduction", "",
        f"- Four-second zero-command settling displacement: `{1000.0 * settle['com_displacement_m']:.3f} mm`.",
        f"- Final settling speed: `{settle['final_com_speed_m_per_s']:.3e} m/s`.",
        f"- Final segment angular speed: `{settle['final_maximum_segment_angular_speed_rad_per_s']:.3e} rad/s`.",
        f"- Full infinitesimal step versus two half steps: `{a['reconstruction']['infinitesimal']['full_vs_two_half_step_max_state_difference']:.3e}` maximum state difference.", "",
        "## Nominal changed-geometry ascent", "",
        f"- Achieved rise: `{n['achieved_rise_m']:.4f} m`; final error `{n['final_rise_error_m']:.4f} m`.",
        f"- Height overshoot: `{1000.0 * n['maximum_height_overshoot_m']:.1f} mm`.",
        f"- Peak tension/current: `{n['maximum_tension_n']:.1f} N / {n['maximum_phase_current_a']:.2f} A`.",
        f"- Peak body speed/angular speed: `{n['maximum_body_speed_m_per_s']:.4f} m/s / {n['maximum_body_angular_speed_rad_per_s']:.4f} rad/s`.",
        f"- Minimum wall force: `{n['minimum_wall_normal_during_motion_n']:.1f} N`; ground reaction remains `{n['maximum_ground_normal_n']:.1f} N`.",
        f"- Mechanical-energy residual: `{n['maximum_mechanical_energy_residual_j']:.3f} J`.", "",
        "## Comparison with stale virtual-connector motion", "",
        f"- Peak tension: `{compare['baseline_peak_tension_n']:.1f} -> {compare['changed_peak_tension_n']:.1f} N` ({100.0 * compare['peak_tension_change_fraction']:+.2f}%).",
        f"- Peak phase current: `{compare['baseline_peak_phase_current_a']:.2f} -> {compare['changed_peak_phase_current_a']:.2f} A` ({100.0 * compare['peak_current_change_fraction']:+.2f}%).",
        f"- Peak body angular speed: `{compare['baseline_peak_body_angular_speed_rad_per_s']:.4f} -> {compare['changed_peak_body_angular_speed_rad_per_s']:.4f} rad/s`.",
        "The increased rotation is explicitly retained. The baseline is not treated as a valid continuation or as a safety reference.", "",
        "## Campaigns", "",
        f"- Faults: `{len(a['fault_cases'])}` cases; every detector reaches a supported spring-brake hold.",
        f"- Yoke sensitivities: `{len(a['sensitivity_cases'])}` cases spanning 350–360 mm halfspan, ±25% yoke mass and +50% yoke inertia.",
        f"- Maximum campaign tension: `{a['maximum_dynamic_tension_across_campaign_n']:.1f} N`, or `{100.0 * a['dynamic_tension_fraction_of_static_development_envelope']:.1f}%` of the Stage 9B-2 development cable envelope.",
        f"- Half-step final-position/peak-tension differences: `{a['convergence']['final_position_difference_m']:.3e} m / {a['convergence']['peak_tension_difference_n']:.3f} N`.", "",
        "## Acceptance checks", "",
        *[f"- [{'x' if value else ' '}] `{name}`" for name, value in acceptance.items()], "",
        "## What remains absent", "",
        *[f"- {item}" for item in summary["not_modeled"]], "",
        "## Decision boundary", "",
        "Passing Stage 9B-3 validates only this reduced wall-supported simulation boundary. It does not validate an independent moving yoke, dynamic webbing/body contact, flexible cables, real component maps, free motion, falls, or human use. The next main-track stage is Stage 10A, the flexible-cable benchmark; Track A6 attachment refinement remains separate and must join before Stage 11 fault integration.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_changed_yoke_supported_motion_3d")
    parser.add_argument(
        "--scenario", type=Path,
        default=SIMULATION_ROOT / "scenarios" / "stage_09b3_changed_geometry_motion_3d.json",
    )
    args = parser.parse_args()
    scenario = model.load_scenario(args.scenario)
    audit, acceptance, results = model.analyze(scenario)
    nominal = results["nominal_short_supported_ascent"]
    checkpoint = model.seal_checkpoint(scenario, audit, acceptance, nominal)
    output = SIMULATION_ROOT / "results" / "stage_09b3" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    checkpoint_path = output / "stage_09b3_checkpoint.json"
    if checkpoint is None:
        checkpoint_path.unlink(missing_ok=True)
    else:
        write_json(checkpoint_path, checkpoint)

    for name, result in results.items():
        write_json(output / f"{name}_time_history.json", list(result.samples))
        write_json(output / f"{name}_events.json", list(result.events))
    write_json(output / "sensitivity_campaign.json", audit["sensitivity_cases"])
    write_json(output / "fault_campaign.json", audit["fault_cases"])
    write_json(output / "settle_history.json", audit["supported_settle"]["samples"])
    write_json(output / "comparison.json", audit["comparison_to_stale_baseline"])

    compact = deepcopy(audit)
    compact["supported_settle"].pop("samples", None)
    model_path = Path(model.__file__).resolve()
    summary = {
        "scenario_id": scenario.scenario_id, "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(), "python": platform.python_version(),
        "hardware_predictive": False, "motion_authorized": False,
        "support_release_authorized": False,
        "scenario_path": str(scenario.source_path), "scenario_sha256": sha256(scenario.source_path),
        "model_path": str(model_path), "model_sha256": sha256(model_path),
        "dependencies": {
            "stage09b2_checkpoint": {"path": str(scenario.stage09b2_checkpoint_path), "sha256": sha256(scenario.stage09b2_checkpoint_path), "integrity_sha256": scenario.stage09b2_checkpoint["integrity_sha256"]},
            "baseline_i2_2c_checkpoint": {"path": str(scenario.baseline_checkpoint_path), "sha256": sha256(scenario.baseline_checkpoint_path), "integrity_sha256": scenario.baseline_checkpoint["integrity_sha256"]},
        },
        "solver": {
            "reconstruction_settle_s": scenario.settle_duration_s,
            "reconstruction_time_step_s": scenario.settle_dt_s,
            "motion_time_step_s": scenario.baseline.physics_dt_s,
            "fine_motion_time_step_s": scenario.baseline.physics_dt_s / 2.0,
            "maximum_motion_duration_s": scenario.main_duration_s,
            "body_state_dimension": 26,
            "boundary": "physical yoke eyes fixed to lower body; cable force and moment applied at each eye",
        },
        "audit": compact, "acceptance": acceptance,
        "checkpoint_written": checkpoint is not None,
        "checkpoint_path": str(checkpoint_path) if checkpoint is not None else None,
        "not_modeled": list(scenario.not_modeled),
    }
    write_json(output / "summary.json", summary)

    baseline_history_path = scenario.baseline_summary_path.parent / "nominal_short_supported_ascent_time_history.json"
    baseline_history = json.loads(baseline_history_path.read_text(encoding="utf-8"))
    changed_history = list(nominal.samples)
    visual = {
        "status": "PASS" if all(acceptance.values()) else "FAIL",
        "simulation_only": True,
        "mass_properties": audit["mass_properties"],
        "geometry_local": audit["geometry_local"],
        "settle": {key: value for key, value in audit["supported_settle"].items() if key != "samples"},
        "comparison": audit["comparison_to_stale_baseline"],
        "baseline_motion": baseline_history[::5],
        "changed_motion": changed_history[::5],
        "faults": audit["fault_cases"],
        "sensitivities": audit["sensitivity_cases"],
        "acceptance": acceptance,
    }
    write_json(output / "visualization_data.json", visual)
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
