"""Stage 3: averaged 1D motor, inverter, battery, and winch model."""

from __future__ import annotations

from dataclasses import dataclass, replace
import json
import math
from pathlib import Path
from typing import Any, Iterable


class Stage03Error(ValueError):
    """Raised when a Stage 3 input or state leaves the declared model domain."""


@dataclass(frozen=True)
class Mechanics:
    mass_kg: float
    gravity_m_per_s2: float
    gear_ratio: float
    drum_radius_m: float
    gearbox_efficiency: float
    motor_inertia_kg_m2: float
    drum_inertia_kg_m2: float
    initial_position_m: float
    initial_velocity_m_per_s: float

    def __post_init__(self) -> None:
        positive = {
            "mass": self.mass_kg,
            "gravity": self.gravity_m_per_s2,
            "gear ratio": self.gear_ratio,
            "drum radius": self.drum_radius_m,
        }
        for name, value in positive.items():
            if not math.isfinite(value) or value <= 0.0:
                raise Stage03Error(f"{name} must be positive and finite")
        if not 0.0 < self.gearbox_efficiency <= 1.0:
            raise Stage03Error("gearbox efficiency must be in (0, 1]")
        if self.motor_inertia_kg_m2 < 0.0 or self.drum_inertia_kg_m2 < 0.0:
            raise Stage03Error("rotational inertias must be non-negative")

    @property
    def effective_mass_kg(self) -> float:
        r2 = self.drum_radius_m**2
        return (
            self.mass_kg
            + self.drum_inertia_kg_m2 / r2
            + self.gearbox_efficiency
            * self.gear_ratio**2
            * self.motor_inertia_kg_m2
            / r2
        )

    def acceleration_for_motor_torque(self, motor_torque_n_m: float) -> float:
        static_force = (
            self.gearbox_efficiency
            * self.gear_ratio
            * motor_torque_n_m
            / self.drum_radius_m
        )
        return (
            static_force - self.mass_kg * self.gravity_m_per_s2
        ) / self.effective_mass_kg


@dataclass(frozen=True)
class Motor:
    curve_test_voltage_v: float
    no_load_speed_rpm: float
    no_load_current_a: float
    stall_extrapolation_current_a: float
    published_phase_resistance_ohm: float
    torque_constant_n_m_per_a: float
    equivalent_resistance_ohm: float
    back_emf_constant_v_s_per_rad: float
    inductance_h: float
    current_loop_time_constant_s: float
    current_limit_a: float
    curve_validation_points: dict[str, dict[str, float | bool]]

    def __post_init__(self) -> None:
        for name, value in (
            ("curve voltage", self.curve_test_voltage_v),
            ("no-load speed", self.no_load_speed_rpm),
            ("no-load current", self.no_load_current_a),
            ("stall current", self.stall_extrapolation_current_a),
            ("published phase resistance", self.published_phase_resistance_ohm),
            ("torque constant", self.torque_constant_n_m_per_a),
            ("equivalent resistance", self.equivalent_resistance_ohm),
            ("back-EMF constant", self.back_emf_constant_v_s_per_rad),
            ("inductance", self.inductance_h),
            ("current-loop time constant", self.current_loop_time_constant_s),
            ("motor current limit", self.current_limit_a),
        ):
            if not math.isfinite(value) or value <= 0.0:
                raise Stage03Error(f"{name} must be positive and finite")

    def torque_from_current(self, current_a: float) -> float:
        return self.torque_constant_n_m_per_a * max(
            current_a - self.no_load_current_a, 0.0
        )

    def current_for_torque(self, torque_n_m: float) -> float:
        if torque_n_m < 0.0:
            raise Stage03Error("Stage 3 does not accept negative torque commands")
        return self.no_load_current_a + torque_n_m / self.torque_constant_n_m_per_a


@dataclass(frozen=True)
class ESC:
    identity_resolved: bool
    current_limit_a: float
    min_bus_voltage_v: float
    max_bus_voltage_v: float
    erpm_limit: float
    efficiency: float
    idle_power_w: float
    modulation_utilization: float

    def __post_init__(self) -> None:
        if self.current_limit_a <= 0.0:
            raise Stage03Error("ESC current limit must be positive")
        if not 0.0 < self.min_bus_voltage_v < self.max_bus_voltage_v:
            raise Stage03Error("ESC voltage range is invalid")
        if not 0.0 < self.efficiency <= 1.0:
            raise Stage03Error("ESC efficiency must be in (0, 1]")
        if not 0.0 < self.modulation_utilization <= 1.0:
            raise Stage03Error("modulation utilization must be in (0, 1]")
        if self.idle_power_w < 0.0:
            raise Stage03Error("ESC idle power must be non-negative")


@dataclass(frozen=True)
class Battery:
    series_cells: int
    capacity_a_h: float
    initial_soc: float
    empty_ocv_v: float
    full_ocv_v: float
    internal_resistance_ohm: float
    current_limit_a: float

    def __post_init__(self) -> None:
        if self.series_cells <= 0:
            raise Stage03Error("battery series cell count must be positive")
        if self.capacity_a_h <= 0.0:
            raise Stage03Error("battery capacity must be positive")
        if not 0.0 < self.initial_soc <= 1.0:
            raise Stage03Error("initial state of charge must be in (0, 1]")
        if not 0.0 < self.empty_ocv_v < self.full_ocv_v:
            raise Stage03Error("battery OCV endpoints are invalid")
        if self.internal_resistance_ohm < 0.0:
            raise Stage03Error("battery resistance must be non-negative")
        if self.current_limit_a <= 0.0:
            raise Stage03Error("battery current limit must be positive")

    def ocv(self, soc: float) -> float:
        bounded_soc = min(max(soc, 0.0), 1.0)
        return self.empty_ocv_v + (
            self.full_ocv_v - self.empty_ocv_v
        ) * bounded_soc


