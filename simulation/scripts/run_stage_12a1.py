"""Run/seal Stage 12A-1 only after exact equivalence and a clean regression."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from simulation.src.odm_sim import stage12a_shared_timeline as model


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seal", action="store_true")
    args = parser.parse_args()
    out = ROOT / "results/stage_12a1/shared_timeline_reference"
    out.mkdir(parents=True, exist_ok=True)
    cp_path = out / "stage_12a1_checkpoint.json"
    started = time.perf_counter()
    inputs = model.load_inputs(ROOT / "scenarios/stage_12a1_shared_timeline.json")
    audit = model.run_verification(inputs, progress=lambda msg: print(msg, flush=True))
    elapsed = time.perf_counter() - started
    if not all(audit["acceptance"].values()):
        write_json(out / "failed_audit.json", {k:v for k,v in audit.items() if k != "example_restart"})
        cp_path.unlink(missing_ok=True)
        print(json.dumps(audit["acceptance"], indent=2)); return 1
    if args.seal:
        previous = json.loads((out / "summary.json").read_text())
        compact = {k:v for k,v in audit.items() if k not in ("example_restart", "reference_trace")}
        if previous["audit"] != compact: raise ValueError("fresh verification differs from saved campaign; refusing seal")
        regression = json.loads((out.parent / "verification/regression.json").read_text())
        if not regression["passed"] or any(regression[k] for k in ("failures", "errors", "skipped", "expected_failures", "unexpected_successes", "sources_changed_during_run")): raise ValueError("complete clean regression required")
        for name, expected in regression["source_manifest"].items():
            if model.sha(ROOT / name) != expected: raise ValueError("regression source changed: " + name)
        new_test = "tests/test_stage12a_shared_timeline.py"
        if new_test not in {name.replace("\\", "/") for name in regression["source_manifest"]}: raise ValueError("regression did not include Stage 12A-1")
        cp = {"schema_version": 1, "status": "STAGE_12A1_SHARED_TIMELINE_REFERENCE_PASSED", "acceptance_evaluated": True,
              "hardware_predictive": False, "motion_authorized": False, "support_release_authorized": False,
              "continuous_launch_to_stop": False, "physical_stop_proven": False,
              "source_manifest": audit["sources"], "scenario_sha256": model.sha(inputs.source_path),
              "acceptance": audit["acceptance"], "regression_sha256": model.sha(out.parent / "verification/regression.json"),
              "artifacts": {name: model.sha(out/name) for name in ("summary.json", "reference_time_history.json", "restart_boundaries.json", "example_restart_2_5s.json", "energy_boundary_diagnostic.json")},
              "verification_scripts": {name: model.sha(ROOT/"scripts"/name) for name in ("run_stage_12a1.py", "diagnose_stage12a_energy_boundary.py", "run_parallel_regression.py", "run_regression.py")},
              "not_modeled": inputs.raw["not_modeled"]}
        cp["integrity_sha256"] = model.integrity(cp)
        write_json(cp_path, cp)
        print(json.dumps({"sealed": True, "gates": len(cp["acceptance"]), "tests": regression["tests_run"], "verification_seconds": elapsed})); return 0
    cp_path.unlink(missing_ok=True)
    write_json(out / "reference_time_history.json", audit["reference_trace"])
    write_json(out / "restart_boundaries.json", audit["restart_boundaries"])
    write_json(out / "example_restart_2_5s.json", audit["example_restart"])
    write_json(out / "summary.json", {"generated_utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(), "elapsed_s": elapsed, "audit": {k:v for k,v in audit.items() if k not in ("example_restart", "reference_trace")}})
    print(json.dumps({"gates": len(audit["acceptance"]), "passed": sum(audit["acceptance"].values()), "elapsed_s": elapsed, "sealed": False})); return 0


if __name__ == "__main__": raise SystemExit(main())
