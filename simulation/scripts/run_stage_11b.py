from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from odm_sim import stage11b_sensing_fault_supervision as model  # noqa: E402


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", type=Path, default=ROOT / "scenarios/stage_11b_sensing_fault_supervision.json")
    parser.add_argument("--run-id", default="candidate_sensing_fault_supervision")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id):
        parser.error("run-id must contain only letters, numbers, underscores or hyphens")
    out = ROOT / "results/stage_11b" / args.run_id
    out.mkdir(parents=True, exist_ok=True)
    cp_path = out / "stage_11b_checkpoint.json"
    cp_path.unlink(missing_ok=True)
    started = time.perf_counter()
    s = model.load_scenario(args.scenario)
    audit, acceptance = model.analyze(s)
    checkpoint = model.seal_checkpoint(s, audit, acceptance)
    summary = {
        "scenario_id": s.raw["scenario_id"], "generated_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(), "python": platform.python_version(),
        "elapsed_s": time.perf_counter() - started, "hardware_predictive": False,
        "motion_authorized": False, "support_release_authorized": False,
        "scenario_sha256": model._sha(s.source_path), "model_sha256": model._sha(Path(model.__file__)),
        "dependencies": {name: {"path": str(path), "sha256": model._sha(path)} for name, path in s.dependency_paths.items()},
        "audit": model.compact_audit(audit), "acceptance": acceptance,
        "sources": s.raw["sources"], "not_modeled": list(s.not_modeled),
        "checkpoint_written": checkpoint is not None,
    }
    write_json(out / "summary.json", summary)
    write_json(out / "fault_case_campaign.json", audit["fault_cases"])
    write_json(out / "nominal_noise_campaign.json", audit["nominal_noise_seeds"])
    write_json(out / "detector_uncertainty_campaign.json", audit["detector_uncertainty_campaign"])
    write_json(out / "visualization_data.json", {"cases": audit["fault_cases"], "uncertainty_counts": audit["detector_uncertainty_campaign"]["classification_counts"], "boundary": audit["boundary"]})
    lines = ["# Stage 11B sensing and fault supervision", "", f"Development acceptance: {sum(acceptance.values())}/{len(acceptance)} gates.", "", "Full supported-ascent replay; responses do not alter the recorded mechanics. Every physical stopping outcome remains unassessed.", "", "| Case | Detector | Latency (ms) | Terminal | Test |", "|---|---|---:|---|---|"]
    for name, row in audit["fault_cases"].items():
        latency = "—" if row["detection_latency_s"] is None else f"{row['detection_latency_s'] * 1000:.1f}"
        lines.append(f"| {name} | {row['detector']} | {latency} | {row['terminal']} | {'PASS' if row['campaign_pass'] else 'FAIL'} |")
    lines += ["", "## Model limits", ""] + [f"- {value}" for value in s.not_modeled]
    lines += ["", "## Acceptance", ""] + [f"- [{'x' if value else ' '}] {name}" for name, value in acceptance.items()]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if checkpoint is not None:
        write_json(cp_path, checkpoint)
    print(json.dumps({"output": str(out), "gates_passed": sum(acceptance.values()), "gate_count": len(acceptance), "checkpoint_written": checkpoint is not None, "elapsed_s": summary["elapsed_s"]}))
    return 0 if checkpoint else 1


if __name__ == "__main__":
    raise SystemExit(main())
