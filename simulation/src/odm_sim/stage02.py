"""Stage 2: hand-verifiable 1D ideal winch and gearbox mechanics."""

from __future__ import annotations

from dataclasses import dataclass, replace
import json
import math
from pathlib import Path
from typing import Any, Iterable


class Stage02Error(ValueError):
    """Raised when a Stage 2 input violates the declared model domain."""


@dataclass(frozen=True)
class WinchParameters:
    """All values are SI except ``reference_motor_speed_rpm``."""

    mass_kg: float
    gravity_m_per_s2: float
    initial_position_m: float
    initial_velocity_m_per_s: float
    duration_s: float
    motor_torque_n_m: float
    reference_motor_speed_rpm: float
    gear_ratio: float
    drum_radius_m: float
    gearbox_efficiency: float
    motor_inertia_kg_m2: float
    drum_inertia_kg_m2: float

    def __post_init__(self) -> None:
        values = {
            "mass": self.mass_kg,
            "gravity": self.gravity_m_per_s2,
            "initial position": self.initial_position_m,
            "initial velocity": self.initial_velocity_m_per_s,
            "duration": self.duration_s,
            "motor torque": self.motor_torque_n_m,
            "reference motor speed": self.reference_motor_speed_rpm,
            "gear ratio": self.gear_ratio,
            "drum radius": self.drum_radius_m,
            "gearbox efficiency": self.gearbox_efficiency,
            "motor inertia": self.motor_inertia_kg_m2,
            "drum inertia": self.drum_inertia_kg_m2,
        }
        for name, value in values.items():
            if not math.isfinite(value):
                raise Stage02Error(f"{name} must be finite")
        for name, value in (
            ("mass", self.mass_kg),
            ("gravity", self.gravity_m_per_s2),
            ("duration", self.duration_s),
            ("motor torque", self.motor_torque_n_m),
            ("reference motor speed", self.reference_motor_speed_rpm),
            ("gear ratio", self.gear_ratio),
            ("drum radius", self.drum_radius_m),
        ):
            if value <= 0.0:
                raise Stage02Error(f"{name} must be positive")
        if self.initial_velocity_m_per_s < 0.0:
            raise Stage02Error(
                "initial velocity must be non-negative in the motoring-only model"
            )
        if not 0.0 < self.gearbox_efficiency <= 1.0:
            raise Stage02Error("gearbox efficiency must be in (0, 1]")
        if self.motor_inertia_kg_m2 < 0.0 or self.drum_inertia_kg_m2 < 0.0:
            raise Stage02Error("rotational inertias must be non-negative")

    @property
    def drive_force_n(self) -> float:
        return (
            self.gearbox_efficiency
            * self.gear_ratio
            * self.motor_torque_n_m
            / self.drum_radius_m
        )

    @property
    def reflected_rotating_mass_kg(self) -> float:
        radius_squared = self.drum_radius_m * self.drum_radius_m
        drum_mass = self.drum_inertia_kg_m2 / radius_squared
        motor_mass = (
            self.gearbox_efficiency
            * self.gear_ratio
            * self.gear_ratio
            * self.motor_inertia_kg_m2
            / radius_squared
        )
        return drum_mass + motor_mass

    @property
    def effective_mass_kg(self) -> float:
        return self.mass_kg + self.reflected_rotating_mass_kg

    @property
    def acceleration_m_per_s2(self) -> float:
        return (
            self.drive_force_n - self.mass_kg * self.gravity_m_per_s2
        ) / self.effective_mass_kg

    @property
    def input_generalized_force_n(self) -> float:
        return self.gear_ratio * self.motor_torque_n_m / self.drum_radius_m

    @property
    def motor_angular_acceleration_rad_per_s2(self) -> float:
        return (
            self.gear_ratio
            * self.acceleration_m_per_s2
            / self.drum_radius_m
        )

    @property
    def gearbox_input_torque_n_m(self) -> float:
        return self.motor_torque_n_m - (
            self.motor_inertia_kg_m2
            * self.motor_angular_acceleration_rad_per_s2
        )

    @property
    def gearbox_output_force_n(self) -> float:
        return (
            self.gearbox_efficiency
            * self.gear_ratio
            * self.gearbox_input_torque_n_m
            / self.drum_radius_m
        )