@dataclass(frozen=True)
class Stage03Case:
    name: str
    commanded_motor_torque_n_m: float
    duration_s: float
    initial_current_mode: str

    def __post_init__(self) -> None:
        if self.commanded_motor_torque_n_m < 0.0:
            raise Stage03Error("commanded torque must be non-negative")
        if self.duration_s <= 0.0:
            raise Stage03Error("case duration must be positive")
        if self.initial_current_mode != "static_hold_current":
            raise Stage03Error("unsupported initial current mode")


@dataclass(frozen=True)
class Stage03Scenario:
    scenario_id: str
    hardware_predictive: bool
    stage_2_status: str
    mechanics: Mechanics
    motor: Motor
    esc: ESC
    battery: Battery
    cases: dict[str, Stage03Case]
    acceptance: dict[str, float | bool]
    pole_pairs_known: bool = False


@dataclass(frozen=True)
class OperatingPoint:
    current_target_a: float
    current_target_after_limit_a: float
    current_derivative_a_per_s: float
    motor_torque_n_m: float
    motor_speed_rad_per_s: float
    motor_speed_rpm: float
    back_emf_v: float
    desired_motor_voltage_v: float
    applied_motor_voltage_v: float
    motor_terminal_power_w: float
    bus_ocv_v: float
    bus_voltage_v: float
    battery_current_a: float
    battery_chemical_power_w: float
    battery_internal_loss_w: float
    dc_bus_power_w: float
    esc_loss_w: float
    magnetic_energy_rate_w: float
    motor_internal_loss_w: float
    acceleration_m_per_s2: float
    motor_angular_acceleration_rad_per_s2: float
    gearbox_input_torque_n_m: float
    gearbox_loss_w: float
    static_drive_force_n: float
    gearbox_output_force_n: float
    payload_line_tension_n: float
    current_limited: bool
    voltage_limited: bool
    battery_current_limited: bool


@dataclass(frozen=True)
class Stage03Sample:
    time_s: float
    position_m: float
    velocity_m_per_s: float
    acceleration_m_per_s2: float
    motor_current_a: float
    current_target_a: float
    current_derivative_a_per_s: float
    motor_torque_n_m: float
    motor_speed_rpm: float
    back_emf_v: float
    desired_motor_voltage_v: float
    applied_motor_voltage_v: float
    battery_ocv_v: float
    bus_voltage_v: float
    battery_current_a: float
    battery_soc: float
    static_drive_force_n: float
    gearbox_output_force_n: float
    payload_line_tension_n: float
    battery_chemical_power_w: float
    battery_internal_loss_w: float
    esc_loss_w: float
    motor_internal_loss_w: float
    gearbox_loss_w: float
    payload_kinetic_energy_change_j: float
    motor_rotational_energy_change_j: float
    drum_rotational_energy_change_j: float
    potential_energy_change_j: float
    magnetic_energy_change_j: float
    total_stored_energy_change_j: float
    battery_chemical_energy_j: float
    battery_internal_loss_j: float
    esc_loss_j: float
    motor_internal_loss_j: float
    gearbox_loss_j: float
    energy_residual_j: float
    normalized_energy_residual: float
    current_limited: bool
    voltage_limited: bool
    battery_current_limited: bool


@dataclass(frozen=True)
class Stage03Result:
    scenario_id: str
    case_name: str
    dt_s: float
    steps: int
    initial_current_a: float
    samples: tuple[Stage03Sample, ...]

    @property
    def endpoint(self) -> Stage03Sample:
        return self.samples[-1]


def _measurement(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value = float(item["value"])
        actual_unit = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage03Error(f"invalid measurement for {key!r}") from exc
    if actual_unit != unit:
        raise Stage03Error(f"{key!r} must use {unit!r}, received {actual_unit!r}")
    return value


def _range_measurement(
    data: dict[str, Any], key: str, unit: str
) -> tuple[float, float]:
    try:
        item = data[key]
        values = tuple(float(value) for value in item["value"])
        actual_unit = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage03Error(f"invalid range measurement for {key!r}") from exc
    if len(values) != 2 or actual_unit != unit:
        raise Stage03Error(f"{key!r} must be a two-value {unit!r} range")
    return values[0], values[1]


def _acceptance_value(data: dict[str, Any], key: str) -> float | bool:
    try:
        raw = data[key]
    except KeyError as exc:
        raise Stage03Error(f"missing acceptance value {key!r}") from exc
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, dict):
        raw = raw.get("value")
    try:
        return float(raw)
    except (TypeError, ValueError) as exc:
        raise Stage03Error(f"invalid acceptance value {key!r}") from exc


