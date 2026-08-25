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

from odm_sim import stage09b2_static_yoke_hardware_3d as model  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _percent(value: float) -> str:
    return f"{100.0 * value:.1f}%"


def write_report(path: Path, summary: dict[str, Any]) -> None:
    a, acceptance = summary["audit"], summary["acceptance"]
    load = a["load_campaign"]
    manufacture = a["manufacturing_campaign"]
    clearance = a["clearance_campaign"]
    mass = a["mass"]
    assembly = a["assembly"]
    nominal = a["nominal"]
    worst = load["worst_case"]
    lines = [
        "# Stage 9B-2 static yoke hardware report",
        "",
        f"- Development acceptance: **{'PASS' if all(acceptance.values()) else 'FAIL'} ({sum(acceptance.values())}/{len(acceptance)})**",
        "- Candidate: **two welded 25x25x2 mm S355J2H side frames + removable front/rear crossbars**",
        "- Body/runtime advance: **NO**",
        "- Hardware predictive: **NO**",
        "- Motion, support release, build or human-use authorization: **NO**",
        "",
        "Stage 9B-2 asks whether one explicit, editable hardware layout survives a transparent linear-static development screen and can be assembled in principle. It does not establish a certified structure, a selected harness/termination, or dynamic safety.",
        "",
        "## Physical candidate",
        "",
        "- Two welded square-tube side frames carry the cable and four webbing eyes on each side.",
        "- Front and rear square-tube crossbars are removable. Each end uses a 66x66x6 mm flange with four M8 property-class 8.8 bolts on a 39x39 mm pattern.",
        "- Each cable eye uses a double-shear 6 mm plate clevis and a smooth 12 mm shoulder pin.",
        "- Each 45 mm webbing loop passes around a removable smooth 20 mm crossbar between two 6 mm lugs.",
        f"- Modeled tube length: `{mass['tube_length_m']:.3f} m`; estimated modeled yoke hardware mass: `{mass['estimated_modeled_hardware_mass_kg']:.2f} kg`.",
        "",
        "The mass is a real design warning: the candidate is cheap and conventional to fabricate, but it is not yet weight-optimized. It is a structural baseline, not a final wearable form.",
        "",
        "## What the structural model does",
        "",
        "The solver is a welded-joint 3D Euler-Bernoulli beam model with six degrees of freedom per node: axial extension, bending about two axes and torsion. A 3-2-1 constraint removes only the six rigid-body modes. The applied cable and webbing loads are self-equilibrated, so those artificial constraints must carry approximately zero reaction; that is separately gated.",
        "",
        "Member stress combines axial + bending normal stress and shear + torsional shear into a nominal von Mises value. Euler buckling uses a conservative pinned effective length. Welds, bolted flanges, lug bearing/net-section/shear-out and pin double shear/bending are screened separately.",
        "",
        "## Nominal 160 kg inherited static case",
        "",
        f"- Cable load: `{nominal['maximum_cable_load_n']:.1f} N` per most-loaded side.",
        f"- Webbing branch load: `{nominal['maximum_webbing_load_n']:.1f} N` maximum.",
        f"- Maximum member yield utilization: `{_percent(nominal['member_screen']['maximum_yield_utilization'])}` using the editable 2.0 development factor.",
        f"- Maximum member buckling utilization: `{_percent(nominal['member_screen']['maximum_buckling_utilization'])}`.",
        f"- Maximum elastic displacement: `{1000.0 * nominal['maximum_displacement_m']:.3f} mm`.",
        f"- Maximum nominal weld-group utilization: `{_percent(nominal['weld_screen']['maximum_utilization'])}`.",
        f"- Maximum removable-flange utilization: `{_percent(nominal['flange_screen']['maximum_utilization'])}`.",
        "",
        "## 27-case static load campaign",
        "",
        "The campaign crosses independent left/right cable multipliers `0.8/1.0/1.2` with overall static development multipliers `1.0/2.0/2.5`. The overall multiplier is a deliberate stress envelope, not a standard-defined safety factor or a dynamic shock model.",
        "",
        f"- Worst case: left `{worst['left_cable_multiplier']:.1f}x`, right `{worst['right_cable_multiplier']:.1f}x`, development `{worst['static_development_multiplier']:.1f}x`.",
        f"- Maximum cable/webbing load: `{load['maximum_cable_load_n']:.1f} / {load['maximum_webbing_load_n']:.1f} N`.",
        f"- Member yield/buckling utilization: `{_percent(load['maximum_member_yield_utilization'])}` / `{_percent(load['maximum_member_buckling_utilization'])}`.",
        f"- Weld/flange utilization: `{_percent(load['maximum_weld_utilization'])}` / `{_percent(load['maximum_flange_utilization'])}`.",
        f"- Maximum elastic displacement: `{1000.0 * load['maximum_displacement_m']:.3f} mm`.",
        f"- Operational nominal member/weld fatigue-reference utilization: `{_percent(load['nominal_member_fatigue_utilization'])}` / `{_percent(load['nominal_weld_group_fatigue_utilization'])}`.",
        "",
        "The fatigue comparison is only a zero-to-maximum nominal stress-range screen against an editable 80 MPa reference. It does not model weld-toe hot spots, a qualified detail category, crack growth or real cycles.",
        "",
        "## 27-case manufacturing campaign",
        "",
        "The worst load pattern is rerun across 24.5/25.0/25.5 mm tube width, 1.8/2.0/2.2 mm wall, and 5.7/6.0/6.3 mm plate thickness.",
        "",
        f"- Worst member yield/buckling utilization: `{_percent(manufacture['maximum_member_yield_utilization'])}` / `{_percent(manufacture['maximum_member_buckling_utilization'])}`.",
        f"- Worst weld/flange utilization: `{_percent(manufacture['maximum_weld_utilization'])}` / `{_percent(manufacture['maximum_flange_utilization'])}`.",
        f"- Worst cable/webbing pin-lug utilization: `{_percent(manufacture['maximum_cable_interface_utilization'])}` / `{_percent(manufacture['maximum_webbing_interface_utilization'])}`.",
        f"- Minimum provisional cable/webbing termination capacity margin: `{manufacture['minimum_cable_termination_capacity_margin']:.2f}x / {manufacture['minimum_webbing_termination_capacity_margin']:.2f}x`.",
        "",
        "Those two termination capacities are required input ratings, not measured properties of selected parts. Procurement must replace them with traceable product and termination test data.",
        "",
        "## 27-case geometry and assembly campaign",
        "",
        "The clearance campaign crosses body/harness fit scale `0.90/1.00/1.10`, cable-eye halfspan `350/355/360 mm`, and a conservative `0/1/2 mm` fabrication-position deduction. Tube width is fixed to the maximum tolerance size.",
        "",
        f"- Minimum member surface clearance: `{1000.0 * clearance['minimum_member_body_clearance_m']:.1f} mm`.",
        f"- Minimum hardware-interface envelope clearance: `{1000.0 * clearance['minimum_interface_body_clearance_m']:.1f} mm`.",
        f"- Cable/webbing pin-hole diametral clearance ranges: `{1000.0 * assembly['cable_pin_hole_clearance_range_m'][0]:.1f}-{1000.0 * assembly['cable_pin_hole_clearance_range_m'][1]:.1f} mm` / `{1000.0 * assembly['webbing_bar_hole_clearance_range_m'][0]:.1f}-{1000.0 * assembly['webbing_bar_hole_clearance_range_m'][1]:.1f} mm`.",
        f"- Cable/webbing side assembly clearance: `{1000.0 * assembly['cable_each_side_assembly_clearance_m']:.1f} / {1000.0 * assembly['webbing_each_side_assembly_clearance_m']:.1f} mm` per side.",
        f"- Minimum flange tool radial clearance: `{1000.0 * assembly['flange_tool_radial_clearance_m']:.1f} mm`.",
        "",
        "## Acceptance checks",
        "",
        *[f"- [{'x' if value else ' '}] `{name}`" for name, value in acceptance.items()],
        "",
        "## What is still absent",
        "",
        *[f"- {item}" for item in summary["not_modeled"]],
        "",
        "## Decision boundary",
        "",
        "The candidate passes this development screen, but the result is intentionally conditional. Exact rolled-section properties, joint geometry, a qualified weld procedure and fatigue detail, selected cable/webbing terminations and real proof/cycle tests are still required. Stage 9B-3 may begin only after approval and must rerun the coupled motion with the final 355 mm nominal cable-eye halfspan; the old motion checkpoint remains stale.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_demountable_s355_yoke_static_hardware_3d")
    parser.add_argument(
        "--scenario", type=Path,
        default=SIMULATION_ROOT / "scenarios" / "stage_09b2_static_yoke_hardware_3d.json",
    )
    args = parser.parse_args()
    scenario = model.load_scenario(args.scenario)
    audit, acceptance = model.analyze(scenario)
    checkpoint = model.seal_checkpoint(scenario, audit, acceptance)
    output = SIMULATION_ROOT / "results" / "stage_09b2" / args.run_id
    output.mkdir(parents=True, exist_ok=True)

    checkpoint_path = output / "stage_09b2_checkpoint.json"
    if checkpoint is None:
        checkpoint_path.unlink(missing_ok=True)
    else:
        _write_json(checkpoint_path, checkpoint)

    load = audit["load_campaign"]
    manufacturing = audit["manufacturing_campaign"]
    clearance = audit["clearance_campaign"]
    _write_json(output / "load_campaign.json", {"case_count": load["case_count"], "rows": load["rows"]})
    _write_json(output / "manufacturing_campaign.json", manufacturing)
    _write_json(output / "clearance_campaign.json", clearance)
    _write_json(output / "structural_detail.json", {
        "nominal": audit["nominal"],
        "worst_load": {
            "case": load["worst_case"],
            "member_screen": load["worst_result"]["member_screen"],
            "weld_screen": load["worst_result"]["weld_screen"],
            "flange_screen": load["worst_result"]["flange_screen"],
            "maximum_displacement_m": load["worst_result"]["beam"]["maximum_displacement_m"],
        },
    })

    compact = deepcopy(audit)
    compact["load_campaign"].pop("rows", None)
    compact["load_campaign"].pop("nominal_result", None)
    compact["load_campaign"].pop("worst_result", None)
    compact["manufacturing_campaign"].pop("rows", None)
    compact["manufacturing_campaign"].pop("cable_interface_cases", None)
    compact["manufacturing_campaign"].pop("webbing_interface_cases", None)
    compact["clearance_campaign"].pop("rows", None)
    compact["nominal"]["member_screen"].pop("members", None)
    compact["nominal"]["weld_screen"].pop("rows", None)
    compact["nominal"]["flange_screen"].pop("rows", None)
    model_path = Path(model.__file__).resolve()
    summary = {
        "scenario_id": scenario.scenario_id, "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(), "python": platform.python_version(),
        "hardware_predictive": False, "motion_authorized": False, "support_release_authorized": False,
        "scenario_path": str(scenario.source_path), "scenario_sha256": sha256(scenario.source_path),
        "model_path": str(model_path), "model_sha256": sha256(model_path),
        "dependencies": {
            "stage_09b1_scenario": {"path": str(scenario.parent_scenario_path), "sha256": sha256(scenario.parent_scenario_path)},
            "stage_09b1_model": {"path": str(scenario.parent_model_path), "sha256": sha256(scenario.parent_model_path)},
            "stage_09b1_checkpoint": {
                "path": str(scenario.parent_checkpoint_path), "sha256": sha256(scenario.parent_checkpoint_path),
                "integrity_sha256": scenario.parent_checkpoint["integrity_sha256"],
            },
        },
        "solver": {
            "body_motion_duration_s": 0.0,
            "frame": "linear 3D Euler-Bernoulli beam, 6 DOF/node, rigid welded nodes, four-bolt crossbar flanges screened separately",
            "rigid_modes": "3-2-1 translation constraints with zero-reaction gate on self-equilibrated loads",
            "member": "nominal axial+bending+shear+torsion von Mises and conservative pinned Euler buckling screen",
            "joints": "perimeter weld group, four-bolt flange, double-shear pin, lug bearing/net/shear-out screens",
        },
        "audit": compact, "acceptance": acceptance,
        "checkpoint_written": checkpoint is not None,
        "checkpoint_path": str(checkpoint_path) if checkpoint is not None else None,
        "not_modeled": list(scenario.not_modeled),
    }
    _write_json(output / "summary.json", summary)

    nominal_members = audit["load_campaign"]["nominal_result"]["member_screen"]["members"]
    visual = {
        "status": "PASS" if all(acceptance.values()) else "FAIL",
        "simulation_only": True, "geometry": audit["geometry"],
        "section": audit["section"], "mass": audit["mass"],
        "nominal_member_results": {
            name: {
                "yield_utilization": row["yield_utilization"],
                "buckling_utilization": row["buckling_utilization"],
                "maximum_von_mises_pa": row["maximum_von_mises_pa"],
            }
            for name, row in nominal_members.items()
        },
        "load_campaign": {
            "case_count": load["case_count"], "worst_case": load["worst_case"],
            "maximum_member_yield_utilization": load["maximum_member_yield_utilization"],
            "maximum_member_buckling_utilization": load["maximum_member_buckling_utilization"],
            "maximum_weld_utilization": load["maximum_weld_utilization"],
            "maximum_flange_utilization": load["maximum_flange_utilization"],
            "maximum_displacement_m": load["maximum_displacement_m"],
            "maximum_cable_load_n": load["maximum_cable_load_n"],
            "maximum_webbing_load_n": load["maximum_webbing_load_n"],
            "nominal_fatigue_utilization": load["nominal_fatigue_utilization"],
        },
        "manufacturing_campaign": {
            key: value for key, value in manufacturing.items()
            if key not in {"rows", "cable_interface_cases", "webbing_interface_cases"}
        },
        "clearance_campaign": {
            key: value for key, value in clearance.items() if key != "rows"
        },
        "assembly": audit["assembly"], "acceptance": acceptance,
        "upstream_motion_revalidation_required": True,
    }
    _write_json(output / "visualization_data.json", visual)
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