@dataclass(frozen=True)
class Stage02Scenario:
    scenario_id: str
    hardware_predictive: bool
    stage_1_status: str
    power_flow_mode: str
    backdriving_excluded: bool
    parameters: WinchParameters
    sweep_gear_ratios: tuple[float, ...]
    sweep_drum_radii_m: tuple[float, ...]
    sweep_efficiencies: tuple[float, ...]
    sweep_motor_inertias_kg_m2: tuple[float, ...]
    acceptance: dict[str, float | bool]


@dataclass(frozen=True)
class Stage02Sample:
    time_s: float
    position_m: float
    analytic_position_m: float
    position_error_m: float
    velocity_m_per_s: float
    analytic_velocity_m_per_s: float
    velocity_error_m_per_s: float
    acceleration_m_per_s2: float
    line_speed_m_per_s: float
    drum_speed_rad_per_s: float
    motor_speed_rad_per_s: float
    motor_speed_rpm: float
    static_drive_force_n: float
    gearbox_input_torque_n_m: float
    gearbox_output_force_n: float
    payload_line_tension_n: float
    weight_n: float
    payload_kinetic_energy_change_j: float
    motor_rotational_energy_change_j: float
    drum_rotational_energy_change_j: float
    potential_energy_change_j: float
    mechanical_energy_change_j: float
    motor_input_work_j: float
    gearbox_loss_j: float
    net_after_loss_work_j: float
    energy_residual_j: float
    normalized_energy_residual: float
    motor_input_power_w: float
    gearbox_input_power_w: float
    gearbox_output_power_w: float


@dataclass(frozen=True)
class Stage02Result:
    scenario_id: str
    case_name: str
    dt_s: float
    steps: int
    parameters: WinchParameters
    samples: tuple[Stage02Sample, ...]

    @property
    def endpoint(self) -> Stage02Sample:
        return self.samples[-1]


def _measurement(
    data: dict[str, Any], key: str, expected_unit: str
) -> float:
    try:
        item = data[key]
        value = float(item["value"])
        unit = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage02Error(f"invalid measurement for {key!r}") from exc
    if unit != expected_unit:
        raise Stage02Error(
            f"{key!r} must use unit {expected_unit!r}, received {unit!r}"
        )
    return value


def _acceptance_value(data: dict[str, Any], key: str) -> float | bool:
    try:
        raw = data[key]
    except KeyError as exc:
        raise Stage02Error(f"missing acceptance value {key!r}") from exc
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, dict):
        raw = raw.get("value")
    try:
        return float(raw)
    except (TypeError, ValueError) as exc:
        raise Stage02Error(f"invalid acceptance value {key!r}") from exc