def load_stage03_scenario(path: str | Path) -> Stage03Scenario:
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Stage03Error(f"cannot load Stage 3 scenario: {exc}") from exc
    if data.get("schema_version") != 1:
        raise Stage03Error("unsupported Stage 3 schema version")
    if data.get("stage_2_status") != "approved":
        raise Stage03Error("Stage 2 must be approved before Stage 3")
    if data.get("hardware_predictive") is not False:
        raise Stage03Error("Stage 3 must remain non-hardware-predictive")

    raw_mechanics = data["mechanics"]
    mechanics = Mechanics(
        mass_kg=_measurement(raw_mechanics, "mass", "kg"),
        gravity_m_per_s2=_measurement(raw_mechanics, "gravity", "m_per_s2"),
        gear_ratio=_measurement(raw_mechanics, "gear_ratio", "dimensionless"),
        drum_radius_m=_measurement(raw_mechanics, "drum_radius", "m"),
        gearbox_efficiency=_measurement(
            raw_mechanics, "gearbox_efficiency", "dimensionless"
        ),
        motor_inertia_kg_m2=_measurement(
            raw_mechanics, "motor_inertia", "kg_m2"
        ),
        drum_inertia_kg_m2=_measurement(
            raw_mechanics, "drum_inertia", "kg_m2"
        ),
        initial_position_m=_measurement(raw_mechanics, "initial_position", "m"),
        initial_velocity_m_per_s=_measurement(
            raw_mechanics, "initial_velocity", "m_per_s"
        ),
    )

    raw_motor = data["motor"]
    motor = Motor(
        curve_test_voltage_v=_measurement(
            raw_motor, "curve_test_voltage", "V"
        ),
        no_load_speed_rpm=_measurement(raw_motor, "no_load_speed", "rpm"),
        no_load_current_a=_measurement(raw_motor, "no_load_current", "A"),
        stall_extrapolation_current_a=_measurement(
            raw_motor, "stall_extrapolation_current", "A"
        ),
        published_phase_resistance_ohm=_measurement(
            raw_motor, "published_phase_resistance", "ohm"
        ),
        torque_constant_n_m_per_a=_measurement(
            raw_motor, "published_torque_constant", "N_m_per_A"
        ),
        equivalent_resistance_ohm=_measurement(
            raw_motor, "equivalent_resistance", "ohm"
        ),
        back_emf_constant_v_s_per_rad=_measurement(
            raw_motor, "equivalent_back_emf_constant", "V_s_per_rad"
        ),
        inductance_h=_measurement(raw_motor, "inductance", "H"),
        current_loop_time_constant_s=_measurement(
            raw_motor, "current_loop_time_constant", "s"
        ),
        current_limit_a=_measurement(
            raw_motor, "operating_current_limit", "A"
        ),
        curve_validation_points={
            name: {key: value for key, value in point.items()}
            for name, point in raw_motor["curve_validation_points"].items()
        },
    )

    raw_esc = data["esc"]
    min_bus_v, max_bus_v = _range_measurement(
        raw_esc, "bus_voltage_range", "V"
    )
    esc = ESC(
        identity_resolved=bool(raw_esc["identity_resolved"]),
        current_limit_a=_measurement(
            raw_esc, "continuous_motor_current_limit", "A"
        ),
        min_bus_voltage_v=min_bus_v,
        max_bus_voltage_v=max_bus_v,
        erpm_limit=_measurement(raw_esc, "erpm_limit", "electrical_rpm"),
        efficiency=_measurement(raw_esc, "inverter_efficiency", "dimensionless"),
        idle_power_w=_measurement(raw_esc, "idle_power", "W"),
        modulation_utilization=_measurement(
            raw_esc, "modulation_utilization", "dimensionless"
        ),
    )

    raw_battery = data["candidate_battery"]
    battery = Battery(
        series_cells=int(_measurement(raw_battery, "series_cells", "count")),
        capacity_a_h=_measurement(raw_battery, "capacity", "A_h"),
        initial_soc=_measurement(
            raw_battery, "initial_state_of_charge", "ratio"
        ),
        empty_ocv_v=_measurement(
            raw_battery, "empty_open_circuit_voltage", "V"
        ),
        full_ocv_v=_measurement(
            raw_battery, "full_open_circuit_voltage", "V"
        ),
        internal_resistance_ohm=_measurement(
            raw_battery, "internal_resistance", "ohm"
        ),
        current_limit_a=_measurement(
            raw_battery, "discharge_current_limit", "A"
        ),
    )

    cases = {
        name: Stage03Case(
            name=name,
            commanded_motor_torque_n_m=_measurement(
                raw_case, "commanded_motor_torque", "N_m"
            ),
            duration_s=_measurement(raw_case, "duration", "s"),
            initial_current_mode=str(raw_case["initial_current"]),
        )
        for name, raw_case in data["cases"].items()
    }
    acceptance_keys = (
        "curve_torque_relative_error_max",
        "curve_output_power_relative_error_max",
        "curve_efficiency_abs_error_max",
        "stage_2_steady_acceleration_abs_error_max",
        "normalized_energy_residual_max",
        "step_position_change_max",
        "step_velocity_change_max",
        "all_limits_must_be_visible",
        "invalid_parameters_must_be_rejected",
        "hardware_identity_and_battery_data_required_for_hardware_gate",
        "user_explanation_and_approval_required",
    )
    return Stage03Scenario(
        scenario_id=str(data["scenario_id"]),
        hardware_predictive=False,
        stage_2_status="approved",
        mechanics=mechanics,
        motor=motor,
        esc=esc,
        battery=battery,
        cases=cases,
        acceptance={
            key: _acceptance_value(data["acceptance"], key)
            for key in acceptance_keys
        },
        pole_pairs_known=False,
    )


def static_hold_current_a(scenario: Stage03Scenario) -> float:
    m = scenario.mechanics
    hold_torque = (
        m.mass_kg
        * m.gravity_m_per_s2
        * m.drum_radius_m
        / (m.gearbox_efficiency * m.gear_ratio)
    )
    return scenario.motor.current_for_torque(hold_torque)


