from __future__ import annotations

import argparse
import csv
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

from odm_sim.integration_i2_motion_geometry_3d import load_scenario, run_comparison  # noqa: E402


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
    comparison = summary["comparison"]
    current = comparison["paths"]["current_braced"]
    revised = comparison["paths"]["revised_receivers"]
    approach = comparison["paths"]["wall_approach"]
    full = current["full_vertical_support"]
    proof = current["seat_proof"]
    best = revised["best_ground_supported_candidate"]
    wall_start, wall_end = approach["ascent"][0], approach["ascent"][-1]
    acceptance = comparison["acceptance"]
    lines = [
        "# Integration Gate I2-2A static 3D geometry report",
        "",
        f"- Development acceptance: **{'PASS' if all(acceptance.values()) else 'FAIL'} ({sum(acceptance.values())}/{len(acceptance)})**",
        "- Hardware predictive: **NO**",
        "- Motor motion or support release authorized: **NO**",
        "- Recommended path for the next dynamic model: **low-tension ground-supported approach, then designed wall contact**",
        "",
        "This is a no-motion wrench comparison from the sealed I2-1 pose. It asks what force and moment another support must supply after the two cable forces and gravity are applied.",
        "",
        "## What the current geometry means",
        "",
        f"At the 300 N-per-line seat proof, the lines supply `{proof['wrench']['net_line_force_n'][1]:.1f} N` upward but also `{proof['wrench']['net_line_force_n'][2]:.1f} N` toward the wall. Friction alone is below its limit, but the required ground center of pressure is `{proof['ground']['required_cop_offset_from_com_projection_m'][1]:.3f} m` forward of the COM projection, versus the provisional `{summary['inputs']['ground_support_half_length_m']:.3f} m` half-length. Therefore the existing support cannot be interpreted as ordinary feet.",
        "",
        f"To support all `{comparison['body_mass_kg']:.0f} kg` vertically at the present receiver geometry requires `{full['wrench']['maximum_line_tension_n']:.1f} N` per line and creates `{full['wrench']['net_line_force_n'][2]:.1f} N` of forward pull plus `{abs(full['wrench']['net_line_moment_about_com_n_m'][0]):.1f} N m` of pitch moment. The candidate line/drive screen is not the immediate blocker (`{100.0 * full['wrench']['line_capacity_utilization']:.1f}%` utilization); support geometry is.",
        "",
        "## Three-path comparison",
        "",
        "| Path | Static result | What would make it real |",
        "|---|---|---|",
        f"| A. Current receivers + retained support | Full weight passes only if a true structural brace supplies `{full['brace']['horizontal_reaction_n']:.0f} N`; a 1.5x screen calls for `{full['brace']['required_horizontal_rating_at_load_factor_n']:.0f} N`. | Design and validate a body/fixture connection and an external load path; shoes are not that brace. |",
        f"| B. Closer/higher receivers | Best of `{revised['candidate_count']}` front-wall geometries cuts forward pull by `{100.0 * revised['best_forward_force_reduction_fraction']:.1f}%`, but still leaves `{best['airborne_force_residual_n']:.1f} N` and `{best['airborne_moment_residual_n_m']:.1f} N m` unsupported. | A nearly overhead anchor plus revised harness routing, or another contact, is still required. Higher alone is not equilibrium. |",
        f"| C. Ground approach + wall contact | All `{len(approach['approach'])}` low-tension ground stations and all `{len(approach['ascent'])}` full-weight wall-ascent stations through `{approach['wall_ascent_target_m']:.1f} m` pass the declared static screens. | Dynamically model tension reduction, supported approach, wall-contact acquisition and load transfer before commanding motion. |",
        "",
        "## Selected static envelope",
        "",
        f"The proposed approach tension is `{approach['approach_tension_each_n']:.0f} N` per line. At the starting pose its worst ground/support-polygon utilization is `{100.0 * approach['maximum_approach_ground_utilization']:.1f}%` against an 80% gate. This only proves a stationary wrench can fit inside the provisional ground envelope; it does not model a step or claim that a person can safely walk under tension.",
        "",
        f"At the wall, full vertical support begins at `{wall_start['wrench']['maximum_line_tension_n']:.1f} N` per line with `{wall_start['wall']['wall_normal_n']:.1f} N` wall normal. After `{wall_end['rise_m']:.1f} m` of rise it uses `{wall_end['wrench']['maximum_line_tension_n']:.1f} N` per line and `{wall_end['wall']['wall_normal_n']:.1f} N` wall normal. These depend directly on the editable 0.45 m COM standoff and 0.60 m contact half-height.",
        "",
        "## Acceptance checks",
        "",
    ]
    lines.extend(f"- [{'x' if value else ' '}] `{name}`" for name, value in acceptance.items())
    lines.extend([
        "",
        "## Boundary and next gate",
        "",
        "I2-2A issues no motor command and contains no time integration. Its recommendation selects only the geometry/support sequence for I2-2B. I2-2B must start from the sealed I2-1 state, retain support, model brake/clutch/controller transitions and body-ground contact continuously, and fail closed for sensor, contact or tension faults. It may not release ground or wall support merely because this static screen passes.",
        "",
        "Human gait, dynamic transfer, wall-pad compliance/pressure, detailed harness routing, distributed cable dynamics and real structure remain outside this result and are listed in the machine-readable summary.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_motion_geometry_3d")
    parser.add_argument(
        "--scenario", type=Path,
        default=SIMULATION_ROOT / "scenarios" / "integration_i2_motion_geometry_3d.json",
    )
    args = parser.parse_args()
    scenario = load_scenario(args.scenario)
    comparison = run_comparison(scenario)
    output = SIMULATION_ROOT / "results" / "integration_i2_geometry" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    model_path = SIMULATION_ROOT / "src" / "odm_sim" / "integration_i2_motion_geometry_3d.py"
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
            "i2_1_scenario": {"path": str(scenario.i2_1_scenario_path), "sha256": sha256(scenario.i2_1_scenario_path)},
            "i2_1_model": {"path": str(scenario.i2_1_model_path), "sha256": sha256(scenario.i2_1_model_path)},
            "i2_1_checkpoint": {"path": str(scenario.checkpoint_path), "sha256": sha256(scenario.checkpoint_path)},
            "cable_component": {"path": str(scenario.cable_path), "sha256": sha256(scenario.cable_path)},
            "architecture_scenario": {"path": str(scenario.architecture_path), "sha256": sha256(scenario.architecture_path)},
        },
        "inputs": {
            "ground_support_half_length_m": scenario.ground_half_length_m,
            "ground_support_half_width_m": scenario.ground_half_width_m,
            "ground_friction_coefficient": scenario.ground_mu,
            "wall_contact_com_standoff_m": scenario.wall_standoff_m,
            "wall_contact_half_height_m": scenario.wall_half_height_m,
            "wall_contact_half_width_m": scenario.wall_half_width_m,
            "wall_contact_normal_capacity_n": scenario.wall_normal_capacity_n,
            "structural_brace_horizontal_capacity_n": scenario.brace_horizontal_capacity_n,
            "structural_brace_moment_capacity_n_m": scenario.brace_moment_capacity_n_m,
        },
        "comparison": comparison,
    }
    (output / "summary.json").write_text(
        json.dumps(json_safe(summary), indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    grid = comparison["paths"]["revised_receivers"]["grid"]
    with (output / "revised_receiver_grid.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(grid[0]))
        writer.writeheader()
        writer.writerows(grid)
    visual = {
        "status": "PASS" if all(comparison["acceptance"].values()) else "FAIL",
        "motion_authorized": False,
        "body_mass_kg": comparison["body_mass_kg"],
        "line_capacity_n": comparison["line_capacity_n"],
        "current": {
            "proof": comparison["paths"]["current_braced"]["seat_proof"],
            "full": comparison["paths"]["current_braced"]["full_vertical_support"],
            "maximum_feet_only_fraction": comparison["paths"]["current_braced"]["ground_support_envelope"]["maximum_feasible_fraction"],
        },
        "revised": {
            "best": comparison["paths"]["revised_receivers"]["best_ground_supported_candidate"],
            "airborne_pass_count": comparison["paths"]["revised_receivers"]["airborne_equilibrium_pass_count"],
            "candidate_count": comparison["paths"]["revised_receivers"]["candidate_count"],
        },
        "approach": {
            "forward_travel_m": comparison["paths"]["wall_approach"]["forward_travel_m"],
            "tension_each_n": comparison["paths"]["wall_approach"]["approach_tension_each_n"],
            "max_ground_utilization": comparison["paths"]["wall_approach"]["maximum_approach_ground_utilization"],
            "approach": comparison["paths"]["wall_approach"]["approach"],
            "ascent": comparison["paths"]["wall_approach"]["ascent"],
        },
        "acceptance": comparison["acceptance"],
    }
    (output / "visualization_data.json").write_text(
        json.dumps(json_safe(visual), indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(comparison["acceptance"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