def load_stage02_scenario(path: str | Path) -> Stage02Scenario:
    """Load and strictly validate the canonical Stage 2 JSON scenario."""

    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Stage02Error(f"cannot load Stage 2 scenario: {exc}") from exc

    if data.get("schema_version") != 1:
        raise Stage02Error("unsupported Stage 2 schema version")
    if data.get("stage_1_status") != "approved":
        raise Stage02Error("Stage 1 must be approved before Stage 2")
    if data.get("hardware_predictive") is not False:
        raise Stage02Error("Stage 2 must remain explicitly non-hardware-predictive")
    model = data.get("model", {})
    if model.get("power_flow_mode") != "motoring_only":
        raise Stage02Error("Stage 2 supports motoring_only power flow")
    excluded = model.get("excluded", [])
    if "backdriving" not in excluded or "regeneration" not in excluded:
        raise Stage02Error("backdriving and regeneration exclusions must be explicit")

    raw = data["reference_case"]["parameters"]
    parameters = WinchParameters(
        mass_kg=_measurement(raw, "mass", "kg"),
        gravity_m_per_s2=_measurement(raw, "gravity", "m_per_s2"),
        initial_position_m=_measurement(raw, "initial_position", "m"),
        initial_velocity_m_per_s=_measurement(
            raw, "initial_velocity", "m_per_s"
        ),
        duration_s=_measurement(raw, "duration", "s"),
        motor_torque_n_m=_measurement(raw, "motor_torque", "N_m"),
        reference_motor_speed_rpm=_measurement(
            raw, "reference_motor_speed", "rpm"
        ),
        gear_ratio=_measurement(raw, "gear_ratio", "dimensionless"),
        drum_radius_m=_measurement(raw, "drum_radius", "m"),
        gearbox_efficiency=_measurement(
            raw, "gearbox_efficiency", "dimensionless"
        ),
        motor_inertia_kg_m2=_measurement(raw, "motor_inertia", "kg_m2"),
        drum_inertia_kg_m2=_measurement(raw, "drum_inertia", "kg_m2"),
    )

    sweeps = data["sweeps"]
    acceptance_data = data["acceptance"]
    acceptance_keys = (
        "endpoint_position_abs_error_max",
        "endpoint_velocity_abs_error_max",
        "normalized_energy_residual_max",
        "force_speed_relative_error_max",
        "stage_1_reduction_abs_error_max",
        "step_position_change_max",
        "step_velocity_change_max",
        "invalid_parameters_must_be_rejected",
        "backdrive_limitation_must_be_explicit",
        "plot_units_required",
        "user_explanation_and_approval_required",
    )
    return Stage02Scenario(
        scenario_id=str(data["scenario_id"]),
        hardware_predictive=False,
        stage_1_status="approved",
        power_flow_mode="motoring_only",
        backdriving_excluded=True,
        parameters=parameters,
        sweep_gear_ratios=tuple(float(value) for value in sweeps["gear_ratios"]),
        sweep_drum_radii_m=tuple(
            float(value) for value in sweeps["drum_radii_m"]
        ),
        sweep_efficiencies=tuple(
            float(value) for value in sweeps["efficiencies"]
        ),
        sweep_motor_inertias_kg_m2=tuple(
            float(value) for value in sweeps["motor_inertias_kg_m2"]
        ),
        acceptance={
            key: _acceptance_value(acceptance_data, key)
            for key in acceptance_keys
        },
    )


def analytic_state(
    parameters: WinchParameters, time_s: float
) -> tuple[float, float, float]:
    """Return analytic position, velocity, and constant acceleration."""

    acceleration = parameters.acceleration_m_per_s2
    position = (
        parameters.initial_position_m
        + parameters.initial_velocity_m_per_s * time_s
        + 0.5 * acceleration * time_s * time_s
    )
    velocity = parameters.initial_velocity_m_per_s + acceleration * time_s
    return position, velocity, acceleration


def _derivative(
    parameters: WinchParameters, state: tuple[float, float, float, float]
) -> tuple[float, float, float, float]:
    _, velocity, _, _ = state
    motor_speed = parameters.gear_ratio * velocity / parameters.drum_radius_m
    input_power = parameters.motor_torque_n_m * motor_speed
    gearbox_input_power = parameters.gearbox_input_torque_n_m * motor_speed
    return (
        velocity,
        parameters.acceleration_m_per_s2,
        input_power,
        (1.0 - parameters.gearbox_efficiency) * gearbox_input_power,
    )


def _rk4_step(
    parameters: WinchParameters,
    state: tuple[float, float, float, float],
    dt_s: float,
) -> tuple[float, float, float, float]:
    k1 = _derivative(parameters, state)
    state2 = tuple(value + 0.5 * dt_s * slope for value, slope in zip(state, k1))
    k2 = _derivative(parameters, state2)
    state3 = tuple(value + 0.5 * dt_s * slope for value, slope in zip(state, k2))
    k3 = _derivative(parameters, state3)
    state4 = tuple(value + dt_s * slope for value, slope in zip(state, k3))
    k4 = _derivative(parameters, state4)
    return tuple(
        value + dt_s * (a + 2.0 * b + 2.0 * c + d) / 6.0
        for value, a, b, c, d in zip(state, k1, k2, k3, k4)
    )