def _battery_current_for_power(
    battery: Battery, ocv_v: float, terminal_power_w: float
) -> tuple[float, bool]:
    power = max(terminal_power_w, 0.0)
    if battery.internal_resistance_ohm == 0.0:
        current = power / ocv_v
        return min(current, battery.current_limit_a), current > battery.current_limit_a
    resistance = battery.internal_resistance_ohm
    current_at_max_power = ocv_v / (2.0 * resistance)
    capped_current = min(battery.current_limit_a, current_at_max_power)
    max_power = (ocv_v - resistance * capped_current) * capped_current
    limited = power > max_power
    requested_power = min(power, max_power)
    discriminant = max(ocv_v * ocv_v - 4.0 * resistance * requested_power, 0.0)
    current = (ocv_v - math.sqrt(discriminant)) / (2.0 * resistance)
    return min(current, capped_current), limited


def operating_point(
    scenario: Stage03Scenario,
    case: Stage03Case,
    velocity_m_per_s: float,
    current_a: float,
    soc: float,
) -> OperatingPoint:
    m = scenario.mechanics
    motor = scenario.motor
    esc = scenario.esc
    battery = scenario.battery
    if velocity_m_per_s < -1.0e-10:
        raise Stage03Error("Stage 3 does not support payout or negative motor speed")
    if current_a < -1.0e-9:
        raise Stage03Error("motor current became negative")
    if not 0.0 <= soc <= 1.0:
        raise Stage03Error("battery state of charge left [0, 1]")

    motor_speed = m.gear_ratio * max(velocity_m_per_s, 0.0) / m.drum_radius_m
    target_current = motor.current_for_torque(case.commanded_motor_torque_n_m)
    current_ceiling = min(motor.current_limit_a, esc.current_limit_a)
    limited_target = min(target_current, current_ceiling)
    desired_di = (
        limited_target - current_a
    ) / motor.current_loop_time_constant_s
    back_emf = motor.back_emf_constant_v_s_per_rad * motor_speed
    desired_voltage = (
        back_emf
        + motor.equivalent_resistance_ohm * current_a
        + motor.inductance_h * desired_di
    )
    ocv = battery.ocv(soc)

    battery_current = 0.0
    battery_limited = False
    applied_voltage = 0.0
    bus_voltage = ocv
    for _ in range(60):
        bus_voltage = ocv - battery.internal_resistance_ohm * battery_current
        voltage_ceiling = max(esc.modulation_utilization * bus_voltage, 0.0)
        current_at_power_limit = min(
            battery.current_limit_a,
            ocv / max(2.0 * battery.internal_resistance_ohm, 1.0e-30),
        )
        pack_power_limit = (
            ocv - battery.internal_resistance_ohm * current_at_power_limit
        ) * current_at_power_limit
        motor_power_limit = max(
            (pack_power_limit - esc.idle_power_w) * esc.efficiency, 0.0
        )
        power_voltage_ceiling = (
            motor_power_limit / current_a if current_a > 1.0e-12 else voltage_ceiling
        )
        applied_voltage = min(
            max(desired_voltage, 0.0), voltage_ceiling, power_voltage_ceiling
        )
        motor_power = max(applied_voltage * current_a, 0.0)
        dc_power = motor_power / esc.efficiency + esc.idle_power_w
        next_battery_current, limited = _battery_current_for_power(
            battery, ocv, dc_power
        )
        battery_limited = battery_limited or limited
        if abs(next_battery_current - battery_current) <= 1.0e-12:
            battery_current = next_battery_current
            break
        battery_current = next_battery_current

    bus_voltage = ocv - battery.internal_resistance_ohm * battery_current
    voltage_ceiling = max(esc.modulation_utilization * bus_voltage, 0.0)
    actual_di = (
        applied_voltage
        - back_emf
        - motor.equivalent_resistance_ohm * current_a
    ) / motor.inductance_h
    motor_torque = motor.torque_from_current(current_a)
    acceleration = m.acceleration_for_motor_torque(motor_torque)
    motor_alpha = m.gear_ratio * acceleration / m.drum_radius_m
    gearbox_input_torque = motor_torque - m.motor_inertia_kg_m2 * motor_alpha
    if gearbox_input_torque < -1.0e-9:
        raise Stage03Error("gearbox input torque reversed outside Stage 3 domain")
    gearbox_input_power = max(gearbox_input_torque * motor_speed, 0.0)
    gearbox_loss = (1.0 - m.gearbox_efficiency) * gearbox_input_power
    static_drive_force = (
        m.gearbox_efficiency
        * m.gear_ratio
        * motor_torque
        / m.drum_radius_m
    )
    gearbox_output_force = (
        m.gearbox_efficiency
        * m.gear_ratio
        * gearbox_input_torque
        / m.drum_radius_m
    )
    payload_tension = m.mass_kg * (m.gravity_m_per_s2 + acceleration)

    motor_terminal_power = max(applied_voltage * current_a, 0.0)
    dc_bus_power = motor_terminal_power / esc.efficiency + esc.idle_power_w
    battery_chemical_power = ocv * battery_current
    battery_loss = battery.internal_resistance_ohm * battery_current**2
    esc_loss = max(dc_bus_power - motor_terminal_power, 0.0)
    magnetic_rate = motor.inductance_h * current_a * actual_di
    motor_loss = (
        motor_terminal_power
        - motor_torque * motor_speed
        - magnetic_rate
    )
    if motor_loss < -1.0e-7:
        raise Stage03Error("equivalent motor loss became negative")

    return OperatingPoint(
        current_target_a=target_current,
        current_target_after_limit_a=limited_target,
        current_derivative_a_per_s=actual_di,
        motor_torque_n_m=motor_torque,
        motor_speed_rad_per_s=motor_speed,
        motor_speed_rpm=motor_speed * 60.0 / (2.0 * math.pi),
        back_emf_v=back_emf,
        desired_motor_voltage_v=desired_voltage,
        applied_motor_voltage_v=applied_voltage,
        motor_terminal_power_w=motor_terminal_power,
        bus_ocv_v=ocv,
        bus_voltage_v=bus_voltage,
        battery_current_a=battery_current,
        battery_chemical_power_w=battery_chemical_power,
        battery_internal_loss_w=battery_loss,
        dc_bus_power_w=dc_bus_power,
        esc_loss_w=esc_loss,
        magnetic_energy_rate_w=magnetic_rate,
        motor_internal_loss_w=max(motor_loss, 0.0),
        acceleration_m_per_s2=acceleration,
        motor_angular_acceleration_rad_per_s2=motor_alpha,
        gearbox_input_torque_n_m=max(gearbox_input_torque, 0.0),
        gearbox_loss_w=gearbox_loss,
        static_drive_force_n=static_drive_force,
        gearbox_output_force_n=gearbox_output_force,
        payload_line_tension_n=payload_tension,
        current_limited=target_current > current_ceiling + 1.0e-9,
        voltage_limited=desired_voltage > voltage_ceiling + 1.0e-8,
        battery_current_limited=battery_limited
        or battery_current >= battery.current_limit_a - 1.0e-8,
    )


