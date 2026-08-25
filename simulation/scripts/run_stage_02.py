"""Run Stage 2 and write a reproducible ideal-winch result bundle."""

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
SRC_ROOT = SIMULATION_ROOT / "src"
sys.path.insert(0, str(SRC_ROOT))

from odm_sim.stage02 import (  # noqa: E402
    evaluate_stage02_acceptance,
    force_speed_sweep,
    inertia_sweep,
    load_stage02_scenario,
    result_summary,
    run_stage02_convergence,
    simulate_stage02,
)
from odm_sim.stage02_plot import (  # noqa: E402
    write_stage02_time_history_svg,
    write_stage02_tradeoff_svg,
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_time_history(path: Path, result: object) -> None:
    rows = [asdict(sample) for sample in getattr(result, "samples")]
    write_rows(path, rows)


def write_markdown_report(path: Path, summary: dict[str, Any]) -> None:
    primary = summary["primary_case"]
    checks = summary["acceptance"]["checks"]
    reduction = summary["acceptance"]["stage_1_reduction"]
    status = "PASS" if summary["acceptance"]["passed"] else "FAIL"
    check_lines = "\n".join(
        f"- [{'x' if passed else ' '}] `{name}`" for name, passed in checks.items()
    )
    text = f"""# Stage 2 Numerical Result - {status}

**Machine checks:** {status}  
**Stage 2 user gate:** PENDING

## Question

How do prescribed motor torque and speed become line force and line speed through
a fixed-radius drum and a reduction gearbox, and how do motor/drum inertias
change the resulting acceleration?

## Conventions and equations

`N = motor speed / drum speed`, so `N > 1` is a reduction.

```text
motor speed = N * drum speed
line speed = drum radius * drum speed
static drive force = efficiency * N * motor torque / drum radius
gearbox input torque = motor torque - motor inertia * motor acceleration
effective mass = payload mass + drum inertia / radius^2
                 + efficiency * N^2 * motor inertia / radius^2
effective mass * acceleration = drive force - payload mass * gravity
```

The `N^2` term is important: a motor rotor looks progressively heavier at the
line as reduction increases.

## Synthetic reference case

| Input | Value |
| --- | ---: |
| Payload mass | 10 kg |
| Motor torque | 1.2 N m |
| Gear ratio `N` | 3:1 |
| Fixed drum radius | 0.025 m |
| Motoring efficiency | 0.85 |
| Motor inertia | 0.0001 kg m^2 |
| Drum inertia | 0.0002 kg m^2 |
| Duration | 2 s |

Every drivetrain value in this table is a Grade-D teaching assumption. It is
not measured Flipsky 63100, gearbox, or drum data.

## Reference result

| Quantity | Result |
| --- | ---: |
| Static torque-map drive force | {primary['static_drive_force_n']:.12g} N |
| Gearbox output force during acceleration | {primary['gearbox_output_force_n']:.12g} N |
| Actual payload cable tension | {primary['payload_line_tension_n']:.12g} N |
| Reflected rotating mass | {primary['reflected_rotating_mass_kg']:.12g} kg |
| Effective translating mass | {primary['effective_mass_kg']:.12g} kg |
| Constant acceleration | {primary['endpoint_acceleration_m_per_s2']:.12g} m/s^2 |
| Position after 2 s | {primary['endpoint_position_m']:.12g} m |
| Velocity after 2 s | {primary['endpoint_velocity_m_per_s']:.12g} m/s |
| Implied motor speed after 2 s | {primary['endpoint_motor_speed_rpm']:.12g} rpm |

The static torque-map force is larger than the dynamic gearbox output because
some prescribed motor torque accelerates the rotor before power reaches the
gearbox. The gearbox output then exceeds payload cable tension because it also
accelerates the drum. The payload still obeys `T_payload - m g = m a` exactly.

## Energy audit at 2 s

| Quantity | Result |
| --- | ---: |
| Motor shaft input work | {primary['endpoint_motor_input_work_j']:.12g} J |
| Declared gearbox loss | {primary['endpoint_gearbox_loss_j']:.12g} J |
| Mechanical energy increase | {primary['endpoint_mechanical_energy_change_j']:.12g} J |
| Residual: input - loss - mechanical | {primary['endpoint_energy_residual_j']:.12g} J |

The loss is exactly 15% of work entering the gearbox, after motor-rotor
acceleration, because this stage assumes a constant 85% motoring efficiency.
That is bookkeeping for this toy gearbox, not a real loss map.

## Force-speed meaning

At a prescribed motor torque and speed, increasing `N` multiplies drive force
in direct proportion and divides line speed in inverse proportion. Decreasing
drum radius does the same. Their product remains:

```text
drive force * line speed = efficiency * motor torque * motor speed
```

The 6500 rpm value in the sweep is only an algebraic reference. The model does
not yet say that the real motor can produce 1.2 N m at 6500 rpm, and it does not
enforce any torque-speed, voltage, current, or power limit. Those enter Stage 3.

## Stage 1 reduction

With unity efficiency, zero rotor/drum inertia, and motor torque chosen to make
120 N of drive force, the Stage 2 model gives:

| Quantity | Stage 2 reduction |
| --- | ---: |
| Acceleration | {reduction['acceleration_m_per_s2']:.12g} m/s^2 |
| Velocity at 2 s | {reduction['velocity_m_per_s']:.12g} m/s |
| Position at 2 s | {reduction['position_m']:.12g} m |

These are the Stage 1 hand-solution values.

## Acceptance checks

{check_lines}

## Domain boundary

This run is valid only for a taut line moving in the commanded retraction
direction with positive motor input power. Backdriving, payout, braking, and
regeneration reverse the power flow; the same efficiency equation cannot be
reused. This model deliberately rejects a dynamic case that would accelerate
into payout.

Passing Stage 2 verifies the ideal mechanical mapping and energy accounting. It
does not choose a gearbox or drum, predict the purchased 140KV motor, or establish
a safe human load. Stage 3 remains unauthorized until the user approves this
stage.
"""
    path.write_text(text, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="candidate_baseline")
    parser.add_argument("--dt", type=float, default=0.01)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id) is None:
        raise SystemExit("run-id may contain only letters, numbers, '_' and '-'.")

    scenario_path = SIMULATION_ROOT / "scenarios" / "stage_02_ideal_winch.json"
    scenario = load_stage02_scenario(scenario_path)
    result = simulate_stage02(scenario, args.dt)
    force_speed_rows = force_speed_sweep(scenario)
    inertia_rows = inertia_sweep(scenario)
    convergence = run_stage02_convergence(scenario)
    acceptance = evaluate_stage02_acceptance(
        scenario, result, force_speed_rows, convergence
    )

    output_dir = SIMULATION_ROOT / "results" / "stage_02" / args.run_id
    output_dir.mkdir(parents=True, exist_ok=True)
    write_time_history(output_dir / "primary_time_history.csv", result)
    write_rows(output_dir / "force_speed_sweep.csv", force_speed_rows)
    write_rows(output_dir / "inertia_sweep.csv", inertia_rows)
    write_rows(output_dir / "convergence.csv", convergence)
    write_stage02_time_history_svg(result, output_dir / "primary_time_history.svg")
    write_stage02_tradeoff_svg(scenario, output_dir / "winch_tradeoffs.svg")

    code_paths = [
        SIMULATION_ROOT / "src" / "odm_sim" / "stage02.py",
        SIMULATION_ROOT / "src" / "odm_sim" / "stage02_plot.py",
        Path(__file__).resolve(),
    ]
    summary: dict[str, Any] = {
        "run_id": args.run_id,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scenario_id": scenario.scenario_id,
        "hardware_predictive": False,
        "scenario_sha256": sha256(scenario_path),
        "code_sha256": {path.name: sha256(path) for path in code_paths},
        "solver": {
            "name": "classical_fixed_step_rk4",
            "baseline_dt_s": args.dt,
            "convergence_dt_s": [0.04, 0.02, 0.01],
            "python": sys.version,
            "platform": platform.platform(),
            "random_seed": None,
        },
        "model_domain": {
            "power_flow": "motoring_only",
            "line": "taut_massless_inextensible_no_slip",
            "drum_radius": "fixed",
            "reference_motor_speed_is_dynamic_limit": False,
            "motor_electrical_model_present": False,
            "backdriving_or_regeneration_present": False,
        },
        "primary_case": result_summary(result),
        "force_speed_sweep_rows": len(force_speed_rows),
        "inertia_sweep_rows": len(inertia_rows),
        "convergence": convergence,
        "acceptance": acceptance,
        "stage_gate": {
            "machine_checks_passed": acceptance["passed"],
            "user_approval": "pending",
            "status": "awaiting_user_approval",
        },
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    write_markdown_report(output_dir / "report.md", summary)
    print(json.dumps(summary["acceptance"], indent=2, sort_keys=True))
    print(f"Results: {output_dir}")
    return 0 if acceptance["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