def _sample(
    parameters: WinchParameters,
    time_s: float,
    state: tuple[float, float, float, float],
) -> Stage02Sample:
    position, velocity, input_work, gearbox_loss = state
    analytic_position, analytic_velocity, acceleration = analytic_state(
        parameters, time_s
    )
    drum_speed = velocity / parameters.drum_radius_m
    initial_drum_speed = (
        parameters.initial_velocity_m_per_s / parameters.drum_radius_m
    )
    motor_speed = parameters.gear_ratio * drum_speed
    initial_motor_speed = parameters.gear_ratio * initial_drum_speed
    payload_ke_change = 0.5 * parameters.mass_kg * (
        velocity * velocity - parameters.initial_velocity_m_per_s**2
    )
    motor_ke_change = 0.5 * parameters.motor_inertia_kg_m2 * (
        motor_speed * motor_speed - initial_motor_speed * initial_motor_speed
    )
    drum_ke_change = 0.5 * parameters.drum_inertia_kg_m2 * (
        drum_speed * drum_speed - initial_drum_speed * initial_drum_speed
    )
    potential_change = parameters.mass_kg * parameters.gravity_m_per_s2 * (
        position - parameters.initial_position_m
    )
    mechanical_change = (
        payload_ke_change
        + motor_ke_change
        + drum_ke_change
        + potential_change
    )
    net_after_loss_work = input_work - gearbox_loss
    residual = net_after_loss_work - mechanical_change
    normalization = max(
        abs(net_after_loss_work), abs(mechanical_change), 1.0e-12
    )
    input_power = parameters.motor_torque_n_m * motor_speed
    gearbox_input_power = parameters.gearbox_input_torque_n_m * motor_speed
    return Stage02Sample(
        time_s=time_s,
        position_m=position,
        analytic_position_m=analytic_position,
        position_error_m=position - analytic_position,
        velocity_m_per_s=velocity,
        analytic_velocity_m_per_s=analytic_velocity,
        velocity_error_m_per_s=velocity - analytic_velocity,
        acceleration_m_per_s2=acceleration,
        line_speed_m_per_s=velocity,
        drum_speed_rad_per_s=drum_speed,
        motor_speed_rad_per_s=motor_speed,
        motor_speed_rpm=motor_speed * 60.0 / (2.0 * math.pi),
        static_drive_force_n=parameters.drive_force_n,
        gearbox_input_torque_n_m=parameters.gearbox_input_torque_n_m,
        gearbox_output_force_n=parameters.gearbox_output_force_n,
        payload_line_tension_n=parameters.mass_kg
        * (parameters.gravity_m_per_s2 + acceleration),
        weight_n=parameters.mass_kg * parameters.gravity_m_per_s2,
        payload_kinetic_energy_change_j=payload_ke_change,
        motor_rotational_energy_change_j=motor_ke_change,
        drum_rotational_energy_change_j=drum_ke_change,
        potential_energy_change_j=potential_change,
        mechanical_energy_change_j=mechanical_change,
        motor_input_work_j=input_work,
        gearbox_loss_j=gearbox_loss,
        net_after_loss_work_j=net_after_loss_work,
        energy_residual_j=residual,
        normalized_energy_residual=abs(residual) / normalization,
        motor_input_power_w=input_power,
        gearbox_input_power_w=gearbox_input_power,
        gearbox_output_power_w=parameters.gearbox_output_force_n * velocity,
    )


def simulate_stage02(
    scenario: Stage02Scenario,
    dt_s: float = 0.01,
    *,
    parameters: WinchParameters | None = None,
    case_name: str = "primary_constant_motor_torque",
) -> Stage02Result:
    """Integrate one taut-line, upward-motoring case with fixed-step RK4."""

    parameters = parameters or scenario.parameters
    if dt_s <= 0.0 or not math.isfinite(dt_s):
        raise Stage02Error("time step must be positive and finite")
    step_count_float = parameters.duration_s / dt_s
    steps = round(step_count_float)
    if not math.isclose(step_count_float, steps, rel_tol=0.0, abs_tol=1.0e-10):
        raise Stage02Error("time step must divide duration")
    if parameters.acceleration_m_per_s2 < 0.0:
        raise Stage02Error(
            "case would reverse or pay out; Stage 2 is motoring-only and excludes backdrive"
        )
    if parameters.gearbox_input_torque_n_m <= 0.0:
        raise Stage02Error(
            "motor acceleration consumes all prescribed torque; no positive gearbox input remains"
        )

    state = (
        parameters.initial_position_m,
        parameters.initial_velocity_m_per_s,
        0.0,
        0.0,
    )
    samples = [_sample(parameters, 0.0, state)]
    for step in range(1, steps + 1):
        state = _rk4_step(parameters, state, dt_s)
        time_s = step * dt_s
        samples.append(_sample(parameters, time_s, state))
    return Stage02Result(
        scenario_id=scenario.scenario_id,
        case_name=case_name,
        dt_s=dt_s,
        steps=steps,
        parameters=parameters,
        samples=tuple(samples),
    )


