"""Run the approved Stage 1 cases and write a reproducible result bundle."""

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


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = SIMULATION_ROOT / "src"
sys.path.insert(0, str(SRC_ROOT))

from odm_sim.stage01 import (  # noqa: E402
    evaluate_acceptance,
    load_scenario,
    result_summary,
    run_convergence,
    simulate_case,
)
from odm_sim.svg_plot import write_stage01_svg  # noqa: E402


CSV_FIELDS = [
    "time_s",
    "position_m",
    "analytic_position_m",
    "position_error_m",
    "velocity_m_per_s",
    "analytic_velocity_m_per_s",
    "velocity_error_m_per_s",
    "acceleration_m_per_s2",
    "tension_n",
    "gravitational_force_n",
    "kinetic_energy_j",
    "potential_energy_j",
    "mechanical_energy_change_j",
    "cable_work_j",
    "energy_residual_j",
    "normalized_energy_residual",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_result_csv(path: Path, result: object) -> None:
    samples = getattr(result, "samples")
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for sample in samples:
            writer.writerow(asdict(sample))


def write_convergence_csv(path: Path, rows: list[dict[str, float | int]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_markdown_report(path: Path, summary: dict[str, object]) -> None:
    primary = summary["cases"]["primary_constant_tension"]
    equilibrium = summary["cases"]["equilibrium"]
    checks = summary["acceptance"]["checks"]
    status = "PASS" if summary["acceptance"]["passed"] else "FAIL"
    check_lines = "\n".join(
        f"- [{'x' if passed else ' '}] `{name}`" for name, passed in checks.items()
    )
    text = f"""# Stage 1 Numerical Result — {status}

**Machine checks:** {status}  
**Stage 1 user gate:** PENDING

## Solver

- Classical fixed-step fourth-order Runge–Kutta (RK4)
- Baseline step: `{summary['solver']['baseline_dt_s']} s`
- Coordinate: `+y` upward
- Equation: `m y_ddot = T - m g`

## Primary case endpoint

| Quantity | Numerical value |
| --- | ---: |
| Position | {primary['endpoint_position_m']:.12g} m |
| Velocity | {primary['endpoint_velocity_m_per_s']:.12g} m/s |
| Acceleration | {primary['endpoint_acceleration_m_per_s2']:.12g} m/s² |
| Kinetic energy | {primary['endpoint_kinetic_energy_j']:.12g} J |
| Potential energy | {primary['endpoint_potential_energy_j']:.12g} J |
| Cable work | {primary['endpoint_cable_work_j']:.12g} J |
| Energy residual | {primary['endpoint_energy_residual_j']:.12g} J |

## Equilibrium endpoint

| Quantity | Numerical value |
| --- | ---: |
| Position | {equilibrium['endpoint_position_m']:.12g} m |
| Velocity | {equilibrium['endpoint_velocity_m_per_s']:.12g} m/s |
| Acceleration | {equilibrium['endpoint_acceleration_m_per_s2']:.12g} m/s² |

## Acceptance checks

{check_lines}

## Interpretation

In the primary case the 120 N cable tension exceeds the 98.0665 N weight by
21.9335 N. Dividing by 10 kg gives a constant upward acceleration of
2.19335 m/s². The numerical position and velocity overlap the analytic solution.

The cable performs positive work as it retracts while pulling upward. That work
becomes the increase in kinetic plus gravitational potential energy. The
reported residual is `cable work − change in mechanical energy`; it should be
zero to numerical roundoff.

The equilibrium case sets tension equal to weight. Its zero acceleration and
zero physical motion verify the force signs independently of the moving case.
Values near `1e-15` in the saved result are binary floating-point roundoff, not
a predicted displacement.

Passing these checks does not add motor, drum, cable, or hardware realism. It
only verifies that the Stage 1 equation was implemented consistently. Stage 2
remains unauthorized until the user understands and approves this result.
"""
    path.write_text(text, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="approved_baseline")
    parser.add_argument("--dt", type=float, default=0.01)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id) is None:
        raise SystemExit("run-id may contain only letters, numbers, '_' and '-'.")

    scenario_path = SIMULATION_ROOT / "scenarios" / "stage_01_toy_1d.json"
    scenario = load_scenario(scenario_path)
    primary = simulate_case(scenario, "primary_constant_tension", args.dt)
    equilibrium = simulate_case(scenario, "equilibrium", args.dt)
    convergence = run_convergence(scenario, "primary_constant_tension")
    acceptance = evaluate_acceptance(scenario, primary, equilibrium, convergence)

    output_dir = SIMULATION_ROOT / "results" / "stage_01" / args.run_id
    output_dir.mkdir(parents=True, exist_ok=True)
    write_result_csv(output_dir / "primary_constant_tension.csv", primary)
    write_result_csv(output_dir / "equilibrium.csv", equilibrium)
    write_convergence_csv(output_dir / "convergence.csv", convergence)
    write_stage01_svg(primary, output_dir / "primary_constant_tension.svg")
    write_stage01_svg(equilibrium, output_dir / "equilibrium.svg")

    code_paths = [
        SIMULATION_ROOT / "src" / "odm_sim" / "stage01.py",
        SIMULATION_ROOT / "src" / "odm_sim" / "svg_plot.py",
        Path(__file__).resolve(),
    ]
    summary: dict[str, object] = {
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
        "cases": {
            "primary_constant_tension": result_summary(primary),
            "equilibrium": result_summary(equilibrium),
        },
        "convergence": convergence,
        "acceptance": acceptance,
        "stage_gate": {
            "machine_checks_passed": acceptance["passed"],
            "user_approval": "pending",
            "status": "awaiting_user_approval"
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
