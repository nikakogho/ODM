"""Stage 4C event-driven 1D traction-winch dynamics.

The model resolves unilateral rope tension, elastic stretch, capstan traction
and slip, a bistable output clutch, an input-side torque limiter, a
spring-applied gearbox-input brake, and a low-tension storage take-up boundary.
It is intended for architecture development and bench-test planning, not human
use prediction.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import json
import math
from pathlib import Path
from typing import Any

from .cable_component import CableComponentError, load_cable_component


class Stage04DynamicsError(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value = float(item["value"])
        actual = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage04DynamicsError(f"invalid measurement {key!r}") from exc
    if actual != unit or not math.isfinite(value):
        raise Stage04DynamicsError(f"{key!r} must be finite and use {unit!r}")
    return value


@dataclass(frozen=True)
class Case:
    name: str
    friction_coefficient: float
    power_loss_time_s: float | None
    snag_time_s: float | None

    def __post_init__(self) -> None:
        if self.friction_coefficient <= 0.0:
            raise Stage04DynamicsError("friction coefficient must be positive")
        for value in (self.power_loss_time_s, self.snag_time_s):
            if value is not None and value <= 0.0:
                raise Stage04DynamicsError("fault times must be positive")


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    moving_mass_kg: float
    gravity_m_per_s2: float
    line_stiffness_n_per_m: float
    line_damping_n_s_per_m: float
    initial_slack_m: float
    line_minimum_breaking_strength_n: float
    line_operating_design_factor: float
    capstan_radius_m: float
    capstan_wraps: float
    tail_tension_target_n: float
    tail_tension_time_constant_s: float
    output_inertia_kg_m2: float
    gearbox_ratio: float
    gearbox_efficiency: float
    gearbox_continuous_torque_n_m: float
    gearbox_max_torque_n_m: float
    motor_torque_constant_n_m_per_a: float
    motor_no_load_current_a: float
    motor_current_limit_a: float
    speed_gain_n_m_per_rad_per_s: float
    command_acceleration_m_per_s2: float
    pickup_speed_m_per_s: float
    ascent_speed_m_per_s: float
    ascent_transition_height_m: float
    clutch_rated_torque_n_m: float
    clutch_required_safety_factor: float
    clutch_engagement_speed_limit_rad_per_s: float
    clutch_engage_request_s: float
    brake_rated_input_torque_n_m: float
    brake_release_start_s: float
    brake_release_duration_s: float
    brake_fault_delay_s: float
    brake_application_duration_s: float
    torque_limiter_input_setting_n_m: float
    torque_limiter_trip_delay_s: float
    pickup_start_s: float
    storage_core_radius_m: float
    storage_width_m: float
    storage_packing_factor: float
    line_diameter_m: float
    duration_s: float
    base_time_step_s: float
    output_interval_s: float
    cases: tuple[Case, ...]

    @property
    def motor_output_torque_limit_n_m(self) -> float:
        motor_torque = max(
            0.0,
            (self.motor_current_limit_a - self.motor_no_load_current_a)
            * self.motor_torque_constant_n_m_per_a,
        )
        return motor_torque * self.gearbox_ratio * self.gearbox_efficiency

    @property
    def brake_output_torque_n_m(self) -> float:
        return self.brake_rated_input_torque_n_m * self.gearbox_ratio * self.gearbox_efficiency

    @property
    def limiter_output_torque_n_m(self) -> float:
        return self.torque_limiter_input_setting_n_m * self.gearbox_ratio * self.gearbox_efficiency

    @property
    def line_operating_limit_n(self) -> float:
        return self.line_minimum_breaking_strength_n / self.line_operating_design_factor

    def __post_init__(self) -> None:
        positive = (
            self.moving_mass_kg,
            self.gravity_m_per_s2,
            self.line_stiffness_n_per_m,
            self.line_damping_n_s_per_m,
            self.line_minimum_breaking_strength_n,
            self.line_operating_design_factor,
            self.capstan_radius_m,
            self.capstan_wraps,
            self.tail_tension_target_n,
            self.tail_tension_time_constant_s,
            self.output_inertia_kg_m2,
            self.gearbox_ratio,
            self.gearbox_continuous_torque_n_m,
            self.gearbox_max_torque_n_m,
            self.motor_torque_constant_n_m_per_a,
            self.motor_current_limit_a,
            self.speed_gain_n_m_per_rad_per_s,
            self.command_acceleration_m_per_s2,
            self.pickup_speed_m_per_s,
            self.ascent_speed_m_per_s,
            self.ascent_transition_height_m,
            self.clutch_rated_torque_n_m,
            self.clutch_required_safety_factor,
            self.clutch_engagement_speed_limit_rad_per_s,
            self.brake_rated_input_torque_n_m,
            self.brake_release_duration_s,
            self.brake_fault_delay_s,
            self.brake_application_duration_s,
            self.torque_limiter_input_setting_n_m,
            self.torque_limiter_trip_delay_s,
            self.storage_core_radius_m,
            self.storage_width_m,
            self.line_diameter_m,
            self.duration_s,
            self.base_time_step_s,
            self.output_interval_s,
        )
        if any(value <= 0.0 for value in positive):
            raise Stage04DynamicsError("physical magnitudes must be positive")
        if self.initial_slack_m < 0.0 or self.motor_no_load_current_a < 0.0:
            raise Stage04DynamicsError("slack and no-load current must be non-negative")
        if not 0.0 < self.gearbox_efficiency <= 1.0 or not 0.0 < self.storage_packing_factor <= 1.0:
            raise Stage04DynamicsError("efficiency and packing factor must be in (0, 1]")
        if self.output_interval_s < self.base_time_step_s:
            raise Stage04DynamicsError("output interval cannot be smaller than the time step")
        if not self.cases:
            raise Stage04DynamicsError("at least one case is required")


@dataclass(frozen=True)
class Sample:
    time_s: float
    payload_position_m: float
    payload_velocity_m_per_s: float
    payload_acceleration_m_per_s2: float
    capstan_speed_rad_per_s: float
    capstan_surface_speed_m_per_s: float
    rope_transport_speed_m_per_s: float
    commanded_line_speed_m_per_s: float
    line_extension_m: float
    line_tension_n: float
    traction_capacity_n: float
    slip_speed_m_per_s: float
    accumulated_slip_m: float
    motor_output_torque_n_m: float
    motor_current_a: float
    brake_output_torque_n_m: float
    brake_fraction: float
    clutch_state: str
    limiter_tripped: bool
    power_available: bool
    snag_active: bool
    storage_radius_m: float
    storage_speed_rpm: float
    main_drive_energy_j: float
    tail_drive_energy_j: float
    brake_dissipation_j: float
    slip_dissipation_j: float
    line_damping_dissipation_j: float
    mechanical_energy_j: float


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[Sample, ...]
    events: tuple[dict[str, float | str], ...]
    summary: dict[str, float | bool | str]


def load_stage04_dynamics_scenario(path: str | Path) -> Scenario:
    scenario_path = Path(path).resolve()
    data = json.loads(scenario_path.read_text(encoding="utf-8"))
    req, line, drive = data["requirements"], data["line"], data["drive"]
    try:
        cable = load_cable_component(scenario_path.parent / str(line["component"]))
    except (KeyError, CableComponentError) as exc:
        raise Stage04DynamicsError("line must reference the canonical cable component") from exc
    capstan, clutch, brake = data["capstan"], data["clutch"], data["brake"]
    limiter, storage, control = data["torque_limiter"], data["storage"], data["sequence"]
    cases = tuple(
        Case(
            name=name,
            friction_coefficient=_m(row, "friction_coefficient", "ratio"),
            power_loss_time_s=None if row.get("power_loss_time") is None else _m(row, "power_loss_time", "s"),
            snag_time_s=None if row.get("snag_time") is None else _m(row, "snag_time", "s"),
        )
        for name, row in data["cases"].items()
    )
    return Scenario(
        scenario_id=str(data["scenario_id"]),
        moving_mass_kg=_m(req, "moving_mass", "kg"),
        gravity_m_per_s2=_m(req, "gravity", "m_per_s2"),
        line_stiffness_n_per_m=cable.reference_stiffness_n_per_m,
        line_damping_n_s_per_m=cable.reduced_axial_damping_n_s_per_m,
        initial_slack_m=_m(line, "initial_slack", "m"),
        line_minimum_breaking_strength_n=cable.minimum_breaking_strength_n,
        line_operating_design_factor=cable.operating_design_factor,
        capstan_radius_m=_m(capstan, "effective_radius", "m"),
        capstan_wraps=_m(capstan, "loaded_wraps", "turn"),
        tail_tension_target_n=_m(capstan, "tail_tension_target", "N"),
        tail_tension_time_constant_s=_m(capstan, "tail_tension_time_constant", "s"),
        output_inertia_kg_m2=_m(drive, "combined_output_referred_inertia", "kg_m2"),
        gearbox_ratio=_m(drive, "gearbox_ratio", "ratio"),
        gearbox_efficiency=_m(drive, "gearbox_efficiency", "ratio"),
        gearbox_continuous_torque_n_m=_m(drive, "gearbox_continuous_output_torque", "N_m"),
        gearbox_max_torque_n_m=_m(drive, "gearbox_max_output_torque", "N_m"),
        motor_torque_constant_n_m_per_a=_m(drive, "motor_torque_constant", "N_m_per_A"),
        motor_no_load_current_a=_m(drive, "motor_no_load_current", "A"),
        motor_current_limit_a=_m(drive, "motor_current_limit", "A"),
        speed_gain_n_m_per_rad_per_s=_m(control, "reduced_speed_gain", "N_m_per_rad_per_s"),
        command_acceleration_m_per_s2=_m(control, "line_speed_slew_rate", "m_per_s2"),
        pickup_speed_m_per_s=_m(control, "slack_pickup_speed", "m_per_s"),
        ascent_speed_m_per_s=_m(control, "ascent_speed", "m_per_s"),
        ascent_transition_height_m=_m(control, "ascent_transition_height", "m"),
        clutch_rated_torque_n_m=_m(clutch, "rated_torque", "N_m"),
        clutch_required_safety_factor=_m(clutch, "required_torque_safety_factor", "ratio"),
        clutch_engagement_speed_limit_rad_per_s=_m(clutch, "engagement_relative_speed_limit", "rad_per_s"),
        clutch_engage_request_s=_m(control, "clutch_engage_request", "s"),
        brake_rated_input_torque_n_m=_m(brake, "rated_input_shaft_torque", "N_m"),
        brake_release_start_s=_m(control, "brake_release_start", "s"),
        brake_release_duration_s=_m(brake, "release_duration", "s"),
        brake_fault_delay_s=_m(brake, "fault_detection_to_application_delay", "s"),
        brake_application_duration_s=_m(brake, "application_duration", "s"),
        torque_limiter_input_setting_n_m=_m(limiter, "input_shaft_trip_setting", "N_m"),
        torque_limiter_trip_delay_s=_m(limiter, "trip_delay", "s"),
        pickup_start_s=_m(control, "slack_pickup_start", "s"),
        storage_core_radius_m=_m(storage, "core_radius", "m"),
        storage_width_m=_m(storage, "usable_width", "m"),
        storage_packing_factor=_m(storage, "packing_factor", "ratio"),
        line_diameter_m=cable.diameter_m,
        duration_s=_m(data["solver"], "duration", "s"),
        base_time_step_s=_m(data["solver"], "base_time_step", "s"),
        output_interval_s=_m(data["solver"], "output_interval", "s"),
        cases=cases,
    )


def traction_capacity_n(scenario: Scenario, case: Case, tail_tension_n: float) -> float:
    return tail_tension_n * math.exp(case.friction_coefficient * 2.0 * math.pi * scenario.capstan_wraps)


def storage_radius_m(scenario: Scenario, stored_length_m: float) -> float:
    return math.sqrt(
        scenario.storage_core_radius_m**2
        + scenario.line_diameter_m**2
        * max(stored_length_m, 0.0)
        / (4.0 * scenario.storage_packing_factor * scenario.storage_width_m)
    )


def _brake_fraction(scenario: Scenario, t: float, fault_time: float | None) -> float:
    if fault_time is not None:
        elapsed = t - fault_time - scenario.brake_fault_delay_s
        if elapsed <= 0.0:
            return 0.0
        return min(1.0, elapsed / scenario.brake_application_duration_s)
    if t < scenario.brake_release_start_s:
        return 1.0
    return max(0.0, 1.0 - (t - scenario.brake_release_start_s) / scenario.brake_release_duration_s)


def _mechanical_energy(scenario: Scenario, z: float, v: float, omega: float, extension: float) -> float:
    return (
        scenario.moving_mass_kg * scenario.gravity_m_per_s2 * z
        + 0.5 * scenario.moving_mass_kg * v * v
        + 0.5 * scenario.output_inertia_kg_m2 * omega * omega
        + 0.5 * scenario.line_stiffness_n_per_m * max(extension, 0.0) ** 2
    )


def simulate_case(
    scenario: Scenario,
    case: Case,
    *,
    time_step_s: float | None = None,
    initial_capstan_speed_rad_per_s: float = 0.0,
) -> Result:
    dt = scenario.base_time_step_s if time_step_s is None else time_step_s
    if dt <= 0.0 or scenario.duration_s / dt % 1.0 > 1e-8:
        raise Stage04DynamicsError("time step must be positive and divide duration")
    output_stride_float = scenario.output_interval_s / dt
    output_stride = max(1, round(output_stride_float))
    if abs(output_stride_float - output_stride) > 1e-8:
        raise Stage04DynamicsError("time step must divide output interval")

    z = 0.0
    v = 0.0
    omega = initial_capstan_speed_rad_per_s
    line_transport = 0.0
    command_speed = 0.0
    tail_tension = scenario.tail_tension_target_n
    accumulated_slip = 0.0
    stored_length = 0.0
    main_energy = 0.0
    tail_energy = 0.0
    brake_energy = 0.0
    slip_energy = 0.0
    damping_energy = 0.0
    initial_energy = _mechanical_energy(scenario, z, v, omega, -scenario.initial_slack_m)
    clutch_state = "open"
    limiter_tripped = False
    overload_elapsed = 0.0
    fault_origin: float | None = None
    snag_position: float | None = None
    events: list[dict[str, float | str]] = []
    samples: list[Sample] = []
    lift_off_recorded = False
    taut_recorded = False
    stopped_recorded = False

    steps = round(scenario.duration_s / dt)
    for index in range(steps + 1):
        t = index * dt

        if clutch_state == "open" and t + 0.5 * dt >= scenario.clutch_engage_request_s:
            if abs(omega) <= scenario.clutch_engagement_speed_limit_rad_per_s:
                clutch_state = "locked"
                events.append({"event": "clutch_locked", "time_s": t})
            else:
                clutch_state = "engagement_rejected"
                events.append({"event": "clutch_engagement_rejected", "time_s": t})

        power_available = case.power_loss_time_s is None or t < case.power_loss_time_s
        if case.power_loss_time_s is not None and fault_origin is None and t + 0.5 * dt >= case.power_loss_time_s:
            fault_origin = t
            events.append({"event": "power_loss", "time_s": t})

        snag_active = case.snag_time_s is not None and t >= case.snag_time_s
        if snag_active and snag_position is None:
            snag_position = z
            v = 0.0
            events.append({"event": "line_snag", "time_s": t})

        if limiter_tripped and fault_origin is None:
            fault_origin = t

        brake_fraction = _brake_fraction(scenario, t, fault_origin)

        requested_speed = 0.0
        if (
            clutch_state == "locked"
            and power_available
            and not limiter_tripped
            and t >= scenario.pickup_start_s
        ):
            requested_speed = (
                scenario.pickup_speed_m_per_s
                if z < scenario.ascent_transition_height_m
                else scenario.ascent_speed_m_per_s
            )
        max_command_change = scenario.command_acceleration_m_per_s2 * dt
        command_speed += max(-max_command_change, min(max_command_change, requested_speed - command_speed))

        surface_speed = scenario.capstan_radius_m * omega
        extension = line_transport - z - scenario.initial_slack_m
        capacity = traction_capacity_n(scenario, case, tail_tension)
        slip_speed = 0.0
        if extension < 0.0:
            rope_speed = surface_speed
            tension = 0.0
        else:
            no_slip_tension = max(
                0.0,
                scenario.line_stiffness_n_per_m * extension
                + scenario.line_damping_n_s_per_m * (surface_speed - v),
            )
            if no_slip_tension <= capacity:
                rope_speed = surface_speed
                tension = no_slip_tension
            else:
                tension = capacity
                rope_speed = v + (
                    capacity - scenario.line_stiffness_n_per_m * extension
                ) / scenario.line_damping_n_s_per_m
                slip_speed = surface_speed - rope_speed

        if not taut_recorded and tension > 1.0:
            taut_recorded = True
            events.append({"event": "line_taut", "time_s": t})

        target_omega = command_speed / scenario.capstan_radius_m
        gravity_feedforward = (
            scenario.moving_mass_kg * scenario.gravity_m_per_s2 * scenario.capstan_radius_m
            if tension > 0.25 * scenario.moving_mass_kg * scenario.gravity_m_per_s2
            else 0.0
        )
        desired_output_torque = max(
            0.0,
            gravity_feedforward
            + scenario.speed_gain_n_m_per_rad_per_s * (target_omega - omega),
        )
        if (
            power_available
            and clutch_state == "locked"
            and desired_output_torque > scenario.limiter_output_torque_n_m
        ):
            overload_elapsed += dt
        else:
            overload_elapsed = 0.0
        if overload_elapsed >= scenario.torque_limiter_trip_delay_s and not limiter_tripped:
            limiter_tripped = True
            power_available = False
            fault_origin = t
            events.append({"event": "torque_limiter_tripped", "time_s": t})
            brake_fraction = _brake_fraction(scenario, t, fault_origin)

        output_torque_limit = min(
            scenario.motor_output_torque_limit_n_m,
            scenario.gearbox_continuous_torque_n_m,
            scenario.limiter_output_torque_n_m,
        )
        drive_torque = (
            min(desired_output_torque, output_torque_limit)
            if clutch_state == "locked" and power_available and not limiter_tripped
            else 0.0
        )
        load_torque = max(tension - tail_tension, 0.0) * scenario.capstan_radius_m
        pre_brake_torque = drive_torque - load_torque
        brake_capacity = brake_fraction * scenario.brake_output_torque_n_m
        brake_torque = 0.0
        static_brake = False
        if brake_capacity > 0.0:
            if abs(omega) < 1e-5 and abs(pre_brake_torque) <= brake_capacity:
                brake_torque = pre_brake_torque
                static_brake = True
            else:
                direction = math.copysign(1.0, omega if abs(omega) >= 1e-5 else pre_brake_torque)
                brake_torque = direction * brake_capacity

        motor_input_torque = drive_torque / (scenario.gearbox_ratio * scenario.gearbox_efficiency)
        motor_current = (
            scenario.motor_no_load_current_a
            + motor_input_torque / scenario.motor_torque_constant_n_m_per_a
            if drive_torque > 0.0
            else 0.0
        )

        payload_acceleration = (tension - scenario.moving_mass_kg * scenario.gravity_m_per_s2) / scenario.moving_mass_kg
        if snag_active:
            payload_acceleration = 0.0
            v = 0.0
            z = float(snag_position)
        elif z <= 0.0 and v <= 0.0 and payload_acceleration <= 0.0:
            payload_acceleration = 0.0
            v = 0.0
            z = 0.0

        mech_energy = _mechanical_energy(scenario, z, v, omega, extension)
        storage_radius = storage_radius_m(scenario, stored_length)
        storage_rpm = rope_speed / storage_radius * 60.0 / (2.0 * math.pi)

        if index % output_stride == 0 or index == steps:
            samples.append(
                Sample(
                    time_s=t,
                    payload_position_m=z,
                    payload_velocity_m_per_s=v,
                    payload_acceleration_m_per_s2=payload_acceleration,
                    capstan_speed_rad_per_s=omega,
                    capstan_surface_speed_m_per_s=surface_speed,
                    rope_transport_speed_m_per_s=rope_speed,
                    commanded_line_speed_m_per_s=command_speed,
                    line_extension_m=max(extension, 0.0),
                    line_tension_n=tension,
                    traction_capacity_n=capacity,
                    slip_speed_m_per_s=slip_speed,
                    accumulated_slip_m=accumulated_slip,
                    motor_output_torque_n_m=drive_torque,
                    motor_current_a=motor_current,
                    brake_output_torque_n_m=brake_torque,
                    brake_fraction=brake_fraction,
                    clutch_state=clutch_state,
                    limiter_tripped=limiter_tripped,
                    power_available=power_available,
                    snag_active=snag_active,
                    storage_radius_m=storage_radius,
                    storage_speed_rpm=storage_rpm,
                    main_drive_energy_j=main_energy,
                    tail_drive_energy_j=tail_energy,
                    brake_dissipation_j=brake_energy,
                    slip_dissipation_j=slip_energy,
                    line_damping_dissipation_j=damping_energy,
                    mechanical_energy_j=mech_energy,
                )
            )

        if index == steps:
            break

        if not static_brake:
            angular_acceleration = (pre_brake_torque - brake_torque) / scenario.output_inertia_kg_m2
            next_omega = omega + angular_acceleration * dt
            if brake_capacity > 0.0 and omega * next_omega < 0.0 and abs(pre_brake_torque) <= brake_capacity:
                next_omega = 0.0
            omega = next_omega
        else:
            omega = 0.0

        if not snag_active:
            v += payload_acceleration * dt
            z += v * dt
            if z < 0.0:
                z = 0.0
                v = 0.0
        line_transport += rope_speed * dt
        stored_length += max(rope_speed, 0.0) * dt
        tail_tension += (
            scenario.tail_tension_target_n - tail_tension
        ) / scenario.tail_tension_time_constant_s * dt
        accumulated_slip += abs(slip_speed) * dt

        relative_line_speed = rope_speed - v
        main_energy += max(drive_torque * omega, 0.0) * dt
        tail_energy += max(tail_tension * rope_speed, 0.0) * dt
        brake_energy += abs(brake_torque * omega) * dt
        slip_energy += max((tension - tail_tension) * abs(slip_speed), 0.0) * dt
        if extension >= 0.0:
            damping_energy += scenario.line_damping_n_s_per_m * relative_line_speed**2 * dt

        if not lift_off_recorded and z > 1e-5:
            lift_off_recorded = True
            events.append({"event": "payload_lift_off", "time_s": t + dt})
        if (
            fault_origin is not None
            and not stopped_recorded
            and t > fault_origin + scenario.brake_fault_delay_s
            and abs(omega * scenario.capstan_radius_m) < 0.005
        ):
            stopped_recorded = True
            events.append({"event": "capstan_stopped", "time_s": t + dt})
    max_tension = max(sample.line_tension_n for sample in samples)
    max_motor_current = max(sample.motor_current_a for sample in samples)
    max_brake_torque = max(abs(sample.brake_output_torque_n_m) for sample in samples)
    max_clutch_torque = max(
        abs(sample.motor_output_torque_n_m - sample.brake_output_torque_n_m)
        for sample in samples
    )
    max_slip_speed = max(abs(sample.slip_speed_m_per_s) for sample in samples)
    final = samples[-1]
    fault_sample = None
    if fault_origin is not None:
        fault_sample = min(samples, key=lambda sample: abs(sample.time_s - fault_origin))
    drop_after_fault = (
        0.0
        if fault_sample is None
        else max(0.0, fault_sample.payload_position_m - min(sample.payload_position_m for sample in samples if sample.time_s >= fault_origin))
    )
    energy_input = final.main_drive_energy_j + final.tail_drive_energy_j
    dissipated = (
        final.brake_dissipation_j
        + final.slip_dissipation_j
        + final.line_damping_dissipation_j
    )
    energy_residual = energy_input - dissipated - (final.mechanical_energy_j - initial_energy)
    denominator = max(energy_input, abs(final.mechanical_energy_j - initial_energy), 1.0)
    summary: dict[str, float | bool | str] = {
        "case": case.name,
        "clutch_locked": any(event["event"] == "clutch_locked" for event in events),
        "clutch_engagement_rejected": any(event["event"] == "clutch_engagement_rejected" for event in events),
        "limiter_tripped": limiter_tripped,
        "max_line_tension_n": max_tension,
        "max_motor_current_a": max_motor_current,
        "max_brake_output_torque_n_m": max_brake_torque,
        "max_clutch_transmitted_torque_n_m": max_clutch_torque,
        "maximum_clutch_allowed_working_torque_n_m": scenario.clutch_rated_torque_n_m / scenario.clutch_required_safety_factor,
        "max_slip_speed_m_per_s": max_slip_speed,
        "accumulated_slip_m": final.accumulated_slip_m,
        "final_payload_position_m": final.payload_position_m,
        "final_payload_velocity_m_per_s": final.payload_velocity_m_per_s,
        "drop_after_fault_m": drop_after_fault,
        "energy_residual_j": energy_residual,
        "relative_energy_residual": abs(energy_residual) / denominator,
        "line_operating_limit_n": scenario.line_operating_limit_n,
        "gearbox_continuous_torque_n_m": scenario.gearbox_continuous_torque_n_m,
        "gearbox_max_torque_n_m": scenario.gearbox_max_torque_n_m,
        "brake_output_rating_n_m": scenario.brake_output_torque_n_m,
    }
    return Result(case=case, samples=tuple(samples), events=tuple(events), summary=summary)


def run_all_cases(scenario: Scenario, *, time_step_s: float | None = None) -> dict[str, Result]:
    return {
        case.name: simulate_case(scenario, case, time_step_s=time_step_s)
        for case in scenario.cases
    }


def convergence_check(scenario: Scenario, case_name: str = "nominal_takeup_and_ascent") -> dict[str, float]:
    case = next(case for case in scenario.cases if case.name == case_name)
    coarse = simulate_case(scenario, case, time_step_s=scenario.base_time_step_s * 2.0)
    base = simulate_case(scenario, case, time_step_s=scenario.base_time_step_s)
    fine = simulate_case(scenario, case, time_step_s=scenario.base_time_step_s / 2.0)
    return {
        "coarse_to_base_final_position_m": abs(float(coarse.summary["final_payload_position_m"]) - float(base.summary["final_payload_position_m"])),
        "base_to_fine_final_position_m": abs(float(base.summary["final_payload_position_m"]) - float(fine.summary["final_payload_position_m"])),
        "coarse_to_base_peak_tension_n": abs(float(coarse.summary["max_line_tension_n"]) - float(base.summary["max_line_tension_n"])),
        "base_to_fine_peak_tension_n": abs(float(base.summary["max_line_tension_n"]) - float(fine.summary["max_line_tension_n"])),
    }


def evaluate_acceptance(scenario: Scenario, results: dict[str, Result]) -> dict[str, bool]:
    nominal = results["nominal_takeup_and_ascent"].summary
    low = results["low_friction_contamination"].summary
    fault = results["power_loss_fail_safe_stop"].summary
    snag = results["snag_torque_limiter_trip"].summary
    convergence = convergence_check(scenario)
    return {
        "nominal_clutch_engages_only_at_low_relative_speed": bool(nominal["clutch_locked"]) and not bool(nominal["clutch_engagement_rejected"]),
        "nominal_ascent_reaches_half_metre": float(nominal["final_payload_position_m"]) >= 0.5,
        "nominal_current_stays_inside_motor_limit": float(nominal["max_motor_current_a"]) <= scenario.motor_current_limit_a,
        "nominal_line_tension_stays_inside_operating_limit": float(nominal["max_line_tension_n"]) <= scenario.line_operating_limit_n,
        "nominal_capstan_does_not_materially_slip": float(nominal["accumulated_slip_m"]) <= 0.005,
        "clutch_torque_in_all_cases_has_required_safety_factor": all(
            float(result.summary["max_clutch_transmitted_torque_n_m"])
            <= scenario.clutch_rated_torque_n_m / scenario.clutch_required_safety_factor
            for result in results.values()
        ),
        "low_friction_case_exposes_slip_and_prevents_lift": float(low["accumulated_slip_m"]) > 0.1 and float(low["final_payload_position_m"]) < 0.05,
        "power_loss_brake_stops_with_small_drop": float(fault["drop_after_fault_m"]) <= 0.10 and abs(float(fault["final_payload_velocity_m_per_s"])) <= 0.02,
        "brake_torque_never_exceeds_rating": all(float(result.summary["max_brake_output_torque_n_m"]) <= scenario.brake_output_torque_n_m + 1e-9 for result in results.values()),
        "all_transient_output_torque_stays_below_gearbox_maximum": all(
            float(result.summary["max_clutch_transmitted_torque_n_m"])
            <= scenario.gearbox_max_torque_n_m
            for result in results.values()
        ),
        "snag_trips_limiter_and_applies_stop": bool(snag["limiter_tripped"]) and abs(float(snag["final_payload_velocity_m_per_s"])) <= 0.02,
        "energy_ledger_closes_within_two_percent": all(
            float(result.summary["relative_energy_residual"]) <= 0.02
            for result in results.values()
        ),
        "nominal_time_step_refinement_is_converged": convergence["base_to_fine_final_position_m"] < 1e-4 and convergence["base_to_fine_peak_tension_n"] < 1.0,
    }


def moving_engagement_is_rejected(scenario: Scenario) -> bool:
    case = replace(scenario.cases[0], name="moving_engagement_probe")
    result = simulate_case(
        replace(scenario, clutch_engage_request_s=0.0),
        case,
        initial_capstan_speed_rad_per_s=scenario.clutch_engagement_speed_limit_rad_per_s * 3.0,
    )
    return bool(result.summary["clutch_engagement_rejected"])