def force_speed_point(
    parameters: WinchParameters,
    *,
    gear_ratio: float | None = None,
    drum_radius_m: float | None = None,
    efficiency: float | None = None,
) -> dict[str, float]:
    """Return the ideal algebraic actuator point at the reference motor speed."""

    ratio = parameters.gear_ratio if gear_ratio is None else float(gear_ratio)
    radius = parameters.drum_radius_m if drum_radius_m is None else float(drum_radius_m)
    eta = parameters.gearbox_efficiency if efficiency is None else float(efficiency)
    if ratio <= 0.0 or radius <= 0.0 or not 0.0 < eta <= 1.0:
        raise Stage02Error("force-speed inputs require N > 0, r > 0, eta in (0, 1]")
    motor_speed_rad_per_s = parameters.reference_motor_speed_rpm * 2.0 * math.pi / 60.0
    line_speed = radius * motor_speed_rad_per_s / ratio
    drive_force = eta * ratio * parameters.motor_torque_n_m / radius
    input_power = parameters.motor_torque_n_m * motor_speed_rad_per_s
    output_power = drive_force * line_speed
    return {
        "gear_ratio": ratio,
        "drum_radius_m": radius,
        "efficiency": eta,
        "motor_torque_n_m": parameters.motor_torque_n_m,
        "motor_speed_rpm": parameters.reference_motor_speed_rpm,
        "drive_force_n": drive_force,
        "line_speed_m_per_s": line_speed,
        "input_power_w": input_power,
        "output_power_w": output_power,
        "declared_loss_power_w": (1.0 - eta) * input_power,
        "power_residual_w": eta * input_power - output_power,
        "relative_power_residual": abs(eta * input_power - output_power)
        / max(abs(eta * input_power), abs(output_power), 1.0e-12),
    }


def force_speed_sweep(scenario: Stage02Scenario) -> list[dict[str, float]]:
    return [
        force_speed_point(
            scenario.parameters,
            gear_ratio=ratio,
            drum_radius_m=radius,
            efficiency=efficiency,
        )
        for efficiency in scenario.sweep_efficiencies
        for radius in scenario.sweep_drum_radii_m
        for ratio in scenario.sweep_gear_ratios
    ]


def inertia_sweep(scenario: Stage02Scenario) -> list[dict[str, float]]:
    rows: list[dict[str, float]] = []
    for motor_inertia in scenario.sweep_motor_inertias_kg_m2:
        parameters = replace(
            scenario.parameters, motor_inertia_kg_m2=motor_inertia
        )
        rows.append(
            {
                "motor_inertia_kg_m2": motor_inertia,
                "drum_inertia_kg_m2": parameters.drum_inertia_kg_m2,
                "gear_ratio": parameters.gear_ratio,
                "drum_radius_m": parameters.drum_radius_m,
                "drive_force_n": parameters.drive_force_n,
                "reflected_rotating_mass_kg": parameters.reflected_rotating_mass_kg,
                "effective_mass_kg": parameters.effective_mass_kg,
                "acceleration_m_per_s2": parameters.acceleration_m_per_s2,
            }
        )
    return rows


def run_stage02_convergence(
    scenario: Stage02Scenario,
    step_sizes_s: Iterable[float] = (0.04, 0.02, 0.01),
) -> list[dict[str, float | int]]:
    sizes = tuple(float(value) for value in step_sizes_s)
    if len(sizes) < 2:
        raise Stage02Error("convergence requires at least two time steps")
    results = [simulate_stage02(scenario, dt_s=value) for value in sizes]
    rows: list[dict[str, float | int]] = []
    for index, result in enumerate(results):
        previous = results[index - 1].endpoint if index else None
        rows.append(
            {
                "dt_s": result.dt_s,
                "steps": result.steps,
                "endpoint_position_m": result.endpoint.position_m,
                "endpoint_velocity_m_per_s": result.endpoint.velocity_m_per_s,
                "position_change_from_coarser_m": 0.0
                if previous is None
                else abs(result.endpoint.position_m - previous.position_m),
                "velocity_change_from_coarser_m_per_s": 0.0
                if previous is None
                else abs(result.endpoint.velocity_m_per_s - previous.velocity_m_per_s),
                "endpoint_energy_residual_j": result.endpoint.energy_residual_j,
            }
        )
    return rows