State = tuple[float, float, float, float, float, float, float, float, float]


def _derivative(
    scenario: Stage03Scenario, case: Stage03Case, state: State
) -> State:
    _, velocity, current, soc, _, _, _, _, _ = state
    point = operating_point(scenario, case, velocity, current, soc)
    return (
        velocity,
        point.acceleration_m_per_s2,
        point.current_derivative_a_per_s,
        -point.battery_current_a / (scenario.battery.capacity_a_h * 3600.0),
        point.battery_chemical_power_w,
        point.battery_internal_loss_w,
        point.esc_loss_w,
        point.motor_internal_loss_w,
        point.gearbox_loss_w,
    )


def _rk4_step(
    scenario: Stage03Scenario, case: Stage03Case, state: State, dt_s: float
) -> State:
    k1 = _derivative(scenario, case, state)
    state2 = tuple(value + 0.5 * dt_s * slope for value, slope in zip(state, k1))
    k2 = _derivative(scenario, case, state2)
    state3 = tuple(value + 0.5 * dt_s * slope for value, slope in zip(state, k2))
    k3 = _derivative(scenario, case, state3)
    state4 = tuple(value + dt_s * slope for value, slope in zip(state, k3))
    k4 = _derivative(scenario, case, state4)
    return tuple(
        value + dt_s * (a + 2.0 * b + 2.0 * c + d) / 6.0
        for value, a, b, c, d in zip(state, k1, k2, k3, k4)
    )


def _sample(
    scenario: Stage03Scenario,
    case: Stage03Case,
    time_s: float,
    state: State,
    initial_current_a: float,
) -> Stage03Sample:
    (
        position,
        velocity,
        current,
        soc,
        chemical_energy,
        battery_loss_energy,
        esc_loss_energy,
        motor_loss_energy,
        gearbox_loss_energy,
    ) = state
    point = operating_point(scenario, case, velocity, current, soc)
    m = scenario.mechanics
    motor_speed = point.motor_speed_rad_per_s
    drum_speed = velocity / m.drum_radius_m
    payload_ke = 0.5 * m.mass_kg * velocity**2
    motor_ke = 0.5 * m.motor_inertia_kg_m2 * motor_speed**2
    drum_ke = 0.5 * m.drum_inertia_kg_m2 * drum_speed**2
    potential = m.mass_kg * m.gravity_m_per_s2 * (
        position - m.initial_position_m
    )
    magnetic = 0.5 * scenario.motor.inductance_h * (
        current**2 - initial_current_a**2
    )
    stored = payload_ke + motor_ke + drum_ke + potential + magnetic
    total_losses = (
        battery_loss_energy
        + esc_loss_energy
        + motor_loss_energy
        + gearbox_loss_energy
    )
    residual = chemical_energy - total_losses - stored
    normalization = max(
        abs(chemical_energy), abs(total_losses), abs(stored), 1.0
    )
    return Stage03Sample(
        time_s=time_s,
        position_m=position,
        velocity_m_per_s=velocity,
        acceleration_m_per_s2=point.acceleration_m_per_s2,
        motor_current_a=current,
        current_target_a=point.current_target_a,
        current_derivative_a_per_s=point.current_derivative_a_per_s,
        motor_torque_n_m=point.motor_torque_n_m,
        motor_speed_rpm=point.motor_speed_rpm,
        back_emf_v=point.back_emf_v,
        desired_motor_voltage_v=point.desired_motor_voltage_v,
        applied_motor_voltage_v=point.applied_motor_voltage_v,
        battery_ocv_v=point.bus_ocv_v,
        bus_voltage_v=point.bus_voltage_v,
        battery_current_a=point.battery_current_a,
        battery_soc=soc,
        static_drive_force_n=point.static_drive_force_n,
        gearbox_output_force_n=point.gearbox_output_force_n,
        payload_line_tension_n=point.payload_line_tension_n,
        battery_chemical_power_w=point.battery_chemical_power_w,
        battery_internal_loss_w=point.battery_internal_loss_w,
        esc_loss_w=point.esc_loss_w,
        motor_internal_loss_w=point.motor_internal_loss_w,
        gearbox_loss_w=point.gearbox_loss_w,
        payload_kinetic_energy_change_j=payload_ke,
        motor_rotational_energy_change_j=motor_ke,
        drum_rotational_energy_change_j=drum_ke,
        potential_energy_change_j=potential,
        magnetic_energy_change_j=magnetic,
        total_stored_energy_change_j=stored,
        battery_chemical_energy_j=chemical_energy,
        battery_internal_loss_j=battery_loss_energy,
        esc_loss_j=esc_loss_energy,
        motor_internal_loss_j=motor_loss_energy,
        gearbox_loss_j=gearbox_loss_energy,
        energy_residual_j=residual,
        normalized_energy_residual=abs(residual) / normalization,
        current_limited=point.current_limited,
        voltage_limited=point.voltage_limited,
        battery_current_limited=point.battery_current_limited,
    )


