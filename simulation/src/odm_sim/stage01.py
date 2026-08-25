"""Stage 1: hand-verifiable one-dimensional point-mass dynamics.

The numerical state is ``(position, velocity, cumulative_cable_work)``.  A
fixed-step classical RK4 method integrates the state so the implementation is
transparent and has no solver dependency.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any


class ScenarioError(ValueError):
    """Raised when a scenario violates the Stage 1 contract."""


@dataclass(frozen=True)
class ScenarioCase:
    """A prescribed constant-tension case."""

    name: str
    tension_n: float
    configured_analytic_endpoint: dict[str, float]

    def __post_init__(self) -> None:
        if not math.isfinite(self.tension_n):
            raise ScenarioError("Tension must be finite.")
        if self.tension_n < 0.0:
            raise ScenarioError("A cable cannot prescribe negative tension.")


@dataclass(frozen=True)
class Scenario:
    """Validated inputs for the approved Stage 1 problem."""

    scenario_id: str
    mass_kg: float
    gravity_m_per_s2: float
    initial_position_m: float
    initial_velocity_m_per_s: float
    duration_s: float
    cases: dict[str, ScenarioCase]
    acceptance: dict[str, float | bool]

    def __post_init__(self) -> None:
        positive = {
            "mass": self.mass_kg,
            "gravity": self.gravity_m_per_s2,
            "duration": self.duration_s,
        }
        for label, value in positive.items():
            if not math.isfinite(value) or value <= 0.0:
                raise ScenarioError(f"{label} must be finite and positive.")
        if not math.isfinite(self.initial_position_m):
            raise ScenarioError("Initial position must be finite.")
        if not math.isfinite(self.initial_velocity_m_per_s):
            raise ScenarioError("Initial velocity must be finite.")


@dataclass(frozen=True)
class Sample:
    """One numerical and analytic sample."""

    time_s: float
    position_m: float
    analytic_position_m: float
    position_error_m: float
    velocity_m_per_s: float
    analytic_velocity_m_per_s: float
    velocity_error_m_per_s: float
    acceleration_m_per_s2: float
    tension_n: float
    gravitational_force_n: float
    kinetic_energy_j: float
    potential_energy_j: float
    mechanical_energy_change_j: float
    cable_work_j: float
    energy_residual_j: float
    normalized_energy_residual: float


@dataclass(frozen=True)
class SimulationResult:
    """Complete output of one case at one fixed time step."""

    case_name: str
    dt_s: float
    steps: int
    samples: tuple[Sample, ...]

    @property
    def endpoint(self) -> Sample:
        return self.samples[-1]


def _measurement(
    mapping: dict[str, Any], key: str, expected_unit: str
) -> float:
    try:
        item = mapping[key]
        value = float(item["value"])
        unit = item["unit"]
    except (KeyError, TypeError, ValueError) as exc:
        raise ScenarioError(f"Invalid measurement for {key!r}.") from exc
    if unit != expected_unit:
        raise ScenarioError(
            f"{key!r} must use {expected_unit!r}; received {unit!r}."
        )
    if not math.isfinite(value):
        raise ScenarioError(f"{key!r} must be finite.")
    return value


def _configured_endpoint(case_data: dict[str, Any]) -> dict[str, float]:
    endpoint: dict[str, float] = {}
    for key, item in case_data.get("analytic_endpoint", {}).items():
        try:
            endpoint[key] = float(item["value"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ScenarioError(
                f"Invalid configured analytic endpoint field {key!r}."
            ) from exc
    return endpoint


def load_scenario(path: str | Path) -> Scenario:
    """Load and validate the approved Stage 1 JSON scenario."""

    scenario_path = Path(path)
    try:
        raw = json.loads(scenario_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ScenarioError(f"Could not load scenario: {scenario_path}") from exc

    if raw.get("stage_0_status") != "approved":
        raise ScenarioError("Stage 0 must be approved before Stage 1 runs.")
    if raw.get("hardware_predictive") is not False:
        raise ScenarioError("Stage 1 must remain explicitly non-hardware-predictive.")
    if raw.get("coordinate_system", {}).get("positive_direction") != "upward":
        raise ScenarioError("Stage 1 requires +y upward.")
    if raw.get("equation", {}).get("text") != "m * y_ddot = T(t) - m * g":
        raise ScenarioError("The approved governing equation has changed.")

    common = raw.get("common_parameters", {})
    mass = _measurement(common, "mass", "kg")
    gravity = _measurement(common, "gravity", "m_per_s2")
    initial_position = _measurement(common, "initial_position", "m")
    initial_velocity = _measurement(common, "initial_velocity", "m_per_s")
    duration = _measurement(common, "duration", "s")

    cases: dict[str, ScenarioCase] = {}
    for name, case_data in raw.get("cases", {}).items():
        tension = _measurement(case_data, "tension", "N")
        cases[name] = ScenarioCase(
            name=name,
            tension_n=tension,
            configured_analytic_endpoint=_configured_endpoint(case_data),
        )
    required_cases = {"primary_constant_tension", "equilibrium"}
    if set(cases) != required_cases:
        raise ScenarioError(f"Expected exactly these cases: {sorted(required_cases)}")

    acceptance_raw = raw.get("acceptance", {})
    acceptance: dict[str, float | bool] = {
        "primary_position_error_max": _measurement(
            acceptance_raw, "primary_endpoint_position_abs_error_max", "m"
        ),
        "primary_velocity_error_max": _measurement(
            acceptance_raw,
            "primary_endpoint_velocity_abs_error_max",
            "m_per_s",
        ),
        "equilibrium_position_max": _measurement(
            acceptance_raw, "equilibrium_position_abs_max", "m"
        ),
        "equilibrium_velocity_max": _measurement(
            acceptance_raw, "equilibrium_velocity_abs_max", "m_per_s"
        ),
        "normalized_energy_residual_max": float(
            acceptance_raw["normalized_energy_residual_max"]
        ),
        "step_position_change_max": _measurement(
            acceptance_raw, "step_halving_position_change_max", "m"
        ),
        "step_velocity_change_max": _measurement(
            acceptance_raw, "step_halving_velocity_change_max", "m_per_s"
        ),
        "negative_tension_must_be_rejected": bool(
            acceptance_raw["negative_tension_must_be_rejected"]
        ),
    }

    return Scenario(
        scenario_id=str(raw["scenario_id"]),
        mass_kg=mass,
        gravity_m_per_s2=gravity,
        initial_position_m=initial_position,
        initial_velocity_m_per_s=initial_velocity,
        duration_s=duration,
        cases=cases,
        acceptance=acceptance,
    )


def analytic_state(
    scenario: Scenario, case: ScenarioCase, time_s: float
) -> tuple[float, float, float, float]:
    """Return analytic ``(position, velocity, acceleration, cable_work)``."""

    acceleration = case.tension_n / scenario.mass_kg - scenario.gravity_m_per_s2
    velocity = scenario.initial_velocity_m_per_s + acceleration * time_s
    position = (
        scenario.initial_position_m
        + scenario.initial_velocity_m_per_s * time_s
        + 0.5 * acceleration * time_s * time_s
    )
    cable_work = case.tension_n * (position - scenario.initial_position_m)
    return position, velocity, acceleration, cable_work


def _derivative(
    scenario: Scenario,
    case: ScenarioCase,
    state: tuple[float, float, float],
) -> tuple[float, float, float]:
    _, velocity, _ = state
    acceleration = case.tension_n / scenario.mass_kg - scenario.gravity_m_per_s2
    return velocity, acceleration, case.tension_n * velocity


def _rk4_step(
    scenario: Scenario,
    case: ScenarioCase,
    state: tuple[float, float, float],
    dt_s: float,
) -> tuple[float, float, float]:
    """Advance the state one step with classical fourth-order Runge–Kutta."""

    def add_scaled(
        base: tuple[float, float, float],
        delta: tuple[float, float, float],
        scale: float,
    ) -> tuple[float, float, float]:
        return tuple(base[i] + scale * delta[i] for i in range(3))  # type: ignore[return-value]

    k1 = _derivative(scenario, case, state)
    k2 = _derivative(scenario, case, add_scaled(state, k1, 0.5 * dt_s))
    k3 = _derivative(scenario, case, add_scaled(state, k2, 0.5 * dt_s))
    k4 = _derivative(scenario, case, add_scaled(state, k3, dt_s))
    return tuple(
        state[i] + dt_s * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]) / 6.0
        for i in range(3)
    )  # type: ignore[return-value]


def _sample(
    scenario: Scenario,
    case: ScenarioCase,
    time_s: float,
    state: tuple[float, float, float],
) -> Sample:
    position, velocity, cable_work = state
    analytic_position, analytic_velocity, acceleration, _ = analytic_state(
        scenario, case, time_s
    )
    kinetic = 0.5 * scenario.mass_kg * velocity * velocity
    potential = scenario.mass_kg * scenario.gravity_m_per_s2 * position
    initial_kinetic = (
        0.5 * scenario.mass_kg * scenario.initial_velocity_m_per_s**2
    )
    initial_potential = (
        scenario.mass_kg
        * scenario.gravity_m_per_s2
        * scenario.initial_position_m
    )
    mechanical_change = kinetic + potential - initial_kinetic - initial_potential
    residual = cable_work - mechanical_change
    normalized = abs(residual) / max(1.0, abs(cable_work))
    return Sample(
        time_s=time_s,
        position_m=position,
        analytic_position_m=analytic_position,
        position_error_m=position - analytic_position,
        velocity_m_per_s=velocity,
        analytic_velocity_m_per_s=analytic_velocity,
        velocity_error_m_per_s=velocity - analytic_velocity,
        acceleration_m_per_s2=acceleration,
        tension_n=case.tension_n,
        gravitational_force_n=-scenario.mass_kg * scenario.gravity_m_per_s2,
        kinetic_energy_j=kinetic,
        potential_energy_j=potential,
        mechanical_energy_change_j=mechanical_change,
        cable_work_j=cable_work,
        energy_residual_j=residual,
        normalized_energy_residual=normalized,
    )


def simulate_case(
    scenario: Scenario, case_name: str, dt_s: float = 0.01
) -> SimulationResult:
    """Run one approved case with a fixed step that divides the duration."""

    if case_name not in scenario.cases:
        raise ScenarioError(f"Unknown case: {case_name}")
    if not math.isfinite(dt_s) or dt_s <= 0.0:
        raise ScenarioError("Time step must be finite and positive.")
    steps = round(scenario.duration_s / dt_s)
    if steps <= 0 or not math.isclose(
        steps * dt_s, scenario.duration_s, rel_tol=0.0, abs_tol=1.0e-12
    ):
        raise ScenarioError("Time step must divide the scenario duration exactly.")

    case = scenario.cases[case_name]
    state = (
        scenario.initial_position_m,
        scenario.initial_velocity_m_per_s,
        0.0,
    )
    samples = [_sample(scenario, case, 0.0, state)]
    for index in range(steps):
        state = _rk4_step(scenario, case, state, dt_s)
        time_s = (index + 1) * dt_s
        samples.append(_sample(scenario, case, time_s, state))
    return SimulationResult(
        case_name=case_name,
        dt_s=dt_s,
        steps=steps,
        samples=tuple(samples),
    )


def result_summary(result: SimulationResult) -> dict[str, float | int | str]:
    """Return stable scalar diagnostics for reporting and regression tests."""

    endpoint = result.endpoint
    return {
        "case": result.case_name,
        "dt_s": result.dt_s,
        "steps": result.steps,
        "endpoint_position_m": endpoint.position_m,
        "endpoint_velocity_m_per_s": endpoint.velocity_m_per_s,
        "endpoint_acceleration_m_per_s2": endpoint.acceleration_m_per_s2,
        "endpoint_kinetic_energy_j": endpoint.kinetic_energy_j,
        "endpoint_potential_energy_j": endpoint.potential_energy_j,
        "endpoint_cable_work_j": endpoint.cable_work_j,
        "endpoint_energy_residual_j": endpoint.energy_residual_j,
        "max_abs_position_error_m": max(abs(row.position_error_m) for row in result.samples),
        "max_abs_velocity_error_m_per_s": max(
            abs(row.velocity_error_m_per_s) for row in result.samples
        ),
        "max_normalized_energy_residual": max(
            row.normalized_energy_residual for row in result.samples
        ),
    }


def run_convergence(
    scenario: Scenario,
    case_name: str,
    step_sizes_s: tuple[float, ...] = (0.04, 0.02, 0.01),
) -> list[dict[str, float | int]]:
    """Run a time-step refinement table for one case."""

    if len(step_sizes_s) < 2:
        raise ScenarioError("Convergence requires at least two time steps.")
    if any(
        not math.isclose(
            step_sizes_s[i] / step_sizes_s[i + 1],
            2.0,
            rel_tol=0.0,
            abs_tol=1.0e-12,
        )
        for i in range(len(step_sizes_s) - 1)
    ):
        raise ScenarioError("Convergence steps must halve successively.")

    results = [simulate_case(scenario, case_name, dt) for dt in step_sizes_s]
    rows: list[dict[str, float | int]] = []
    for index, result in enumerate(results):
        endpoint = result.endpoint
        if index == 0:
            position_change = 0.0
            velocity_change = 0.0
        else:
            previous = results[index - 1].endpoint
            position_change = abs(endpoint.position_m - previous.position_m)
            velocity_change = abs(
                endpoint.velocity_m_per_s - previous.velocity_m_per_s
            )
        rows.append(
            {
                "dt_s": result.dt_s,
                "steps": result.steps,
                "endpoint_position_m": endpoint.position_m,
                "endpoint_velocity_m_per_s": endpoint.velocity_m_per_s,
                "position_change_from_coarser_m": position_change,
                "velocity_change_from_coarser_m_per_s": velocity_change,
                "endpoint_energy_residual_j": endpoint.energy_residual_j,
            }
        )
    return rows


def _negative_tension_is_rejected() -> bool:
    try:
        ScenarioCase("invalid", -1.0, {})
    except ScenarioError:
        return True
    return False


def evaluate_acceptance(
    scenario: Scenario,
    primary: SimulationResult,
    equilibrium: SimulationResult,
    convergence: list[dict[str, float | int]],
) -> dict[str, Any]:
    """Evaluate every machine-checkable Stage 1 gate."""

    limits = scenario.acceptance
    primary_summary = result_summary(primary)
    equilibrium_summary = result_summary(equilibrium)
    refined_rows = convergence[1:]
    checks = {
        "primary_position_error": float(
            primary_summary["max_abs_position_error_m"]
        )
        <= float(limits["primary_position_error_max"]),
        "primary_velocity_error": float(
            primary_summary["max_abs_velocity_error_m_per_s"]
        )
        <= float(limits["primary_velocity_error_max"]),
        "equilibrium_position_drift": abs(equilibrium.endpoint.position_m)
        <= float(limits["equilibrium_position_max"]),
        "equilibrium_velocity_drift": abs(equilibrium.endpoint.velocity_m_per_s)
        <= float(limits["equilibrium_velocity_max"]),
        "primary_energy_residual": float(
            primary_summary["max_normalized_energy_residual"]
        )
        <= float(limits["normalized_energy_residual_max"]),
        "equilibrium_energy_residual": float(
            equilibrium_summary["max_normalized_energy_residual"]
        )
        <= float(limits["normalized_energy_residual_max"]),
        "step_halving_position_change": max(
            float(row["position_change_from_coarser_m"]) for row in refined_rows
        )
        <= float(limits["step_position_change_max"]),
        "step_halving_velocity_change": max(
            float(row["velocity_change_from_coarser_m_per_s"])
            for row in refined_rows
        )
        <= float(limits["step_velocity_change_max"]),
        "negative_tension_rejected": _negative_tension_is_rejected(),
    }
    return {"passed": all(checks.values()), "checks": checks}