def result_summary(result: Stage02Result) -> dict[str, float | int | str]:
    endpoint = result.endpoint
    p = result.parameters
    return {
        "case_name": result.case_name,
        "dt_s": result.dt_s,
        "steps": result.steps,
        "static_drive_force_n": p.drive_force_n,
        "gearbox_output_force_n": endpoint.gearbox_output_force_n,
        "gearbox_input_torque_n_m": endpoint.gearbox_input_torque_n_m,
        "payload_line_tension_n": endpoint.payload_line_tension_n,
        "reflected_rotating_mass_kg": p.reflected_rotating_mass_kg,
        "effective_mass_kg": p.effective_mass_kg,
        "endpoint_position_m": endpoint.position_m,
        "endpoint_velocity_m_per_s": endpoint.velocity_m_per_s,
        "endpoint_acceleration_m_per_s2": endpoint.acceleration_m_per_s2,
        "endpoint_motor_speed_rpm": endpoint.motor_speed_rpm,
        "endpoint_motor_input_work_j": endpoint.motor_input_work_j,
        "endpoint_gearbox_loss_j": endpoint.gearbox_loss_j,
        "endpoint_mechanical_energy_change_j": endpoint.mechanical_energy_change_j,
        "endpoint_energy_residual_j": endpoint.energy_residual_j,
        "max_abs_position_error_m": max(
            abs(row.position_error_m) for row in result.samples
        ),
        "max_abs_velocity_error_m_per_s": max(
            abs(row.velocity_error_m_per_s) for row in result.samples
        ),
        "max_normalized_energy_residual": max(
            row.normalized_energy_residual for row in result.samples
        ),
    }


def stage01_reduction(scenario: Stage02Scenario) -> dict[str, float]:
    """Set eta=1 and both inertias to zero so Stage 2 reduces to Stage 1."""

    ratio = 3.0
    radius = 0.025
    target_tension_n = 120.0
    parameters = replace(
        scenario.parameters,
        gear_ratio=ratio,
        drum_radius_m=radius,
        gearbox_efficiency=1.0,
        motor_torque_n_m=target_tension_n * radius / ratio,
        motor_inertia_kg_m2=0.0,
        drum_inertia_kg_m2=0.0,
    )
    result = simulate_stage02(
        scenario, parameters=parameters, case_name="stage_1_reduction"
    )
    expected_acceleration = 2.19335
    expected_velocity = 4.38670
    expected_position = 4.38670
    return {
        "drive_force_n": parameters.drive_force_n,
        "acceleration_m_per_s2": result.endpoint.acceleration_m_per_s2,
        "velocity_m_per_s": result.endpoint.velocity_m_per_s,
        "position_m": result.endpoint.position_m,
        "acceleration_abs_error_m_per_s2": abs(
            result.endpoint.acceleration_m_per_s2 - expected_acceleration
        ),
        "velocity_abs_error_m_per_s": abs(
            result.endpoint.velocity_m_per_s - expected_velocity
        ),
        "position_abs_error_m": abs(result.endpoint.position_m - expected_position),
    }


def _invalid_parameters_rejected(parameters: WinchParameters) -> bool:
    cases = (
        {"gear_ratio": 0.0},
        {"drum_radius_m": 0.0},
        {"gearbox_efficiency": 0.0},
        {"gearbox_efficiency": 1.01},
        {"motor_inertia_kg_m2": -1.0e-6},
        {"drum_inertia_kg_m2": -1.0e-6},
    )
    for changes in cases:
        try:
            replace(parameters, **changes)
        except Stage02Error:
            continue
        return False
    return True


