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

from odm_sim.anchor_a5b_continuous_capture_3d import (  # noqa: E402
    anchor_geometry_report,
    evaluate_acceptance,
    load_scenario,
    run_all_cases,
    simulate_case,
)
from odm_sim import cable_component as cable_model  # noqa: E402
from odm_sim import stage05_control as drive_model  # noqa: E402
from odm_sim import stage08a_multibody_3d as body_model  # noqa: E402
from odm_sim import stage08b_coupled_dual_winch_3d as drive_runtime_model  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_report(path: Path, summary: dict[str, Any]) -> None:
    acceptance = summary["acceptance"]
    passed = sum(bool(value) for value in acceptance.values())
    lines = [
        "# Anchor Track A5B run report", "",
        f"- Development acceptance: **{'PASS' if passed == len(acceptance) else 'FAIL'} ({passed}/{len(acceptance)})**",
        "- Hardware predictive: **NO**", "- Human-use validation: **NO**", "",
        "| Case | Terminal | Fault | I2 snapshot | End time (s) |",
        "|---|---|---|---:|---:|",
    ]
    for name, row in summary["cases"].items():
        lines.append(f"| {name} | {row['terminal_state']} | {row['fault_code']} | {'yes' if row['ready_for_i2_snapshot'] else 'no'} | {row['terminal_time_s']:.4f} |")
    geometry = summary["anchor_geometry"]
    lines.extend([
        "", "## Geometry result", "",
        f"At the current 8 m wall geometry, vertical support of 160 kg needs about `{geometry['vertical_support_tension_each_n'][0]:.1f} N` per line and simultaneously creates `{geometry['net_forward_force_at_vertical_support_n']:.1f} N` forward pull.",
        f"The 300 N-per-line operational check creates `{geometry['seat_proof_forward_force_n']:.1f} N` forward and `{geometry['seat_proof_upward_force_n']:.1f} N` upward; a provisional braced test-fixture wrench remains active in the snapshot.",
        "", "## Acceptance", "",
    ])
    lines.extend(f"- [{'x' if value else ' '}] `{key}`" for key, value in acceptance.items())
    lines.extend([
        "", "## Boundary", "",
        "A5B now provides the declared reduced-state, self-consistency-checked I2 initial snapshot without replaying A3 or resetting the Stage 8 body. The checksum is not authentication or proof of simulation history. It does not authorize lifting: I2 must continue the braced support state and explicitly choose wall traversal, a different receiver geometry, or a body/ground/wall contact model before support release.",
        "The cable is massless in A5B dynamics. Its density is retained only as metadata; distributed cable mass, sag, waves and guide contact are mandatory I2/final-model additions.",
        "The 300 N check is an operational connection check. The old 2.594 kN-per-line load and 22.2 kN structural requirement remain offline fixture/structural qualifications.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_continuous_capture_proof_3d")
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "anchor_a5b_continuous_capture_proof_3d.json")
    args = parser.parse_args()
    scenario = load_scenario(args.scenario)
    results = run_all_cases(scenario)
    fine = simulate_case(
        scenario, scenario.cases[0],
        flight_dt_s=0.5 * scenario.flight_dt_s,
        contact_dt_s=0.5 * scenario.contact_dt_s,
        proof_dt_s=0.5 * scenario.proof_dt_s,
    )
    acceptance = evaluate_acceptance(scenario, results, fine)
    output = SIMULATION_ROOT / "results" / "anchor_a5b" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    nominal = results["nominal_supported_dual"]
    if nominal.snapshot is not None:
        (output / "i2_initial_snapshot.json").write_text(json.dumps(nominal.snapshot, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    for name, result in results.items():
        (output / f"{name}_time_history.json").write_text(json.dumps(result.samples, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (output / f"{name}_events.json").write_text(json.dumps(result.events, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    model_path = SIMULATION_ROOT / "src" / "odm_sim" / "anchor_a5b_continuous_capture_3d.py"
    summary = {
        "scenario_id": scenario.scenario_id, "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(), "python": platform.python_version(),
        "hardware_predictive": False,
        "scenario_path": str(scenario.source_path), "scenario_sha256": sha256(scenario.source_path),
        "model_path": str(model_path), "model_sha256": sha256(model_path),
        "dependencies": {
            "body": {"path": str(scenario.body_path), "sha256": sha256(scenario.body_path)},
            "drive": {"path": str(scenario.drive_path), "sha256": sha256(scenario.drive_path)},
            "cable": {"path": str(scenario.cable_path), "sha256": sha256(scenario.cable_path)},
            "body_model": {"path": str(Path(body_model.__file__).resolve()), "sha256": sha256(Path(body_model.__file__).resolve())},
            "drive_model": {"path": str(Path(drive_model.__file__).resolve()), "sha256": sha256(Path(drive_model.__file__).resolve())},
            "drive_runtime_model": {"path": str(Path(drive_runtime_model.__file__).resolve()), "sha256": sha256(Path(drive_runtime_model.__file__).resolve())},
            "cable_model": {"path": str(Path(cable_model.__file__).resolve()), "sha256": sha256(Path(cable_model.__file__).resolve())},
        },
        "solver": {
            "flight_dt_s": scenario.flight_dt_s, "contact_dt_s": scenario.contact_dt_s,
            "proof_dt_s": scenario.proof_dt_s,
            "fine_flight_dt_s": 0.5 * scenario.flight_dt_s,
            "fine_contact_dt_s": 0.5 * scenario.contact_dt_s,
            "fine_proof_dt_s": 0.5 * scenario.proof_dt_s,
        },
        "anchor_geometry": anchor_geometry_report(scenario),
        "cases": {name: result.summary for name, result in results.items()},
        "fine_nominal": fine.summary,
        "acceptance": acceptance,
        "i2_snapshot_path": str(output / "i2_initial_snapshot.json"),
        "i2_motion_authorized": False,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