def simulate_stage03(
    scenario: Stage03Scenario,
    case_name: str,
    dt_s: float = 0.001,
) -> Stage03Result:
    try:
        case = scenario.cases[case_name]
    except KeyError as exc:
        raise Stage03Error(f"unknown Stage 3 case {case_name!r}") from exc
    if dt_s <= 0.0 or not math.isfinite(dt_s):
        raise Stage03Error("time step must be positive and finite")
    steps_float = case.duration_s / dt_s
    steps = round(steps_float)
    if not math.isclose(steps_float, steps, rel_tol=0.0, abs_tol=1.0e-10):
        raise Stage03Error("time step must divide case duration")
    initial_current = static_hold_current_a(scenario)
    state: State = (
        scenario.mechanics.initial_position_m,
        scenario.mechanics.initial_velocity_m_per_s,
        initial_current,
        scenario.battery.initial_soc,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
    )
    samples = [_sample(scenario, case, 0.0, state, initial_current)]
    for step in range(1, steps + 1):
        state = _rk4_step(scenario, case, state, dt_s)
        if state[1] < -1.0e-8:
            raise Stage03Error("payload entered payout/backdrive outside Stage 3")
        samples.append(
            _sample(scenario, case, step * dt_s, state, initial_current)
        )
    return Stage03Result(
        scenario_id=scenario.scenario_id,
        case_name=case_name,
        dt_s=dt_s,
        steps=steps,
        initial_current_a=initial_current,
        samples=tuple(samples),
    )


def validate_motor_curve(scenario: Stage03Scenario) -> list[dict[str, float | str | bool]]:
    motor = scenario.motor
    rows: list[dict[str, float | str | bool]] = []
    for name, reference in motor.curve_validation_points.items():
        speed_rpm = float(reference["speed_rpm"])
        current_a = float(reference["current_A"])
        omega = speed_rpm * 2.0 * math.pi / 60.0
        voltage = (
            motor.back_emf_constant_v_s_per_rad * omega
            + motor.equivalent_resistance_ohm * current_a
        )
        torque = motor.torque_from_current(current_a)
        output_power = torque * omega
        input_power = voltage * current_a
        efficiency = output_power / input_power
        ref_torque = float(reference["torque_N_m"])
        ref_power = float(reference["output_power_W"])
        ref_efficiency = float(reference["efficiency"])
        rows.append(
            {
                "point": name,
                "allowed_operating_point": bool(
                    reference.get("allowed_operating_point", True)
                ),
                "speed_rpm": speed_rpm,
                "current_a": current_a,
                "model_voltage_v": voltage,
                "reference_torque_n_m": ref_torque,
                "model_torque_n_m": torque,
                "torque_relative_error": abs(torque - ref_torque) / ref_torque,
                "reference_output_power_w": ref_power,
                "model_output_power_w": output_power,
                "output_power_relative_error": abs(output_power - ref_power)
                / ref_power,
                "reference_efficiency": ref_efficiency,
                "model_efficiency": efficiency,
                "efficiency_abs_error": abs(efficiency - ref_efficiency),
            }
        )
    return rows


def no_load_fit(scenario: Stage03Scenario) -> dict[str, float]:
    motor = scenario.motor
    omega = (
        motor.curve_test_voltage_v
        - motor.equivalent_resistance_ohm * motor.no_load_current_a
    ) / motor.back_emf_constant_v_s_per_rad
    rpm = omega * 60.0 / (2.0 * math.pi)
    return {
        "model_no_load_speed_rpm": rpm,
        "reference_no_load_speed_rpm": motor.no_load_speed_rpm,
        "absolute_error_rpm": abs(rpm - motor.no_load_speed_rpm),
    }


def stage02_steady_reduction(scenario: Stage03Scenario) -> dict[str, float]:
    current = scenario.motor.current_for_torque(1.2)
    torque = scenario.motor.torque_from_current(current)
    acceleration = scenario.mechanics.acceleration_for_motor_torque(torque)
    reference = 2.1078915453915443
    return {
        "current_a": current,
        "motor_torque_n_m": torque,
        "acceleration_m_per_s2": acceleration,
        "reference_stage_2_acceleration_m_per_s2": reference,
        "absolute_error_m_per_s2": abs(acceleration - reference),
    }


