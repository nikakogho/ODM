"""Run the Stage 4C event-driven traction drivetrain simulation."""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import sys
from typing import Any


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.stage04_dynamics import (  # noqa: E402
    Result,
    convergence_check,
    evaluate_acceptance,
    load_stage04_dynamics_scenario,
    moving_engagement_is_rejected,
    run_all_cases,
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def event_time(result: Result, name: str) -> str:
    event = next((row for row in result.events if row["event"] == name), None)
    return "—" if event is None else f"{float(event['time_s']):.4f}"


def write_report(
    path: Path,
    summaries: dict[str, dict[str, float | bool | str]],
    results: dict[str, Result],
    checks: dict[str, bool],
    convergence: dict[str, float],
) -> None:
    rows = []
    for name, summary in summaries.items():
        rows.append(
            "| "
            + " | ".join(
                [
                    name,
                    f"{float(summary['max_line_tension_n']):.1f}",
                    f"{float(summary['max_motor_current_a']):.1f}",
                    f"{float(summary['accumulated_slip_m']):.3f}",
                    f"{float(summary['final_payload_position_m']):.3f}",
                    "yes" if bool(summary["limiter_tripped"]) else "no",
                    f"{100.0 * float(summary['relative_energy_residual']):.2f}%",
                ]
            )
            + " |"
        )
    check_rows = "\n".join(
        f"- [{'x' if passed else ' '}] `{name}`" for name, passed in checks.items()
    )
    events = []
    for name, result in results.items():
        events.append(
            f"| {name} | {event_time(result, 'clutch_locked')} | "
            f"{event_time(result, 'line_taut')} | {event_time(result, 'payload_lift_off')} | "
            f"{event_time(result, 'power_loss')} | {event_time(result, 'line_snag')} | "
            f"{event_time(result, 'torque_limiter_tripped')} | {event_time(result, 'capstan_stopped')} |"
        )
    text = f"""# Stage 4C — Event-driven traction drivetrain

**Development simulation:** {'PASS' if all(checks.values()) else 'FAIL'}  
**Hardware-prediction gate:** OPEN  
**Human-use gate:** OPEN / NOT APPROVED

This 1D simulation joins the previously separate architectural pieces in their
intended load-path order:

`motor → load-disconnecting torque limiter → spring-applied brake → 16:1 gearbox → bistable tooth clutch → supported traction capstan → low-tension storage spool`

It explicitly resolves slack-to-taut pickup, line elasticity and damping,
capstan traction/slip, clutch engagement state, brake timing, torque-limiter
trip, capstan/output inertia, storage radius, and an energy ledger. It does not
yet include the Stage 5 sampled controller, electrical transients, regeneration,
thermal state, backlash, or empirically measured rope/capstan friction.

## Case results

| Case | Peak tension (N) | Peak current (A) | Slip (m) | Final height (m) | Limiter trip | Energy residual |
| --- | ---: | ---: | ---: | ---: | :---: | ---: |
{chr(10).join(rows)}

The low-friction case is intentionally a detected failure, not a passing way to
lift: at `μ = 0.08`, six wraps and a 40 N tail provide only about 816 N of
traction, less than the 1,569 N static weight of the 160 kg moving mass. The
nominal `μ = 0.12` assumption must eventually be replaced by a conservative
measured rope/capstan friction map.

## Event times (seconds)

| Case | Clutch locked | Line taut | Lift-off | Power loss | Snag | Limiter trip | Capstan stopped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{chr(10).join(events)}

## Component loading represented

- 250 N m Mönninghoff Type 556 size-23-class bistable tooth clutch; the model
  limits engagement to near-zero relative speed and applies a 1.5 torque factor.
- 9.8 N m Mayr ROBA-servostop-class spring-applied brake on the gearbox input,
  equivalent to 144.3 N m at the output after the assumed gearbox efficiency.
- 6.5 N m Mayr EAS-compact size-01-class load-disconnecting limiter on the input,
  equivalent to 95.7 N m at the output.
- Neugart PLE080-class 16:1 gearbox basis: 102 N m declared continuous output
  screen and 192 N m catalog maximum screen. The snag transient reaches 144.3
  N m through the stopped load path, above the continuous figure but below the
  maximum; duty-cycle and emergency-stop-energy approval remain vendor questions.

## Development checks

{check_rows}

## Numerical check

- Base-to-fine final-position change: `{convergence['base_to_fine_final_position_m']:.8f} m`
- Base-to-fine peak-tension change: `{convergence['base_to_fine_peak_tension_n']:.4f} N`
- Deliberate moving engagement probe rejected: `{moving_engagement_is_rejected(load_stage04_dynamics_scenario(SIMULATION_ROOT / 'scenarios' / 'stage_04c_traction_dynamics.json'))}`

The result is a credible architecture-development model, not evidence that a
particular assembled mechanism is safe. Exact order codes, interfaces, dynamic
test data, and component-vendor approval are still unresolved.
"""
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_real_components")
    args = parser.parse_args()
    if re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id) is None:
        raise SystemExit("invalid run-id")

    scenario_path = SIMULATION_ROOT / "scenarios" / "stage_04c_traction_dynamics.json"
    code_path = SIMULATION_ROOT / "src" / "odm_sim" / "stage04_dynamics.py"
    scenario = load_stage04_dynamics_scenario(scenario_path)
    results = run_all_cases(scenario)
    summaries = {name: result.summary for name, result in results.items()}
    checks = evaluate_acceptance(scenario, results)
    convergence = convergence_check(scenario)

    summary: dict[str, Any] = {
        "scenario_id": scenario.scenario_id,
        "run_id": args.run_id,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scenario_sha256": sha256(scenario_path),
        "code_sha256": sha256(code_path),
        "python": sys.version,
        "platform": platform.platform(),
        "solver": {
            "method": "event-driven semi-implicit fixed-step",
            "base_time_step_s": scenario.base_time_step_s,
            "output_interval_s": scenario.output_interval_s,
            "duration_s": scenario.duration_s,
        },
        "component_screen": {
            "gearbox_continuous_output_torque_n_m": scenario.gearbox_continuous_torque_n_m,
            "gearbox_max_output_torque_n_m": scenario.gearbox_max_torque_n_m,
            "clutch_rated_output_torque_n_m": scenario.clutch_rated_torque_n_m,
            "brake_rated_input_torque_n_m": scenario.brake_rated_input_torque_n_m,
            "brake_output_equivalent_torque_n_m": scenario.brake_output_torque_n_m,
            "torque_limiter_input_setting_n_m": scenario.torque_limiter_input_setting_n_m,
            "torque_limiter_output_equivalent_torque_n_m": scenario.limiter_output_torque_n_m,
        },
        "cases": summaries,
        "events": {name: list(result.events) for name, result in results.items()},
        "convergence": convergence,
        "checks": checks,
        "development_checks_passed": all(checks.values()),
        "hardware_prediction_gate_passed": False,
        "human_use_gate_passed": False,
        "user_approval": "pending",
    }

    output = SIMULATION_ROOT / "results" / "stage_04c" / args.run_id
    output.mkdir(parents=True, exist_ok=True)
    (output / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    with (output / "time_history.csv").open("w", encoding="utf-8", newline="") as handle:
        first_sample = next(iter(results.values())).samples[0]
        fieldnames = ["case", *asdict(first_sample).keys()]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for name, result in results.items():
            for sample in result.samples:
                writer.writerow({"case": name, **asdict(sample)})

    with (output / "events.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["case", "event", "time_s"])
        writer.writeheader()
        for name, result in results.items():
            for event in result.events:
                writer.writerow({"case": name, **event})

    write_report(output / "report.md", summaries, results, checks, convergence)
    print(
        json.dumps(
            {
                "development_checks_passed": all(checks.values()),
                "hardware_prediction_gate_passed": False,
                "human_use_gate_passed": False,
                "results": str(output),
            },
            indent=2,
        )
    )
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
