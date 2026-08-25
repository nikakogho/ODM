from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import platform
from pathlib import Path
import sys
from typing import Any


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim import stage09a_harness_geometry_3d as model  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_report(path: Path, summary: dict[str, Any]) -> None:
    audit, acceptance = summary["audit"], summary["acceptance"]
    load = audit["load_mapping"]
    mass = audit["mass"]
    lines = [
        "# Stage 9A parameterized 3D human/harness geometry report",
        "",
        f"- Development acceptance: **{'PASS' if all(acceptance.values()) else 'FAIL'} ({sum(acceptance.values())}/{len(acceptance)})**",
        "- State advance: **NO**",
        "- Hardware predictive: **NO**",
        "- Motion or support release authorized: **NO**",
        "",
        "Stage 9A replaces the four unexplained pickup dots with a person-shaped proxy, two editable harness fit frames, 24 explicit harness landmarks, two derived cable connectors and nine visible routes. It imports the sealed I2-2C pose and loads without advancing its clock.",
        "",
        "## What is represented",
        "",
        "The torso, head, arms, pelvis and legs are visible geometry proxies. They are not yet independent anatomical bodies: they remain attached to the existing upper/lower rigid-body dynamics. The harness paths are geometric centerlines, not simulated webbing.",
        "",
        f"- Planned load case: `{mass['person_mass_kg']:.1f} kg` person + `{mass['carried_system_mass_kg']:.1f} kg` carried system = `{mass['declared_total_kg']:.1f} kg`.",
        f"- Input/provenance records parsed: `{audit['measurement_count']}`.",
        f"- Visible routes: `{audit['routes']['count']}`; shortest segment `{audit['routes']['minimum_segment_length_m']:.4f} m`.",
        f"- Static sealed line tensions: left `{load['sides']['left']['tension_n']:.2f} N`, right `{load['sides']['right']['tension_n']:.2f} N`.",
        "",
        "## Exact inherited-boundary checks",
        "",
        f"- Checkpoint import error: `{audit['checkpoint_import_max_abs_error']:.3e}`.",
        f"- Local/world/local transform error: `{audit['transform_roundtrip_error_m']:.3e} m`.",
        f"- Declared mirror error: `{audit['mirror_error_m']:.3e} m`.",
        f"- Detailed connector to inherited fairlead error: `{load['maximum_connector_error_m']:.3e} m`.",
        f"- Distributed force closure: `{load['maximum_force_closure_n']:.3e} N`.",
        f"- Distributed moment closure: `{load['maximum_moment_closure_n_m']:.3e} N m`.",
        "",
        "Each cable force is split 55% to the upper load node and 45% to the lower load node. The connector is the same weighted centroid. That construction preserves both the net force and the moment of the sealed reduced model exactly to floating-point tolerance.",
        "",
        "## Editable-input response checks",
        "",
        "| Case | Total drawn route (m) | Smallest connector change (m) |",
        "|---|---:|---:|",
    ]
    for name, row in audit["sensitivity"].items():
        lines.append(f"| `{name}` | {row['total_route_length_m']:.4f} | {min(row['connector_changes_m'].values()):.4f} |")
    lines.extend([
        "",
        "Every edited case preserves its own distributed force/moment closure but no longer matches the sealed nominal fairlead. Each is therefore explicitly marked as requiring a dynamics rerun; the saved I2-2C trajectory is not reused as its result.",
        "",
        f"A separate `{audit['stress_sweep']['case_count']}`-case numerical sweep covers 75–125% independent torso/pelvis scale and ±100 mm common x/z shifts. All coordinates remain finite; worst transform error is `{audit['stress_sweep']['maximum_transform_roundtrip_error_m']:.3e} m`, worst moment closure is `{audit['stress_sweep']['maximum_moment_closure_n_m']:.3e} N m`, and the shortest route segment is `{audit['stress_sweep']['minimum_route_segment_length_m']:.4f} m`.",
        "",
        "## Acceptance checks",
        "",
        *[f"- [{'x' if value else ' '}] `{name}`" for name, value in acceptance.items()],
        "",
        "## What is still absent",
        "",
        *[f"- {item}" for item in summary["not_modeled"]],
        "",
        "This is a passed software geometry gate, not evidence that a harness fits, is comfortable, is injury-safe, or is suitable for lifting a person. Stage 9B must add strap mechanics and body/contact representation before any such load distribution can be assessed.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_parameterized_harness_3d")
    parser.add_argument(
        "--scenario", type=Path,
        default=SIMULATION_ROOT / "scenarios" / "stage_09a_harness_geometry_3d.json",
    )
    args = parser.parse_args()
    scenario = model.load_scenario(args.scenario)
    audit, scene, acceptance = model.analyze(scenario)
    checkpoint = model.seal_checkpoint(scenario, audit, acceptance)

    output = SIMULATION_ROOT / "results" / "stage_09a" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    checkpoint_path = output / "stage_09a_checkpoint.json"
    if checkpoint is None:
        checkpoint_path.unlink(missing_ok=True)
    else:
        checkpoint_path.write_text(json.dumps(checkpoint, indent=2, allow_nan=False) + "\n", encoding="utf-8")

    model_path = Path(model.__file__).resolve()
    summary = {
        "scenario_id": scenario.scenario_id, "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(), "platform": platform.platform(),
        "python": platform.python_version(), "hardware_predictive": False,
        "motion_authorized": False, "support_release_authorized": False,
        "scenario_path": str(scenario.source_path), "scenario_sha256": sha256(scenario.source_path),
        "model_path": str(model_path), "model_sha256": sha256(model_path),
        "dependencies": {
            "i2_2c_scenario": {"path": str(scenario.i22c_scenario_path), "sha256": sha256(scenario.i22c_scenario_path)},
            "i2_2c_model": {"path": str(scenario.i22c_model_path), "sha256": sha256(scenario.i22c_model_path)},
            "i2_2c_checkpoint": {
                "path": str(scenario.checkpoint_path), "sha256": sha256(scenario.checkpoint_path),
                "integrity_sha256": scenario.checkpoint["integrity_sha256"],
            },
        },
        "solver": {
            "duration_s": 0.0, "state_dimension": 26,
            "method": "static parent/body/frame transform graph with exact force and moment reduction",
        },
        "audit": audit, "acceptance": acceptance, "checkpoint_written": checkpoint is not None,
        "checkpoint_path": str(checkpoint_path) if checkpoint is not None else None,
        "not_modeled": list(scenario.not_modeled),
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (output / "scene.json").write_text(json.dumps(scene, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    visual = {
        "status": "PASS" if all(acceptance.values()) else "FAIL", "scene": scene,
        "sensitivity": {name: row["scene"] for name, row in audit["sensitivity"].items()},
        "load_mapping": audit["load_mapping"], "acceptance": acceptance,
        "explanation": {
            "solid": "parameterized geometry present in Stage 9A",
            "dashed": "mechanics/contact explicitly deferred to Stage 9B or later",
        },
    }
    (output / "visualization_data.json").write_text(json.dumps(visual, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