def _steady_battery_state_for_motor_power(
    scenario: Stage03Scenario, motor_power_w: float, soc: float
) -> tuple[float, float, bool]:
    dc_power = motor_power_w / scenario.esc.efficiency + scenario.esc.idle_power_w
    ocv = scenario.battery.ocv(soc)
    current, limited = _battery_current_for_power(scenario.battery, ocv, dc_power)
    bus_voltage = ocv - scenario.battery.internal_resistance_ohm * current
    return current, bus_voltage, limited


def steady_envelope_point(
    scenario: Stage03Scenario, speed_rpm: float, soc: float | None = None
) -> dict[str, float | str | bool]:
    if speed_rpm < 0.0:
        raise Stage03Error("envelope speed must be non-negative")
    soc_value = scenario.battery.initial_soc if soc is None else soc
    motor = scenario.motor
    esc = scenario.esc
    omega = speed_rpm * 2.0 * math.pi / 60.0
    ceiling = min(motor.current_limit_a, esc.current_limit_a)

    def feasible(current: float) -> tuple[bool, float, float, bool]:
        voltage = (
            motor.back_emf_constant_v_s_per_rad * omega
            + motor.equivalent_resistance_ohm * current
        )
        motor_power = voltage * current
        battery_current, bus_voltage, battery_limited = (
            _steady_battery_state_for_motor_power(
                scenario, motor_power, soc_value
            )
        )
        voltage_ok = voltage <= esc.modulation_utilization * bus_voltage + 1.0e-12
        return voltage_ok and not battery_limited, battery_current, bus_voltage, battery_limited

    low = 0.0
    high = ceiling
    high_feasible, _, _, _ = feasible(high)
    if not high_feasible:
        for _ in range(80):
            mid = 0.5 * (low + high)
            if feasible(mid)[0]:
                low = mid
            else:
                high = mid
        available_current = low
    else:
        available_current = high

    _, battery_current, bus_voltage, battery_limited = feasible(available_current)
    voltage = (
        motor.back_emf_constant_v_s_per_rad * omega
        + motor.equivalent_resistance_ohm * available_current
    )
    torque = motor.torque_from_current(available_current)
    static_force = (
        scenario.mechanics.gearbox_efficiency
        * scenario.mechanics.gear_ratio
        * torque
        / scenario.mechanics.drum_radius_m
    )
    if available_current >= ceiling - 1.0e-6:
        limiter = "motor_or_esc_current"
    elif battery_limited or battery_current >= scenario.battery.current_limit_a - 1.0e-6:
        limiter = "battery_current"
    else:
        limiter = "bus_voltage"
    return {
        "motor_speed_rpm": speed_rpm,
        "available_motor_current_a": available_current,
        "available_motor_torque_n_m": torque,
        "static_line_force_n": static_force,
        "required_motor_voltage_v": voltage,
        "bus_voltage_v": bus_voltage,
        "battery_current_a": battery_current,
        "limiter": limiter,
        "pole_pairs_known_for_erpm_check": scenario.pole_pairs_known,
    }


def run_envelope_sweep(
    scenario: Stage03Scenario,
    speeds_rpm: Iterable[float] = tuple(float(value) for value in range(0, 10001, 250)),
) -> list[dict[str, float | str | bool]]:
    return [steady_envelope_point(scenario, speed) for speed in speeds_rpm]


def run_stage03_convergence(
    scenario: Stage03Scenario,
    case_name: str = "primary_stage_2_torque",
    step_sizes_s: Iterable[float] = (0.001, 0.0005, 0.00025),
) -> list[dict[str, float | int]]:
    sizes = tuple(float(value) for value in step_sizes_s)
    results = [simulate_stage03(scenario, case_name, value) for value in sizes]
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
                else abs(
                    result.endpoint.velocity_m_per_s - previous.velocity_m_per_s
                ),
                "endpoint_energy_residual_j": result.endpoint.energy_residual_j,
            }
        )
    return rows


def result_summary(result: Stage03Result) -> dict[str, float | int | str | bool]:
    endpoint = result.endpoint
    first_voltage_limit = next(
        (row.time_s for row in result.samples if row.voltage_limited), None
    )
    first_current_limit = next(
        (row.time_s for row in result.samples if row.current_limited), None
    )
    first_battery_limit = next(
        (row.time_s for row in result.samples if row.battery_current_limited), None
    )
    return {
        "case_name": result.case_name,
        "dt_s": result.dt_s,
        "steps": result.steps,
        "initial_current_a": result.initial_current_a,
        "endpoint_position_m": endpoint.position_m,
        "endpoint_velocity_m_per_s": endpoint.velocity_m_per_s,
        "endpoint_acceleration_m_per_s2": endpoint.acceleration_m_per_s2,
        "endpoint_motor_current_a": endpoint.motor_current_a,
        "endpoint_motor_torque_n_m": endpoint.motor_torque_n_m,
        "endpoint_motor_speed_rpm": endpoint.motor_speed_rpm,
        "endpoint_bus_voltage_v": endpoint.bus_voltage_v,
        "endpoint_battery_current_a": endpoint.battery_current_a,
        "endpoint_battery_soc": endpoint.battery_soc,
        "endpoint_payload_line_tension_n": endpoint.payload_line_tension_n,
        "endpoint_battery_chemical_energy_j": endpoint.battery_chemical_energy_j,
        "endpoint_battery_internal_loss_j": endpoint.battery_internal_loss_j,
        "endpoint_esc_loss_j": endpoint.esc_loss_j,
        "endpoint_motor_internal_loss_j": endpoint.motor_internal_loss_j,
        "endpoint_gearbox_loss_j": endpoint.gearbox_loss_j,
        "endpoint_stored_energy_change_j": endpoint.total_stored_energy_change_j,
        "endpoint_energy_residual_j": endpoint.energy_residual_j,
        "max_normalized_energy_residual": max(
            row.normalized_energy_residual for row in result.samples
        ),
        "max_motor_current_a": max(row.motor_current_a for row in result.samples),
        "max_battery_current_a": max(row.battery_current_a for row in result.samples),
        "minimum_bus_voltage_v": min(row.bus_voltage_v for row in result.samples),
        "voltage_limit_activated": first_voltage_limit is not None,
        "first_voltage_limit_time_s": first_voltage_limit
        if first_voltage_limit is not None
        else "never",
        "current_limit_activated": first_current_limit is not None,
        "first_current_limit_time_s": first_current_limit
        if first_current_limit is not None
        else "never",
        "battery_current_limit_activated": first_battery_limit is not None,
        "first_battery_current_limit_time_s": first_battery_limit
        if first_battery_limit is not None
        else "never",
    }


