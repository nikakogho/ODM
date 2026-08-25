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

from odm_sim import stage10b_guides_terminations_capstan_storage as model  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clean(value: Any) -> Any:
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: clean(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(item) for item in value]
    return value


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(clean(value), indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_report(path: Path, summary: dict[str, Any]) -> None:
    a, checks = summary["audit"], summary["acceptance"]
    cap = a["capstan"]
    storage = a["storage"]
    term = a["termination"]
    slack = a["slack_pickup"]
    moving = a["supported_moving_reintegration"]
    lines = [
        "# Stage 10B guide, termination, capstan and storage report", "",
        f"- Development acceptance: **{'PASS' if all(checks.values()) else 'FAIL'} ({sum(checks.values())}/{len(checks)})**",
        "- Hardware prediction, support release or human-use conclusion: **NO**", "",
        "## Selected reduced topology", "",
        "The high-side line runs through guarded guides and a constant-radius loaded traction capstan. Only the 40 N tail reaches the separate level-wound storage spool; storage-layer radius is never used as loaded drive radius.", "",
        "## Capstan and guides", "",
        f"- Nominal 804.5 N capstan margin: `{cap['nominal']['traction_margin']:.3f}x`; development 2422.81 N margin `{cap['development']['traction_margin']:.3f}x`.",
        f"- Loaded output torque at nominal: `{cap['nominal']['capstan_load_torque_n_m']:.3f} N m`; torque-power residual `{cap['nominal']['power_identity_residual_w']:.3e} W`.",
        "- The declared low-friction case fails the development-load stick inequality and is not silently accepted.",
        f"- 45 degree nominal guide load: `{a['guide']['resultant_load_n']:.2f} N`; support-reaction residual `{a['guide']['force_residual_n']:.3e} N`.", "",
        "## Termination", "",
        f"- Cable-only / termination / series stiffness: `{term['cable_stiffness_n_per_m']:.0f}` / `{term['termination_stiffness_n_per_m']:.0f}` / `{term['effective_series_stiffness_n_per_m']:.0f} N/m`.",
        f"- At 804.5 N, cable extension is `{1000.0 * term['cable_extension_m']:.3f} mm`, termination extension `{1000.0 * term['termination_extension_m']:.3f} mm`.", "",
        "## Distributed versus reduced dynamics", "",
        f"- Maximum finest-mesh dynamic-stiffness error through 25 Hz: `{a['dynamic_impedance']['maximum_finest_discrete_vs_continuum_relative_error']:.3e}`.",
        f"- Reduced versus continuum error at 10 Hz: `{a['dynamic_impedance']['ten_hz_reduced_vs_continuum_relative_error']:.3e}`.",
        f"- Slack pickup: raw detailed peak `{slack['maximum_high_fidelity_tension_n']:.1f} N`, final detailed mean `{slack['high_fidelity_final_mean_tension_n']:.2f} N`, reduced final `{slack['reduced_final_tension_n']:.2f} N`.",
        f"- Slack-pickup work/energy/dissipation relative residual: `{slack['energy_relative_residual']:.3e}`.", "",
        "## Helical low-tension storage", "",
        f"- Detailed capacity: `{storage['helical']['capacity_m']:.3f} m`; reduced capacity difference `{100.0 * storage['capacity_relative_error']:.4f}%`.",
        f"- 25 m active radius: `{1000.0 * storage['helical']['active_radius_m']:.1f} mm`; fleet angle `{storage['fleet_angle_deg']:.3f} deg`.",
        f"- Eight-metre launch payout energy-ledger residual: `{storage['payout_energy']['energy_residual_j']:.3e} J`.", "",
        "## Supported moving comparison", "",
        f"- Achieved rise `{moving['achieved_rise_m']:.4f} m`; peak tension/current `{moving['maximum_tension_n']:.1f} N / {moving['maximum_phase_current_a']:.2f} A`.",
        f"- Relative to Stage 9B-3: tension `{100.0 * moving['peak_tension_change_fraction']:+.3f}%`, current `{100.0 * moving['peak_current_change_fraction']:+.3f}%`.",
        "- Wall support remains, ground remains absent and terminal spring brakes apply.",
        "- This comparison uses the validated low-frequency series-compliance reduction. Full distributed cable nodes are not inserted into the inherited 26-state body integrator.", "",
        "## Acceptance checks", "",
        *[f"- [{'x' if value else ' '}] `{name}`" for name, value in checks.items()], "",
        "## Remaining boundary", "",
        *[f"- {item}" for item in summary["not_modeled"]], "",
        "## Decision", "",
        "Passing Stage 10B closes Stage 10's equation and reduced-model development gate. Exact friction, termination and winding data remain required before hardware prediction; continuous launch-to-capture-to-retrieval integration remains Stage 12A work.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_guided_capstan_storage_reintegration")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "stage_10b_guides_terminations_capstan_storage.json")
    args = parser.parse_args()
    scenario = model.load_scenario(args.scenario)
    audit, acceptance = model.analyze(scenario)
    checkpoint = model.seal_checkpoint(scenario, audit, acceptance)
    output = SIMULATION_ROOT / "results" / "stage_10b" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    checkpoint_path = output / "stage_10b_checkpoint.json"
    if checkpoint is None:
        checkpoint_path.unlink(missing_ok=True)
    else:
        write_json(checkpoint_path, checkpoint)
    compact = model.compact_audit(audit)
    model_path = Path(model.__file__).resolve()
    summary = {
        "scenario_id": scenario.raw["scenario_id"], "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(), "python": platform.python_version(),
        "hardware_predictive": False, "motion_authorized": False,
        "support_release_authorized": False,
        "scenario_path": str(scenario.source_path), "scenario_sha256": sha256(scenario.source_path),
        "model_path": str(model_path), "model_sha256": sha256(model_path),
        "dependencies": {
            "stage10a_checkpoint": {"path": str(scenario.stage10a_checkpoint_path), "sha256": sha256(scenario.stage10a_checkpoint_path), "integrity_sha256": scenario.stage10a_checkpoint["integrity_sha256"]},
            "stage09b3_checkpoint": {"path": str(scenario.stage09b3_checkpoint_path), "sha256": sha256(scenario.stage09b3_checkpoint_path), "integrity_sha256": scenario.stage09b3_checkpoint["integrity_sha256"]},
        },
        "sources": deepcopy(scenario.raw["sources"]),
        "audit": compact, "acceptance": acceptance,
        "checkpoint_written": checkpoint is not None,
        "checkpoint_path": str(checkpoint_path) if checkpoint is not None else None,
        "not_modeled": list(scenario.not_modeled),
    }
    write_json(output / "summary.json", summary)
    write_json(output / "dynamic_impedance_campaign.json", audit["dynamic_impedance"])
    write_json(output / "slack_pickup_time_history.json", audit["slack_pickup"]["samples"])
    write_json(output / "supported_motion_time_history.json", audit["supported_moving_reintegration"]["samples"])
    write_json(output / "supported_motion_events.json", audit["supported_moving_reintegration"]["events"])
    write_json(output / "sensitivity_campaign.json", audit["sensitivity_cases"])
    write_json(output / "visualization_data.json", {
        "status": "PASS" if all(acceptance.values()) else "FAIL",
        "capstan": audit["capstan"], "guide": audit["guide"], "termination": audit["termination"],
        "storage": audit["storage"], "dynamic_impedance": audit["dynamic_impedance"],
        "slack_pickup": audit["slack_pickup"]["samples"],
        "supported_motion": audit["supported_moving_reintegration"]["samples"][::5],
        "acceptance": acceptance,
    })
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
