"""Check delivered stage data, source hashes and figure lineage without rerunning physics."""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGES = {
    "10A": ("stage_10a/candidate_distributed_flexible_cable_benchmarks", "stage_10a_checkpoint.json", "stage_10a_flexible_cable_benchmarks.json", "stage10a_flexible_cable_benchmarks.py"),
    "10B": ("stage_10b/candidate_guided_capstan_storage_reintegration", "stage_10b_checkpoint.json", "stage_10b_guides_terminations_capstan_storage.json", "stage10b_guides_terminations_capstan_storage.py"),
    "A6": ("stage_a6/candidate_detailed_attachment_uncertainty", "stage_a6_checkpoint.json", "stage_a6_detailed_attachment_uncertainty.json", "stage_a6_detailed_attachment_uncertainty.py"),
    "11A": ("stage_11a/candidate_environment_structure_contacts", "stage_11a_checkpoint.json", "stage_11a_environment_structure_contacts.json", "stage11a_environment_structure_contacts.py"),
    "11B": ("stage_11b/candidate_sensing_fault_supervision", "stage_11b_checkpoint.json", "stage_11b_sensing_fault_supervision.json", "stage11b_sensing_fault_supervision.py"),
}


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def integrity(value):
    cp = deepcopy(value); cp.pop("integrity_sha256", None)
    return hashlib.sha256(json.dumps(cp, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def numbers(value):
    if isinstance(value, bool): return 0
    if isinstance(value, (int, float)):
        if not math.isfinite(value): raise ValueError("nonfinite number")
        return 1
    if isinstance(value, dict): return sum(numbers(x) for x in value.values())
    if isinstance(value, list): return sum(numbers(x) for x in value)
    return 0


def main():
    report = {"generated_utc": datetime.now(timezone.utc).isoformat(), "stages": {}}
    for name, (directory, checkpoint, scenario, model) in STAGES.items():
        folder = ROOT / "results" / directory
        files = sorted(folder.glob("*.json"))
        counts = {path.name: numbers(json.loads(path.read_text(encoding="utf-8"))) for path in files}
        summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        cp = json.loads((folder / checkpoint).read_text(encoding="utf-8"))
        checks = {
            "checkpoint_integrity": cp["integrity_sha256"] == integrity(cp),
            "scenario_matches_source": summary["scenario_sha256"] == sha(ROOT / "scenarios" / scenario),
            "model_matches_source": summary["model_sha256"] == sha(ROOT / "src/odm_sim" / model),
            "all_model_gates_pass": all(summary["acceptance"].values()),
            "checkpoint_gates_match_summary": summary["acceptance"] == cp["acceptance"],
            "nonpredictive_boundary": summary["hardware_predictive"] is False and cp["hardware_predictive"] is False,
        }
        report["stages"][name] = {"checks": checks, "json_file_count": len(files), "numeric_value_count": sum(counts.values()), "per_file_numeric_counts": counts, "checkpoint_sha256": sha(folder / checkpoint)}
    fig = json.loads((ROOT / "results/stage_10_11_review/figure-source-manifest.json").read_text())
    report["figures"] = {
        "sources_current": all(sha(ROOT / path) == expected for path, expected in fig["sources"].items()),
        "renderer_current": sha(ROOT / "scripts/render_stage_10_11_report.py") == fig["renderer_sha256"],
    }
    motion = json.loads((ROOT / "results/stage_10b/candidate_guided_capstan_storage_reintegration/supported_motion_time_history.json").read_text())
    peak = max(motion, key=lambda row: row["rise_m"])
    report["ascent_trace"] = {"final_rise_m": motion[-1]["rise_m"], "maximum_rise_m": peak["rise_m"], "maximum_rise_time_s": peak["elapsed_i2_2c_s"], "overshoot_above_command_m": peak["rise_m"] - .5}
    report["passed"] = all(all(row["checks"].values()) for row in report["stages"].values()) and all(report["figures"].values())
    (ROOT / "results/stage_10_11_review/artifact-audit.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__": raise SystemExit(main())