def _invalid_parameters_rejected(scenario: Stage03Scenario) -> bool:
    checks = (
        lambda: replace(scenario.motor, inductance_h=0.0),
        lambda: replace(scenario.motor, current_limit_a=-1.0),
        lambda: replace(scenario.esc, efficiency=1.1),
        lambda: replace(scenario.battery, initial_soc=0.0),
        lambda: replace(scenario.battery, internal_resistance_ohm=-0.01),
    )
    for check in checks:
        try:
            check()
        except Stage03Error:
            continue
        return False
    return True


def evaluate_stage03_acceptance(
    scenario: Stage03Scenario,
    primary: Stage03Result,
    voltage_case: Stage03Result,
    curve_rows: list[dict[str, float | str | bool]],
    convergence: list[dict[str, float | int]],
) -> dict[str, Any]:
    limits = scenario.acceptance
    reduction = stage02_steady_reduction(scenario)
    no_load = no_load_fit(scenario)
    refined = convergence[1:]
    checks = {
        "manufacturer_no_load_point_reproduced": no_load["absolute_error_rpm"]
        <= 1.0e-9,
        "manufacturer_curve_torque_reproduced": max(
            float(row["torque_relative_error"]) for row in curve_rows
        )
        <= float(limits["curve_torque_relative_error_max"]),
        "manufacturer_curve_power_reproduced": max(
            float(row["output_power_relative_error"]) for row in curve_rows
        )
        <= float(limits["curve_output_power_relative_error_max"]),
        "manufacturer_curve_efficiency_reproduced": max(
            float(row["efficiency_abs_error"]) for row in curve_rows
        )
        <= float(limits["curve_efficiency_abs_error_max"]),
        "stage_2_steady_torque_reduction": reduction[
            "absolute_error_m_per_s2"
        ]
        <= float(limits["stage_2_steady_acceleration_abs_error_max"]),
        "primary_energy_balance": max(
            row.normalized_energy_residual for row in primary.samples
        )
        <= float(limits["normalized_energy_residual_max"]),
        "voltage_case_energy_balance": max(
            row.normalized_energy_residual for row in voltage_case.samples
        )
        <= float(limits["normalized_energy_residual_max"]),
        "primary_has_no_limit_saturation": not any(
            row.current_limited
            or row.voltage_limited
            or row.battery_current_limited
            for row in primary.samples
        ),
        "voltage_case_activates_voltage_limit": any(
            row.voltage_limited for row in voltage_case.samples
        ),
        "motor_current_limit_respected": max(
            row.motor_current_a for row in voltage_case.samples
        )
        <= scenario.motor.current_limit_a + 1.0e-6,
        "esc_current_limit_respected": max(
            row.motor_current_a for row in voltage_case.samples
        )
        <= scenario.esc.current_limit_a + 1.0e-6,
        "battery_current_limit_respected": max(
            row.battery_current_a for row in voltage_case.samples
        )
        <= scenario.battery.current_limit_a + 1.0e-6,
        "step_halving_position_change": max(
            float(row["position_change_from_coarser_m"]) for row in refined
        )
        <= float(limits["step_position_change_max"]),
        "step_halving_velocity_change": max(
            float(row["velocity_change_from_coarser_m_per_s"]) for row in refined
        )
        <= float(limits["step_velocity_change_max"]),
        "invalid_parameters_rejected": _invalid_parameters_rejected(scenario),
        "esc_bus_voltage_range_contains_candidate_battery": (
            scenario.esc.min_bus_voltage_v
            <= scenario.battery.empty_ocv_v
            < scenario.battery.full_ocv_v
            <= scenario.esc.max_bus_voltage_v
        ),
        "every_saved_sample_exposes_limit_flags": all(
            isinstance(row.current_limited, bool)
            and isinstance(row.voltage_limited, bool)
            and isinstance(row.battery_current_limited, bool)
            for result in (primary, voltage_case)
            for row in result.samples
        ),
    }
    model_checks_passed = all(checks.values())
    hardware_gate = {
        "exact_owned_esc_identity_resolved": scenario.esc.identity_resolved,
        "candidate_battery_has_exact_cell_and_pack_data": False,
        "motor_inductance_measured_or_exact_model_sourced": False,
        "motor_pole_pairs_known_for_erpm_check": scenario.pole_pairs_known,
    }
    return {
        "passed": model_checks_passed,
        "checks": checks,
        "no_load_fit": no_load,
        "stage_2_reduction": reduction,
        "hardware_gate_passed": all(hardware_gate.values()),
        "hardware_gate": hardware_gate,
    }
