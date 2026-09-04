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

from odm_sim import stage_a6_detailed_attachment_uncertainty as model  # noqa: E402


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
    audit = summary["audit"]
    nominal = audit["nominal"]
    contact = nominal["contact"]
    keeper = nominal["keeper"]
    uncertainty = audit["uncertainty"]
    cases = audit["cases"]
    lines = [
        "# Stage A6 detailed attachment and target-uncertainty report", "",
        f"- Development acceptance: **{'PASS' if all(summary['acceptance'].values()) else 'FAIL'} ({sum(summary['acceptance'].values())}/{len(summary['acceptance'])})**",
        "- Hardware prediction, support release or human-use conclusion: **NO**", "",
        "## Imported boundary", "",
        "The nominal offset, orientation and incidence are copied field-exactly from the sealed A5B contact result. This stage does not advance or reset the continuous runtime; it is a candidate target/contact submodel for later integration.", "",
        "## Nominal detailed contact", "",
        f"- Classification: `{nominal['classification']}`.",
        f"- Peak force / total penetration / duration: `{contact['peak_force_n']:.1f} N` / `{contact['peak_penetration_m']*1000:.2f} mm` / `{contact['contact_duration_s']*1000:.3f} ms`.",
        f"- Restitution: `{contact['coefficient_of_restitution']:.4f}`; energy residual `{contact['energy_relative_residual']:.3e}`; momentum residual `{contact['momentum_relative_residual']:.3e}` relative.",
        f"- Keeper closes at `{keeper['close_time_s']*1000:.3f} ms`; capacity after `{int(summary['scenario']['keeper_and_retention']['reference_cycles'])}` modeled cycles is `{keeper['degraded_capacity_at_reference_cycles_n']:.1f} N`.",
        f"- Development pull capacity factor is `{keeper['development_capacity_factor']:.3f}x` against a required `{summary['scenario']['keeper_and_retention']['required_development_capacity_factor']:.3f}x` provisional screen.", "",
        "## Failure cases", "",
    ]
    lines += [f"- `{name}` -> `{row['classification']}`" for name, row in cases.items()]
    lines += ["", "## Uncertainty campaigns", "",
              f"- Deterministic grid: `{uncertainty['grid_total']}` cases; `{uncertainty['grid_counts']}`.",
              f"- Halton campaign: `{uncertainty['halton_total']}` cases; `{uncertainty['halton_counts']}`.",
              f"- Retained fraction over the deliberately broad Halton box: `{100*uncertainty['halton_retained_fraction']:.2f}%`. This is not a real-world probability because no input distribution has been measured.", "",
              "## Acceptance checks", ""]
    lines += [f"- [{'x' if passed else ' '}] `{name}`" for name, passed in summary["acceptance"].items()]
    lines += ["", "## Remaining boundary", ""] + [f"- {item}" for item in summary["not_modeled"]]
    lines += ["", "## Decision", "",
              "Passing A6 means the attachment submodel distinguishes geometric miss, speed-window miss, marginal retention, late-keeper bounce, pullout and provisional damage-screen outcomes. It does not prove the wall, receiver, projectile or keeper. Selected material coupons and fixture tests remain mandatory before hardware prediction."]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", type=Path, default=SIMULATION_ROOT / "scenarios" / "stage_a6_detailed_attachment_uncertainty.json")
    parser.add_argument("--run-id", default="candidate_detailed_attachment_uncertainty")
    args = parser.parse_args()
    scenario = model.load_scenario(args.scenario)
    audit, acceptance = model.analyze(scenario)
    checkpoint = model.seal_checkpoint(scenario, audit, acceptance)
    output = SIMULATION_ROOT / "results" / "stage_a6" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    checkpoint_path = output / "stage_a6_checkpoint.json"
    if checkpoint is None:
        checkpoint_path.unlink(missing_ok=True)
    else:
        write_json(checkpoint_path, checkpoint)
    compact = model.compact_audit(audit)
    summary = {
        "scenario_id": scenario.raw["scenario_id"], "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(), "platform": platform.platform(),
        "python": platform.python_version(), "hardware_predictive": False,
        "motion_authorized": False, "support_release_authorized": False,
        "scenario_path": str(scenario.source_path), "scenario_sha256": sha256(scenario.source_path),
        "model_path": str(Path(model.__file__).resolve()), "model_sha256": sha256(Path(model.__file__).resolve()),
        "dependencies": {name: {"path": str(path), "sha256": sha256(path)} for name, path in scenario.dependency_paths.items()},
        "sources": deepcopy(scenario.raw["sources"]), "scenario": deepcopy(scenario.raw),
        "audit": compact, "acceptance": acceptance,
        "checkpoint_written": checkpoint is not None, "checkpoint_path": str(checkpoint_path) if checkpoint else None,
        "not_modeled": list(scenario.not_modeled),
    }
    write_json(output / "summary.json", summary)
    write_json(output / "contact_time_history.json", audit["nominal"]["contact"]["history"])
    write_json(output / "case_campaign.json", {name: {k: v for k, v in row.items() if k != "contact"} | {"contact": {k: v for k, v in row["contact"].items() if k != "history"}} for name, row in audit["cases"].items()})
    write_json(output / "speed_reduction_benchmark.json", audit["speed_reduction_benchmark"])
    write_json(output / "material_sensitivity.json", audit["material_sensitivity"])
    write_json(output / "uncertainty_campaign.json", audit["uncertainty"])
    write_json(output / "visualization_data.json", {
        "status": "PASS" if all(acceptance.values()) else "FAIL", "target": scenario.raw["candidate_target"],
        "imported_nominal": scenario.raw["imported_nominal_contact"], "nominal": compact["nominal"],
        "cases": {name: {"classification": row["classification"], "inputs": row["inputs"], "geometry": row["geometry"]} for name, row in compact["cases"].items()},
        "grid_counts": audit["uncertainty"]["grid_counts"], "halton_counts": audit["uncertainty"]["halton_counts"],
        "halton_samples": audit["uncertainty"]["stored_halton_samples"], "acceptance": acceptance,
    })
    write_report(output / "report.md", summary)
    print(output)
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
