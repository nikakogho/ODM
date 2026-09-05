"""Read-only trajectory diagnostic; does not change the sealed reference law.

Compare the inherited residual with a body/projectile/cable control volume:
the recorded tension-times-retrieval work already crosses the drive boundary.
An external brake's loss must not also be subtracted inside that volume.
This diagnoses the ledger, not the detailed brake or full electromechanics.
"""
from __future__ import annotations
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from simulation.src.odm_sim import stage12a_shared_timeline as m


def main():
    started = time.perf_counter()
    inputs = m.load_inputs(ROOT / "scenarios/stage_12a1_shared_timeline.json")
    dynamic, initial, eyes, _ = m.prepare_reference(inputs)
    case = m.ascent.Case(name="stage12a1_dual_drive_power_loss", fault="dual_drive_power_loss", fault_time_s=2.5)
    rows = []
    for dt in (.001, .0005, .00025):
        w = m.WorldStepper(dynamic, case, initial, eyes, dt_s=dt)
        maximum_correct_volume, maximum_inherited, samples = 0.0, 0.0, []
        while not w.finished:
            w.advance()
            with w._boundary(): energy = m.transition._mechanical_energy(w.base, w.state)
            body_volume_residual = w.initial_energy + w.external_work + w.actuator_work + w.constraint_work - w.internal_damping_loss - energy
            inherited_residual = body_volume_residual - w.brake_loss
            maximum_correct_volume = max(maximum_correct_volume, abs(body_volume_residual))
            maximum_inherited = max(maximum_inherited, abs(inherited_residual))
            if w.index % round(.02/dt) == 0 or w.finished:
                samples.append({"elapsed_s": w.index*dt, "brake_loss_j": w.brake_loss, "body_volume_residual_j": body_volume_residual, "inherited_residual_j": inherited_residual})
        result = {"dt_s": dt, "maximum_inherited_residual_j": maximum_inherited, "maximum_body_volume_residual_j": maximum_correct_volume,
                  "final_body_volume_residual_j": body_volume_residual, "final_inherited_residual_j": inherited_residual,
                  "brake_loss_j": w.brake_loss, "terminal": w.result().summary["terminal_state"], "samples": samples}
        rows.append(result)
        print(json.dumps({k:v for k,v in result.items() if k != "samples"}), flush=True)
    report = {"generated_utc": datetime.now(timezone.utc).isoformat(), "elapsed_s": time.perf_counter()-started,
              "boundary": "body, two projectiles, joint and axial cable energy; excludes drive rotational energy and brake heat",
              "equation": "E_initial + external_work + cable_boundary_work + constraint_work - internal_damping_loss - E_final",
              "reference_equations_changed": False, "physical_stop_proven": False, "full_electromechanical_energy_validation": False,
              "source_manifest": m.source_manifest(), "diagnostic_source_sha256": m.sha(Path(__file__)), "rows": rows}
    report["integrity_sha256"] = m.integrity(report)
    out = ROOT / "results/stage_12a1/shared_timeline_reference/energy_boundary_diagnostic.json"
    out.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    return 0


if __name__ == "__main__": raise SystemExit(main())