def evaluate_stage02_acceptance(
    scenario: Stage02Scenario,
    result: Stage02Result,
    force_speed_rows: list[dict[str, float]],
    convergence: list[dict[str, float | int]],
) -> dict[str, Any]:
    """Evaluate all machine-checkable parts of the Stage 2 gate."""

    limits = scenario.acceptance
    summary = result_summary(result)
    reduction = stage01_reduction(scenario)
    refined = convergence[1:]
    unity_parameters = replace(scenario.parameters, gearbox_efficiency=1.0)
    unity_result = simulate_stage02(
        scenario, parameters=unity_parameters, case_name="unity_efficiency"
    )
    zero_loss_error = abs(
        unity_result.endpoint.motor_input_work_j
        - unity_result.endpoint.mechanical_energy_change_j
    )
    gearbox_power_residuals = [
        abs(
            row.gearbox_output_power_w
            - scenario.parameters.gearbox_efficiency
            * row.gearbox_input_power_w
        )
        / max(
            abs(row.gearbox_output_power_w),
            abs(
                scenario.parameters.gearbox_efficiency
                * row.gearbox_input_power_w
            ),
            1.0e-12,
        )
        for row in result.samples
    ]
    motor_power_split_residuals = []
    for row in result.samples:
        rotor_energy_rate = (
            scenario.parameters.motor_inertia_kg_m2
            * row.motor_speed_rad_per_s
            * scenario.parameters.motor_angular_acceleration_rad_per_s2
        )
        residual = row.motor_input_power_w - row.gearbox_input_power_w - rotor_energy_rate
        motor_power_split_residuals.append(
            abs(residual)
            / max(
                abs(row.motor_input_power_w),
                abs(row.gearbox_input_power_w + rotor_energy_rate),
                1.0e-12,
            )
        )
    checks = {
        "analytic_position": float(summary["max_abs_position_error_m"])
        <= float(limits["endpoint_position_abs_error_max"]),
        "analytic_velocity": float(summary["max_abs_velocity_error_m_per_s"])
        <= float(limits["endpoint_velocity_abs_error_max"]),
        "energy_balance": float(summary["max_normalized_energy_residual"])
        <= float(limits["normalized_energy_residual_max"]),
        "force_speed_power_identity": max(
            row["relative_power_residual"] for row in force_speed_rows
        )
        <= float(limits["force_speed_relative_error_max"]),
        "stage_1_zero_loss_zero_inertia_reduction": max(
            reduction["acceleration_abs_error_m_per_s2"],
            reduction["velocity_abs_error_m_per_s"],
            reduction["position_abs_error_m"],
        )
        <= float(limits["stage_1_reduction_abs_error_max"]),
        "unity_efficiency_has_zero_declared_loss": abs(
            unity_result.endpoint.gearbox_loss_j
        )
        <= 1.0e-12,
        "unity_efficiency_input_equals_mechanical_energy": zero_loss_error
        <= 1.0e-10,
        "step_halving_position_change": max(
            float(row["position_change_from_coarser_m"]) for row in refined
        )
        <= float(limits["step_position_change_max"]),
        "step_halving_velocity_change": max(
            float(row["velocity_change_from_coarser_m_per_s"]) for row in refined
        )
        <= float(limits["step_velocity_change_max"]),
        "invalid_parameters_rejected": _invalid_parameters_rejected(
            scenario.parameters
        ),
        "payload_force_balance": abs(
            result.endpoint.payload_line_tension_n
            - scenario.parameters.mass_kg
            * (
                scenario.parameters.gravity_m_per_s2
                + result.endpoint.acceleration_m_per_s2
            )
        )
        <= 1.0e-12,
        "drum_force_balance": abs(
            result.endpoint.gearbox_output_force_n
            - result.endpoint.payload_line_tension_n
            - scenario.parameters.drum_inertia_kg_m2
            * result.endpoint.acceleration_m_per_s2
            / (scenario.parameters.drum_radius_m**2)
        )
        <= 1.0e-12,
        "motor_power_splits_into_rotor_and_gearbox": max(
            motor_power_split_residuals
        )
        <= 1.0e-12,
        "gearbox_output_power_equals_efficiency_times_input": max(
            gearbox_power_residuals
        )
        <= 1.0e-12,
        "backdrive_limitation_explicit": scenario.backdriving_excluded
        and scenario.power_flow_mode == "motoring_only",
    }
    return {
        "passed": all(checks.values()),
        "checks": checks,
        "stage_1_reduction": reduction,
        "unity_efficiency_input_energy_error_j": zero_loss_error,
    }
