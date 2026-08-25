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

from odm_sim import stage09b0_strap_contact_benchmarks as model  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_report(path: Path, summary: dict[str, Any]) -> None:
    audit, acceptance = summary["audit"], summary["acceptance"]
    dynamic, contact = audit["dynamic"], audit["contact"]
    lines = [
        "# Stage 9B-0 strap/contact component benchmark report",
        "",
        f"- Development acceptance: **{'PASS' if all(acceptance.values()) else 'FAIL'} ({sum(acceptance.values())}/{len(acceptance)})**",
        "- Body/runtime advance: **NO**",
        "- Hardware predictive: **NO**",
        "- Motion or support release authorized: **NO**",
        "",
        "This gate tests individual mathematical component laws before they are allowed into the routed 3D harness. It does not yet solve the Stage 9A harness network.",
        "",
        "## Inherited load and webbing benchmark",
        "",
        f"- Mean sealed Stage 9A line load: `{audit['target_load_n']:.3f} N`.",
        f"- Provisional axial stiffness: `{audit['static']['stiffness_n_per_m']:.1f} N/m`; analytic extension `{1000.0 * audit['static']['analytic_extension_m']:.3f} mm`.",
        f"- Dynamic final extension error/speed: `{dynamic['final_extension_error_m']:.3e} m`, `{dynamic['final_speed_m_per_s']:.3e} m/s`.",
        f"- Maximum dynamic energy residual: `{dynamic['maximum_energy_residual_j']:.3e} J`; half-step final difference `{audit['convergence']['final_extension_difference_m']:.3e} m`.",
        "",
        "## Parallel branch load sharing",
        "",
        "| Case | Left force (N) | Right force (N) | Active branches |",
        "|---|---:|---:|---|",
    ]
    for name, row in audit["parallel_load_sharing"].items():
        active = "/".join("yes" if value else "no" for value in row["active_branches"])
        lines.append(f"| `{name}` | {row['branch_forces_n'][0]:.2f} | {row['branch_forces_n'][1]:.2f} | {active} |")
    lines.extend([
        "",
        "A 2 mm adjustment offset changes an equal 50/50 split to approximately 75/25. At 10 mm the loose branch remains inactive, so the other branch carries the whole modeled load. This is a load-sharing result, not an acceptability conclusion.",
        "",
        "## Direct-bridle feasibility warning",
        "",
        f"- Best left/right direct two-branch equilibrium residual: `{audit['direct_two_branch_bridle_feasibility']['left']['relative_residual']:.1%}` / `{audit['direct_two_branch_bridle_feasibility']['right']['relative_residual']:.1%}` of cable force.",
        "- Therefore the Stage 9A virtual 55/45 split cannot be treated as a physical two-strap bridle. Stage 9B-1 needs explicit routed wraps/contact or a different connector topology.",
        "",
        "## Frictional wrap",
        "",
        f"- 500 N tail case: `{audit['friction_wrap']['stick_case']['state']}`; capacity `{audit['friction_wrap']['stick_case']['capacity_high_n']:.2f} N`.",
        f"- 250 N tail case: `{audit['friction_wrap']['slip_case']['state']}`; transferable `{audit['friction_wrap']['slip_case']['transferred_high_n']:.2f} N`; unsupported `{audit['friction_wrap']['slip_case']['unsupported_load_n']:.2f} N`.",
        "",
        "## Circular contact benchmark",
        "",
        f"- Descriptive uniform model pressure: `{contact['pressure_pa'] / 1000.0:.2f} kPa`; foundation penetration `{1000.0 * contact['penetration_m']:.2f} mm`; area `{contact['contact_area_m2']:.5f} m²`.",
        f"- Finest mesh relative resultant error: `{contact['finest_relative_error']:.3e}`; rotation covariance error `{contact['rotation_covariance_error_n']:.3e} N`.",
        "- The pressure number has no injury, comfort, fit, rating or pass/fail threshold.",
        "",
        "## Acceptance checks",
        "",
        *[f"- [{'x' if value else ' '}] `{name}`" for name, value in acceptance.items()],
        "",
        "## Still absent",
        "",
        *[f"- {item}" for item in summary["not_modeled"]],
        "",
        "The next gate is Stage 9B-1: assemble these tested laws on the Stage 9A routes, introduce explicit connector/body surfaces, solve static equilibrium, reject tunneling or compression, and refine strap/contact discretization before any body motion.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_component_benchmarks")
    parser.add_argument(
        "--scenario", type=Path,
        default=SIMULATION_ROOT / "scenarios" / "stage_09b0_strap_contact_benchmarks.json",
    )
    args = parser.parse_args()
    scenario = model.load_scenario(args.scenario)
    audit, acceptance = model.analyze(scenario)
    checkpoint = model.seal_checkpoint(scenario, audit, acceptance)
    output = SIMULATION_ROOT / "results" / "stage_09b0" / args.run_id
    output.mkdir(parents=True, exist_ok=True)

    checkpoint_path = output / "stage_09b0_checkpoint.json"
    if checkpoint is None:
        checkpoint_path.unlink(missing_ok=True)
    else:
        checkpoint_path.write_text(json.dumps(checkpoint, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (output / "dynamic_time_history.json").write_text(
        json.dumps(audit["dynamic"]["samples"], indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    finest = audit["contact"]["meshes"][str(scenario.mesh_counts[-1])]
    (output / "finest_contact_mesh.json").write_text(json.dumps(finest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    compact = deepcopy(audit)
    compact["dynamic"].pop("samples", None)
    for row in compact["contact"]["meshes"].values():
        row.pop("segment_rows", None)
    model_path = Path(model.__file__).resolve()
    summary = {
        "scenario_id": scenario.scenario_id, "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(), "platform": platform.platform(),
        "python": platform.python_version(), "hardware_predictive": False,
        "motion_authorized": False, "support_release_authorized": False,
        "scenario_path": str(scenario.source_path), "scenario_sha256": sha256(scenario.source_path),
        "model_path": str(model_path), "model_sha256": sha256(model_path),
        "dependencies": {
            "stage_09a_scenario": {"path": str(scenario.stage09a_scenario_path), "sha256": sha256(scenario.stage09a_scenario_path)},
            "stage_09a_model": {"path": str(scenario.stage09a_model_path), "sha256": sha256(scenario.stage09a_model_path)},
            "stage_09a_checkpoint": {
                "path": str(scenario.checkpoint_path), "sha256": sha256(scenario.checkpoint_path),
                "integrity_sha256": scenario.checkpoint["integrity_sha256"],
            },
        },
        "solver": {
            "body_motion_duration_s": 0.0, "strap_dynamic_time_step_s": scenario.dt_s,
            "fine_strap_dynamic_time_step_s": 0.5 * scenario.dt_s,
            "strap_integrator": "classical RK4 with work and dissipation states",
            "parallel_solver": "monotone bisection over unilateral branches",
            "contact_solver": "midpoint integration of a circular membrane-contact reference",
        },
        "audit": compact, "acceptance": acceptance, "checkpoint_written": checkpoint is not None,
        "checkpoint_path": str(checkpoint_path) if checkpoint is not None else None,
        "not_modeled": list(scenario.not_modeled),
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    visual = {
        "status": "PASS" if all(acceptance.values()) else "FAIL",
        "target_load_n": audit["target_load_n"], "dynamic_samples": audit["dynamic"]["samples"],
        "parallel_load_sharing": audit["parallel_load_sharing"],
        "friction_wrap": audit["friction_wrap"], "contact": compact["contact"],
        "acceptance": acceptance,
    }
    (output / "visualization_data.json").write_text(json.dumps(visual, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
