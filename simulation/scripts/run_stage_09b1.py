from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import platform
from pathlib import Path
import sys
from typing import Any


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim import stage09b1_routed_static_harness_3d as model  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_report(path: Path, summary: dict[str, Any]) -> None:
    audit, acceptance = summary["audit"], summary["acceptance"]
    geometry = audit["geometry"]
    frame = audit["frame_equilibrium"]
    route = audit["route_network"]
    friction = audit["friction"]
    stress = audit["stress_sweep"]
    load_imbalance = audit["load_imbalance_sweep"]
    lines = [
        "# Stage 9B-1 routed static 3D harness report",
        "",
        f"- Development acceptance: **{'PASS' if all(acceptance.values()) else 'FAIL'} ({sum(acceptance.values())}/{len(acceptance)})**",
        "- Topology: **bilateral rigid pelvic yoke + eight tension-only routed branches**",
        "- Body/runtime advance: **NO**",
        "- Hardware predictive: **NO**",
        "- Motion or support release authorized: **NO**",
        "",
        "Stage 9B-1 is a static topology gate. It asks whether one explicit 3D load path can balance the inherited Stage 9A cable loads without hiding forces in a virtual connector. It does not validate a manufactured yoke, a selected harness, or body motion.",
        "",
        "## Why the connector changed",
        "",
        f"- The inherited virtual connector is `{1000.0 * geometry['minimum_inherited_connector_body_clearance_m']:.1f} mm` inside a provisional body proxy.",
        f"- Each replacement cable eye moves about `{1000.0 * geometry['maximum_connector_relocation_m']:.1f} mm` and has `{1000.0 * geometry['minimum_cable_eye_body_clearance_m']:.1f} mm` minimum proxy clearance.",
        f"- The closest sampled yoke member surface has `{1000.0 * geometry['minimum_frame_member_body_clearance_m']:.1f} mm` clearance.",
        "- This relocation makes every earlier motion result stale. The static inherited cable tensions are reused only as a load case; motion must be rerun from the changed geometry in a later gate.",
        "",
        "## Nominal static solution",
        "",
        f"- Inherited cable tension per side: `{frame['cables']['left']['inherited_tension_n']:.2f} N`.",
        f"- Full-yoke force residual: `{frame['force_residual_n']:.3e} N`; moment residual: `{frame['moment_residual_n_m']:.3e} N m`.",
        f"- Branch range: `{audit['sizing']['minimum_branch_tension_n']:.2f}` to `{audit['sizing']['maximum_branch_tension_n']:.2f} N`; all eight remain in tension.",
        f"- Maximum modeled elastic take-up: `{1000.0 * audit['sizing']['maximum_required_take_up_m']:.3f} mm` versus `{1000.0 * audit['sizing']['adjuster_available_travel_m']:.1f} mm` provisional travel.",
        "",
        "| Branch | Tension (N) | Straight span (mm) | Sized reference length (mm) |",
        "|---|---:|---:|---:|",
    ]
    for name, row in frame["branches"].items():
        lines.append(
            f"| `{name}` | {row['tension_n']:.2f} | {1000.0 * row['straight_span_m']:.1f} | {1000.0 * row['sized_reference_length_m']:.1f} |"
        )
    lines.extend([
        "",
        "## Routed contact and friction",
        "",
        f"- Finest route mesh: `{route['finest_mesh_count']}` segments per branch; last-refinement maximum length change `{1000.0 * route['maximum_last_refinement_route_length_difference_m']:.3f} mm`.",
        f"- Maximum penetration into an undeclared body proxy: `{route['maximum_unmodeled_penetration_m']:.3e} m`.",
        f"- Maximum declared-proxy chord sag in the displayed polyline: `{1000.0 * route['maximum_declared_polyline_chord_penetration_m']:.3f} mm`; contact vertices themselves remain projected to the surface.",
        f"- Body force/moment ledger closure: `{route['body_force_closure_n']:.3e} N`, `{route['body_moment_closure_n_m']:.3e} N m`.",
        f"- Minimum nominal capstan-style stick-capacity margin: `{friction['minimum_capacity_margin_ratio']:.3f}x`.",
        "- Reported pressure is descriptive model output only. There is no comfort, injury, fit, or human-acceptance threshold in this gate.",
        "",
        "## 27-case adaptation stress sweep",
        "",
        "The sweep combines three harness-fit scales (0.90/1.00/1.10), three yoke halfspans (330/340/350 mm), and three provisional friction coefficients (0.25/0.30/0.35).",
        "",
        f"- Feasible cases: `{stress['feasible_case_count']}/{stress['case_count']}`.",
        f"- Tension envelope: `{stress['minimum_tension_n']:.2f}` to `{stress['maximum_tension_n']:.2f} N`.",
        f"- Minimum cable-eye/member clearance: `{1000.0 * stress['minimum_cable_eye_clearance_m']:.1f}` / `{1000.0 * stress['minimum_frame_clearance_m']:.1f} mm`.",
        f"- Minimum friction-capacity margin: `{stress['minimum_friction_capacity_margin_ratio']:.3f}x`.",
        "",
        "These are software development gates around provisional dimensions, not tolerance certification or a 120 kg human-use claim.",
        "",
        "## Independent cable-load stress sweep",
        "",
        "Each inherited cable load is independently multiplied by 0.80/1.00/1.20, producing nine symmetric and asymmetric static load cases.",
        "",
        f"- Feasible cases: `{load_imbalance['feasible_case_count']}/{load_imbalance['case_count']}`.",
        f"- Branch tension envelope: `{load_imbalance['minimum_branch_tension_n']:.2f}` to `{load_imbalance['maximum_branch_tension_n']:.2f} N`.",
        f"- Minimum friction-capacity margin: `{load_imbalance['minimum_friction_capacity_margin_ratio']:.3f}x`.",
        "- This is a static imbalance screen, not a transient shock or slack-pickup simulation.",
        "",
        "## Acceptance checks",
        "",
        *[f"- [{'x' if value else ' '}] `{name}`" for name, value in acceptance.items()],
        "",
        "## Still absent",
        "",
        *[f"- {item}" for item in summary["not_modeled"]],
        "",
        "The next gate must select or parameterize the yoke section, joints, fasteners, webbing terminations and harness interface, then check structural stresses and manufacturability. Only after that static hardware model is sealed should the relocated-eye geometry be reintegrated into the coupled 3D motion model.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_bilateral_pelvic_yoke_3d")
    parser.add_argument(
        "--scenario",
        type=Path,
        default=SIMULATION_ROOT / "scenarios" / "stage_09b1_routed_static_harness_3d.json",
    )
    args = parser.parse_args()
    scenario = model.load_scenario(args.scenario)
    audit, acceptance = model.analyze(scenario)
    checkpoint = model.seal_checkpoint(scenario, audit, acceptance)
    output = SIMULATION_ROOT / "results" / "stage_09b1" / args.run_id
    output.mkdir(parents=True, exist_ok=True)

    checkpoint_path = output / "stage_09b1_checkpoint.json"
    if checkpoint is None:
        checkpoint_path.unlink(missing_ok=True)
    else:
        _write_json(checkpoint_path, checkpoint)

    finest_count = str(audit["route_network"]["finest_mesh_count"])
    finest_routes = audit["route_network"]["meshes"][finest_count]
    _write_json(output / "finest_routes.json", finest_routes)
    _write_json(output / "stress_sweep.json", audit["stress_sweep"])
    _write_json(output / "load_imbalance_sweep.json", audit["load_imbalance_sweep"])

    compact = deepcopy(audit)
    compact["route_network"].pop("meshes", None)
    compact["stress_sweep"].pop("rows", None)
    compact["load_imbalance_sweep"].pop("rows", None)
    model_path = Path(model.__file__).resolve()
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
            "stage_09a_scenario": {"path": str(scenario.stage09a_scenario_path), "sha256": sha256(scenario.stage09a_scenario_path)},
            "stage_09a_model": {"path": str(scenario.stage09a_model_path), "sha256": sha256(scenario.stage09a_model_path)},
            "stage_09a_checkpoint": {
                "path": str(scenario.stage09a_checkpoint_path), "sha256": sha256(scenario.stage09a_checkpoint_path),
                "integrity_sha256": scenario.stage09a_checkpoint["integrity_sha256"],
            },
            "stage_09b0_scenario": {"path": str(scenario.stage09b0_scenario_path), "sha256": sha256(scenario.stage09b0_scenario_path)},
            "stage_09b0_model": {"path": str(scenario.stage09b0_model_path), "sha256": sha256(scenario.stage09b0_model_path)},
            "stage_09b0_checkpoint": {
                "path": str(scenario.stage09b0_checkpoint_path), "sha256": sha256(scenario.stage09b0_checkpoint_path),
                "integrity_sha256": scenario.stage09b0_checkpoint["integrity_sha256"],
            },
        },
        "solver": {
            "body_motion_duration_s": 0.0,
            "frame_equilibrium": "all active-set combinations; minimum branch strain energy under exact 6D wrench closure and nonnegative tensions",
            "route_contact": "surface-projected piecewise route with equal-tension turning reactions and force/moment ledgers",
            "friction": "capstan stick-capacity audit using explicit effective wrap angles",
            "mesh_counts": list(scenario.mesh_counts),
        },
        "audit": compact,
        "acceptance": acceptance,
        "checkpoint_written": checkpoint is not None,
        "checkpoint_path": str(checkpoint_path) if checkpoint is not None else None,
        "not_modeled": list(scenario.not_modeled),
    }
    _write_json(output / "summary.json", summary)
    visual = {
        "status": "PASS" if all(acceptance.values()) else "FAIL",
        "simulation_only": True,
        "geometry": audit["geometry"],
        "cables": audit["frame_equilibrium"]["cables"],
        "branches": audit["frame_equilibrium"]["branches"],
        "routes": finest_routes,
        "friction": audit["friction"],
        "stress_sweep": audit["stress_sweep"],
        "load_imbalance_sweep": audit["load_imbalance_sweep"],
        "acceptance": acceptance,
        "upstream_motion_revalidation_required": True,
    }
    _write_json(output / "visualization_data.json", visual)
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
