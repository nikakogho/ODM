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

from odm_sim import stage10a_flexible_cable_benchmarks as model  # noqa: E402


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
    audit = summary["audit"]
    acceptance = summary["acceptance"]
    axial = audit["axial_wave"]
    cat = audit["catenary"]
    pend = audit["pendulum"]
    bend = audit["bending"]
    lines = [
        "# Stage 10A distributed flexible-cable benchmark report", "",
        f"- Development acceptance: **{'PASS' if all(acceptance.values()) else 'FAIL'} ({sum(acceptance.values())}/{len(acceptance)})**",
        "- Integrated with moving Stage 9B-3 runtime: **NO**",
        "- Hardware prediction or human-use conclusion: **NO**", "",
        "Stage 10A validates the numerical cable kernel in isolation. The candidate rope properties are editable provisional inputs and are not treated as measurements.", "",
        "## Axial wave", "",
        f"- Provisional wave speed: `{axial['mesh_refinement'][-1]['wave_speed_m_per_s']:.2f} m/s`; 25 m one-way travel time `{1000.0 * axial['mesh_refinement'][-1]['wave_travel_time_s']:.4f} ms`.",
        f"- Finest fixed-end frequency error: `{100.0 * axial['mesh_refinement'][-1]['relative_error']:.6f}%`.",
        f"- Measured-versus-discrete period error: `{100.0 * axial['time_integration']['measured_period_relative_error']:.6f}%`.",
        f"- Maximum energy drift: `{axial['time_integration']['maximum_energy_relative_drift']:.3e}`; half-timestep period change `{axial['timestep_period_difference_s']:.3e} s`.", "",
        "## Static sag", "",
        f"- 10.0 m span / 10.05 m rest length analytic sag: `{cat['analytic']['sag_m']:.6f} m`.",
        f"- 128-segment extensible sag: `{cat['mesh_refinement'][-1]['sag_m']:.6f} m`; relative difference `{100.0 * cat['mesh_refinement'][-1]['sag_relative_error']:.5f}%`.",
        f"- Maximum node force residual: `{max(row['maximum_node_force_residual_n'] for row in cat['mesh_refinement']):.3e} N`.", "",
        "## Elastic pendulum", "",
        f"- Small-angle reference period: `{pend['small_angle_period_s']:.6f} s`; measured `{pend['measured_period_s']:.6f} s`.",
        f"- Period error: `{100.0 * pend['period_relative_error']:.5f}%`; energy drift `{pend['maximum_energy_relative_drift']:.3e}`.",
        f"- Maximum elastic extension: `{1000.0 * pend['maximum_extension_m']:.4f} mm`.", "",
        "## Tension and bending operator", "",
        f"- 800 N taut-cable fundamental: `{bend['mesh_refinement'][-1]['discrete_frequency_hz']:.6f} Hz`; finest relative error `{100.0 * bend['mesh_refinement'][-1]['relative_error']:.6f}%`.",
        f"- Pure-bending reduction: `{bend['pure_bending_mesh_refinement'][-1]['discrete_frequency_hz']:.6f} Hz`; finest relative error `{100.0 * bend['pure_bending_mesh_refinement'][-1]['relative_error']:.6f}%`.",
        "- The provisional bending term contributes negligibly at the present 800 N operating-tension benchmark; this is reported, not hidden.", "",
        "## 3D kernel invariants", "",
        f"- Internal force residual: `{audit['kernel_3d']['internal_force_residual_n']:.3e} N`.",
        f"- Internal moment residual: `{audit['kernel_3d']['internal_moment_residual_n_m']:.3e} N m`.",
        f"- Rotation / translation errors: `{audit['kernel_3d']['rotation_covariance_error_n']:.3e}` / `{audit['kernel_3d']['translation_invariance_error_n']:.3e} N`.",
        "- Slack segments carry exactly zero compression; a one-segment taut cable reduces to the existing EA/L law.", "",
        "## Acceptance checks", "",
        *[f"- [{'x' if value else ' '}] `{name}`" for name, value in acceptance.items()], "",
        "## Remaining boundary", "",
        *[f"- {item}" for item in summary["not_modeled"]], "",
        "## Decision", "",
        "Passing Stage 10A allows Stage 10B guide/termination/capstan development. It does not yet place the distributed cable into the moving body model and does not validate the provisional rope properties.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_distributed_flexible_cable_benchmarks")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "stage_10a_flexible_cable_benchmarks.json")
    args = parser.parse_args()
    scenario = model.load_scenario(args.scenario)
    audit, acceptance = model.analyze(scenario)
    checkpoint = model.seal_checkpoint(scenario, audit, acceptance)
    output = SIMULATION_ROOT / "results" / "stage_10a" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    checkpoint_path = output / "stage_10a_checkpoint.json"
    if checkpoint is None:
        checkpoint_path.unlink(missing_ok=True)
    else:
        write_json(checkpoint_path, checkpoint)

    compact = model._compact_audit(audit)
    model_path = Path(model.__file__).resolve()
    summary = {
        "scenario_id": scenario.raw["scenario_id"], "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(), "python": platform.python_version(),
        "hardware_predictive": False, "motion_authorized": False,
        "support_release_authorized": False, "integrated_with_stage09b3": False,
        "scenario_path": str(scenario.source_path), "scenario_sha256": sha256(scenario.source_path),
        "model_path": str(model_path), "model_sha256": sha256(model_path),
        "dependencies": {
            "stage09b3_checkpoint": {"path": str(scenario.stage09b3_checkpoint_path), "sha256": sha256(scenario.stage09b3_checkpoint_path), "integrity_sha256": scenario.stage09b3_checkpoint["integrity_sha256"]},
            "cable_component": {"path": str(scenario.cable_component_path), "sha256": sha256(scenario.cable_component_path)},
        },
        "sources": deepcopy(scenario.raw["sources"]),
        "solver": {
            "axial": "uniform lumped masses and linear springs; velocity Verlet",
            "catenary": "discrete force equilibrium with extensible segment lengths; bisection in horizontal tension",
            "pendulum": "elastic polar equations; fourth-order Runge-Kutta",
            "bending": "centered second/fourth-difference modal eigenvalue",
        },
        "audit": compact, "acceptance": acceptance,
        "checkpoint_written": checkpoint is not None,
        "checkpoint_path": str(checkpoint_path) if checkpoint is not None else None,
        "not_modeled": list(scenario.not_modeled),
    }
    write_json(output / "summary.json", summary)
    write_json(output / "axial_mode_time_history.json", audit["axial_wave"]["time_integration"]["samples"])
    write_json(output / "axial_mode_half_timestep_history.json", audit["axial_wave"]["half_timestep_integration"]["samples"])
    write_json(output / "pendulum_time_history.json", audit["pendulum"]["samples"])
    write_json(output / "pendulum_half_timestep_history.json", audit["pendulum"]["half_timestep"]["samples"])
    write_json(output / "catenary_mesh_refinement.json", audit["catenary"])
    visual = {
        "status": "PASS" if all(acceptance.values()) else "FAIL",
        "simulation_only": True,
        "axial_mesh": audit["axial_wave"]["mesh_refinement"],
        "axial_history": audit["axial_wave"]["time_integration"]["samples"],
        "catenary_mesh": audit["catenary"]["mesh_refinement"],
        "pendulum_history": audit["pendulum"]["samples"],
        "bending_mesh": audit["bending"]["mesh_refinement"],
        "pure_bending_mesh": audit["bending"]["pure_bending_mesh_refinement"],
        "sensitivity": audit["sensitivity_cases"],
        "acceptance": acceptance,
    }
    write_json(output / "visualization_data.json", visual)
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
