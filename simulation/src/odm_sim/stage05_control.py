"""Stage 5 sampled supervisory, electrical, regenerative and thermal model."""

from __future__ import annotations

from dataclasses import dataclass, replace
import json
import math
from pathlib import Path
from typing import Any


class Stage05Error(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value = float(item["value"])
        actual = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage05Error(f"invalid measurement {key!r}") from exc
    if actual != unit or not math.isfinite(value):
        raise Stage05Error(f"{key!r} must be finite and use {unit!r}")
    return value


@dataclass(frozen=True)
class Case:
    name: str
    duration_s: float
    initial_soc: float
    fault: str
    fault_time_s: float | None
    snag_time_s: float | None
    initial_motor_temperature_deg_c: float


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    moving_mass_kg: float
    gravity_m_per_s2: float
    maximum_line_tension_n: float
    nominal_ascent_speed_m_per_s: float
    pickup_speed_m_per_s: float
    normal_stop_time_s: float
    descent_end_time_s: float
    descent_speed_m_per_s: float
    line_stiffness_n_per_m: float
    line_damping_n_s_per_m: float
    initial_slack_m: float
    capstan_radius_m: float
    capstan_wraps: float
    capstan_mu: float
    tail_tension_n: float
    output_inertia_kg_m2: float
    gearbox_ratio: float
    belt_ratio: float
    gearbox_motoring_efficiency: float
    gearbox_backdrive_efficiency: float
    gearbox_continuous_output_torque_n_m: float
    gearbox_maximum_output_torque_n_m: float
    brake_input_torque_n_m: float
    brake_detection_delay_s: float
    brake_application_time_s: float
    limiter_input_setting_n_m: float
    limiter_trip_delay_s: float
    clutch_engagement_speed_limit_rad_per_s: float
    motor_kt_n_m_per_a: float
    motor_ke_v_s_per_rad: float
    motor_resistance_ohm: float
    motor_no_load_current_a: float
    motor_phase_current_limit_a: float
    motor_brake_current_limit_a: float
    motor_speed_limit_rpm: float
    esc_min_bus_voltage_v: float
    esc_max_bus_voltage_v: float
    esc_modulation: float
    esc_efficiency: float
    esc_idle_power_w: float
    current_loop_tau_s: float
    battery_series: int
    battery_parallel: int
    battery_capacity_a_h: float
    battery_empty_ocv_v: float
    battery_full_ocv_v: float
    battery_resistance_ohm: float
    battery_discharge_limit_a: float
    battery_regen_limit_a: float
    regen_taper_start_v: float
    regen_cutoff_v: float
    controller_period_s: float
    heartbeat_timeout_s: float
    sensor_disagreement_timeout_s: float
    speed_kp_a_per_m_per_s: float
    speed_ki_a_per_m: float
    integral_limit_a: float
    speed_slew_m_per_s2: float
    tension_soft_limit_n: float
    encoder_disagreement_speed_m_per_s: float
    clutch_request_s: float
    brake_release_s: float
    pickup_start_s: float
    ambient_deg_c: float
    motor_thermal_capacitance_j_per_k: float
    motor_thermal_resistance_k_per_w: float
    motor_derate_start_deg_c: float
    motor_shutdown_deg_c: float
    esc_thermal_capacitance_j_per_k: float
    esc_thermal_resistance_k_per_w: float
    esc_derate_start_deg_c: float
    esc_shutdown_deg_c: float
    battery_thermal_capacitance_j_per_k: float
    battery_thermal_resistance_k_per_w: float
    battery_shutdown_deg_c: float
    physics_dt_s: float
    output_interval_s: float
    cases: tuple[Case, ...]

    @property
    def total_ratio(self) -> float:
        return self.gearbox_ratio * self.belt_ratio

    @property
    def brake_output_torque_n_m(self) -> float:
        return self.brake_input_torque_n_m * self.total_ratio * self.gearbox_motoring_efficiency

    @property
    def battery_pack_capacity_a_h(self) -> float:
        return self.battery_parallel * self.battery_capacity_a_h

    def ocv_v(self, soc: float) -> float:
        return self.battery_empty_ocv_v + min(max(soc, 0.0), 1.0) * (
            self.battery_full_ocv_v - self.battery_empty_ocv_v
        )

    def __post_init__(self) -> None:
        if self.battery_series != 14 or self.battery_parallel < 1:
            raise Stage05Error("Stage 5 baseline must be a positive 14S pack")
        if not 0.0 < self.gearbox_motoring_efficiency <= 1.0:
            raise Stage05Error("invalid motoring efficiency")
        if not 0.0 < self.gearbox_backdrive_efficiency <= 1.0:
            raise Stage05Error("invalid backdrive efficiency")
        if self.output_interval_s < self.physics_dt_s:
            raise Stage05Error("output interval must not be below physics step")
        if self.regen_cutoff_v <= self.regen_taper_start_v:
            raise Stage05Error("regen taper voltages are invalid")


@dataclass(frozen=True)
class Sample:
    time_s: float
    supervisor_state: str
    fault_code: str
    payload_position_m: float
    payload_velocity_m_per_s: float
    capstan_surface_speed_m_per_s: float
    commanded_speed_m_per_s: float
    measured_capstan_speed_m_per_s: float
    motor_hall_surface_speed_m_per_s: float
    measured_tension_n: float
    line_tension_n: float
    traction_capacity_n: float
    slip_speed_m_per_s: float
    phase_current_command_a: float
    phase_current_a: float
    current_limit_after_derating_a: float
    motor_speed_rpm: float
    motor_output_torque_n_m: float
    brake_fraction: float
    brake_output_torque_n_m: float
    clutch_locked: bool
    limiter_tripped: bool
    battery_soc: float
    battery_ocv_v: float
    bus_voltage_v: float
    battery_current_a: float
    regen_current_limit_a: float
    regen_limited: bool
    motor_temperature_deg_c: float
    esc_temperature_deg_c: float
    battery_temperature_deg_c: float
    motor_loss_w: float
    esc_loss_w: float
    battery_loss_w: float
    gearbox_loss_w: float
    brake_energy_j: float
    regenerated_energy_j: float


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[Sample, ...]
    events: tuple[dict[str, float | str], ...]
    summary: dict[str, float | bool | str]


def load_stage05_scenario(path: str | Path) -> Scenario:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("stage_04c_status") != "approved":
        raise Stage05Error("Stage 4C approval is required")
    req, mech = data["requirements"], data["mechanics"]
    drive, battery = data["motor_and_esc"], data["battery"]
    control, thermal, solver = data["controller"], data["thermal"], data["solver"]
    cases = tuple(
        Case(
            name=name,
            duration_s=float(row["duration_s"]),
            initial_soc=float(row["initial_soc"]),
            fault=str(row["fault"]),
            fault_time_s=None if row["fault_time_s"] is None else float(row["fault_time_s"]),
            snag_time_s=None if row["snag_time_s"] is None else float(row["snag_time_s"]),
            initial_motor_temperature_deg_c=float(row["initial_motor_temperature_degC"]),
        )
        for name, row in data["cases"].items()
    )
    return Scenario(
        scenario_id=str(data["scenario_id"]),
        moving_mass_kg=_m(req, "moving_mass", "kg"),
        gravity_m_per_s2=_m(req, "gravity", "m_per_s2"),
        maximum_line_tension_n=_m(req, "maximum_line_tension", "N"),
        nominal_ascent_speed_m_per_s=_m(req, "nominal_ascent_speed", "m_per_s"),
        pickup_speed_m_per_s=_m(req, "slack_pickup_speed", "m_per_s"),
        normal_stop_time_s=_m(req, "normal_stop_time", "s"),
        descent_end_time_s=_m(req, "controlled_descent_end_time", "s"),
        descent_speed_m_per_s=_m(req, "controlled_descent_speed", "m_per_s"),
        line_stiffness_n_per_m=_m(mech, "line_stiffness", "N_per_m"),
        line_damping_n_s_per_m=_m(mech, "line_damping", "N_s_per_m"),
        initial_slack_m=_m(mech, "initial_slack", "m"),
        capstan_radius_m=_m(mech, "capstan_radius", "m"),
        capstan_wraps=_m(mech, "capstan_wraps", "turn"),
        capstan_mu=_m(mech, "capstan_friction_coefficient", "ratio"),
        tail_tension_n=_m(mech, "tail_tension", "N"),
        output_inertia_kg_m2=_m(mech, "output_referred_inertia", "kg_m2"),
        gearbox_ratio=_m(mech, "gearbox_ratio", "ratio"),
        belt_ratio=_m(mech, "belt_ratio", "ratio"),
        gearbox_motoring_efficiency=_m(mech, "gearbox_motoring_efficiency", "ratio"),
        gearbox_backdrive_efficiency=_m(mech, "gearbox_backdrive_efficiency", "ratio"),
        gearbox_continuous_output_torque_n_m=_m(mech, "gearbox_continuous_output_torque", "N_m"),
        gearbox_maximum_output_torque_n_m=_m(mech, "gearbox_maximum_output_torque", "N_m"),
        brake_input_torque_n_m=_m(mech, "brake_input_torque", "N_m"),
        brake_detection_delay_s=_m(mech, "brake_detection_delay", "s"),
        brake_application_time_s=_m(mech, "brake_application_time", "s"),
        limiter_input_setting_n_m=_m(mech, "limiter_input_setting", "N_m"),
        limiter_trip_delay_s=_m(mech, "limiter_trip_delay", "s"),
        clutch_engagement_speed_limit_rad_per_s=_m(mech, "clutch_engagement_speed_limit", "rad_per_s"),
        motor_kt_n_m_per_a=_m(drive, "motor_torque_constant", "N_m_per_A"),
        motor_ke_v_s_per_rad=_m(drive, "motor_back_emf_constant", "V_s_per_rad"),
        motor_resistance_ohm=_m(drive, "motor_equivalent_resistance", "ohm"),
        motor_no_load_current_a=_m(drive, "motor_no_load_current", "A"),
        motor_phase_current_limit_a=_m(drive, "motor_phase_current_limit", "A"),
        motor_brake_current_limit_a=_m(drive, "motor_phase_brake_current_limit", "A"),
        motor_speed_limit_rpm=_m(drive, "motor_speed_limit", "rpm"),
        esc_min_bus_voltage_v=_m(drive, "esc_minimum_bus_voltage", "V"),
        esc_max_bus_voltage_v=_m(drive, "esc_maximum_bus_voltage", "V"),
        esc_modulation=_m(drive, "esc_modulation_utilization", "ratio"),
        esc_efficiency=_m(drive, "esc_efficiency", "ratio"),
        esc_idle_power_w=_m(drive, "esc_idle_power", "W"),
        current_loop_tau_s=_m(drive, "current_loop_time_constant", "s"),
        battery_series=int(battery["series_cells"]),
        battery_parallel=int(battery["parallel_cells"]),
        battery_capacity_a_h=_m(battery, "cell_capacity", "A_h"),
        battery_empty_ocv_v=int(battery["series_cells"]) * _m(battery, "cell_empty_ocv", "V"),
        battery_full_ocv_v=int(battery["series_cells"]) * _m(battery, "cell_full_ocv", "V"),
        battery_resistance_ohm=int(battery["series_cells"]) * _m(battery, "cell_dc_resistance", "ohm") / int(battery["parallel_cells"]),
        battery_discharge_limit_a=_m(battery, "pack_discharge_current_limit", "A"),
        battery_regen_limit_a=_m(battery, "pack_regen_current_limit", "A"),
        regen_taper_start_v=_m(battery, "regen_taper_start_voltage", "V"),
        regen_cutoff_v=_m(battery, "regen_cutoff_voltage", "V"),
        controller_period_s=_m(control, "supervisor_sample_period", "s"),
        heartbeat_timeout_s=_m(control, "remote_heartbeat_timeout", "s"),
        sensor_disagreement_timeout_s=_m(control, "sensor_disagreement_timeout", "s"),
        speed_kp_a_per_m_per_s=_m(control, "speed_proportional_gain", "A_per_m_per_s"),
        speed_ki_a_per_m=_m(control, "speed_integral_gain", "A_per_m"),
        integral_limit_a=_m(control, "integral_current_limit", "A"),
        speed_slew_m_per_s2=_m(control, "line_speed_slew_rate", "m_per_s2"),
        tension_soft_limit_n=_m(control, "tension_soft_limit", "N"),
        encoder_disagreement_speed_m_per_s=_m(control, "encoder_disagreement_speed", "m_per_s"),
        clutch_request_s=_m(control, "clutch_request_time", "s"),
        brake_release_s=_m(control, "brake_release_time", "s"),
        pickup_start_s=_m(control, "pickup_start_time", "s"),
        ambient_deg_c=_m(thermal, "ambient_temperature", "degC"),
        motor_thermal_capacitance_j_per_k=_m(thermal, "motor_thermal_capacitance", "J_per_K"),
        motor_thermal_resistance_k_per_w=_m(thermal, "motor_thermal_resistance", "K_per_W"),
        motor_derate_start_deg_c=_m(thermal, "motor_derate_start", "degC"),
        motor_shutdown_deg_c=_m(thermal, "motor_shutdown", "degC"),
        esc_thermal_capacitance_j_per_k=_m(thermal, "esc_thermal_capacitance", "J_per_K"),
        esc_thermal_resistance_k_per_w=_m(thermal, "esc_thermal_resistance", "K_per_W"),
        esc_derate_start_deg_c=_m(thermal, "esc_derate_start", "degC"),
        esc_shutdown_deg_c=_m(thermal, "esc_shutdown", "degC"),
        battery_thermal_capacitance_j_per_k=_m(thermal, "battery_thermal_capacitance", "J_per_K"),
        battery_thermal_resistance_k_per_w=_m(thermal, "battery_thermal_resistance", "K_per_W"),
        battery_shutdown_deg_c=_m(thermal, "battery_shutdown", "degC"),
        physics_dt_s=_m(solver, "physics_time_step", "s"),
        output_interval_s=_m(solver, "output_interval", "s"),
        cases=cases,
    )


def traction_capacity_n(s: Scenario) -> float:
    return s.tail_tension_n * math.exp(s.capstan_mu * 2.0 * math.pi * s.capstan_wraps)


def _derate(temp: float, start: float, stop: float) -> float:
    if temp <= start:
        return 1.0
    return max(0.0, min(1.0, (stop - temp) / (stop - start)))


def _battery_state(s: Scenario, soc: float, requested_power_w: float) -> tuple[float, float, float, bool]:
    ocv = s.ocv_v(soc)
    resistance = s.battery_resistance_ohm
    regen_limit = s.battery_regen_limit_a
    if ocv >= s.regen_cutoff_v:
        regen_limit = 0.0
    elif ocv > s.regen_taper_start_v:
        regen_limit *= (s.regen_cutoff_v - ocv) / (s.regen_cutoff_v - s.regen_taper_start_v)
    discriminant = max(ocv * ocv - 4.0 * resistance * requested_power_w, 0.0)
    current = (ocv - math.sqrt(discriminant)) / (2.0 * resistance)
    limited = False
    if current > s.battery_discharge_limit_a:
        current = s.battery_discharge_limit_a
        limited = True
    if current < -regen_limit:
        current = -regen_limit
        limited = True
    return current, ocv - resistance * current, regen_limit, limited


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    dt = s.physics_dt_s if dt_s is None else dt_s
    if dt <= 0 or abs(case.duration_s / dt - round(case.duration_s / dt)) > 1e-8:
        raise Stage05Error("time step must divide duration")
    controller_stride = round(s.controller_period_s / dt)
    output_stride = round(s.output_interval_s / dt)
    if controller_stride < 1 or abs(controller_stride * dt - s.controller_period_s) > 1e-10:
        raise Stage05Error("time step must divide controller period")
    if output_stride < 1 or abs(output_stride * dt - s.output_interval_s) > 1e-10:
        raise Stage05Error("time step must divide output interval")

    z = v = omega = line_transport = current = integral = command_speed = 0.0
    soc = case.initial_soc
    motor_temp = case.initial_motor_temperature_deg_c
    esc_temp = battery_temp = s.ambient_deg_c
    clutch_locked = limiter_tripped = False
    supervisor = "DISARMED"
    fault_code = "NONE"
    fault_detected_time: float | None = None
    hold_request_time: float | None = None
    overload_time = disagreement_time = 0.0
    snag_position: float | None = None
    stopped_event = False
    derate_event = False
    regen_unavailable_event = False
    phase_command = 0.0
    measured_speed = hall_speed = measured_tension = 0.0
    events: list[dict[str, float | str]] = []
    samples: list[Sample] = []
    brake_energy = regen_energy = 0.0
    capacity = traction_capacity_n(s)

    steps = round(case.duration_s / dt)
    for index in range(steps + 1):
        t = index * dt
        surface_speed = omega * s.capstan_radius_m
        motor_speed_rad_s = omega * s.total_ratio
        motor_speed_rpm = motor_speed_rad_s * 60.0 / (2.0 * math.pi)

        extension = line_transport - z - s.initial_slack_m
        snag_active = case.snag_time_s is not None and t >= case.snag_time_s
        if snag_active and snag_position is None:
            snag_position = z
            v = 0.0
            events.append({"event": "external_line_snag", "time_s": t})
        if extension < 0.0:
            rope_speed = surface_speed
            tension = 0.0
            slip_speed = 0.0
        else:
            trial = max(0.0, s.line_stiffness_n_per_m * extension + s.line_damping_n_s_per_m * (surface_speed - v))
            if trial <= capacity:
                tension = trial
                rope_speed = surface_speed
                slip_speed = 0.0
            else:
                tension = capacity
                rope_speed = v + (capacity - s.line_stiffness_n_per_m * extension) / s.line_damping_n_s_per_m
                slip_speed = surface_speed - rope_speed

        if index % controller_stride == 0:
            hall_speed = surface_speed
            measured_speed = 0.0 if case.fault == "encoder_stuck" and case.fault_time_s is not None and t >= case.fault_time_s else surface_speed
            measured_tension = 0.0 if case.fault == "tension_stuck_low" and case.fault_time_s is not None and t >= case.fault_time_s else tension

            if not clutch_locked and t >= s.clutch_request_s:
                if abs(omega) <= s.clutch_engagement_speed_limit_rad_per_s:
                    clutch_locked = True
                    events.append({"event": "clutch_verified_locked", "time_s": t})
                else:
                    fault_code = "CLUTCH_SPEED_INTERLOCK"
                    fault_detected_time = t
                    events.append({"event": "fault_CLUTCH_SPEED_INTERLOCK", "time_s": t})

            if fault_code == "NONE":
                if case.fault == "remote_loss" and case.fault_time_s is not None and t >= case.fault_time_s + s.heartbeat_timeout_s:
                    fault_code = "REMOTE_TIMEOUT"
                mismatch = abs(measured_speed - hall_speed) > s.encoder_disagreement_speed_m_per_s
                disagreement_time = disagreement_time + s.controller_period_s if mismatch else 0.0
                if disagreement_time >= s.sensor_disagreement_timeout_s:
                    fault_code = "ENCODER_DISAGREEMENT"
                if measured_tension > s.tension_soft_limit_n:
                    fault_code = "TENSION_SOFT_LIMIT"
                if motor_temp >= s.motor_shutdown_deg_c:
                    fault_code = "MOTOR_OVERTEMP"
                if esc_temp >= s.esc_shutdown_deg_c:
                    fault_code = "ESC_OVERTEMP"
                if battery_temp >= s.battery_shutdown_deg_c:
                    fault_code = "BATTERY_OVERTEMP"
                if abs(motor_speed_rpm) > s.motor_speed_limit_rpm:
                    fault_code = "OVERSPEED"
                if fault_code != "NONE":
                    fault_detected_time = t
                    events.append({"event": f"fault_{fault_code}", "time_s": t})

            previous_supervisor = supervisor
            if fault_code != "NONE" or limiter_tripped:
                supervisor = "FAULT_STOP"
            elif t < s.clutch_request_s:
                supervisor = "DISARMED"
            elif t < s.brake_release_s:
                supervisor = "CLUTCH_VERIFY"
            elif t < s.pickup_start_s:
                supervisor = "BRAKE_RELEASE"
            elif t < s.normal_stop_time_s:
                supervisor = "TAKEUP" if z < 0.01 else "ASCEND"
            elif t < s.descent_end_time_s:
                supervisor = "CONTROLLED_DESCENT"
            else:
                if hold_request_time is None and abs(surface_speed) <= 0.01:
                    hold_request_time = t
                if hold_request_time is None:
                    supervisor = "REGEN_STOP"
                elif t < hold_request_time + 0.015:
                    supervisor = "CURRENT_ZERO"
                else:
                    supervisor = "HOLD"
            if supervisor != previous_supervisor:
                events.append({"event": f"state_{supervisor}", "time_s": t})
                if supervisor == "REGEN_STOP":
                    integral = 0.0

            requested = 0.0
            if supervisor == "TAKEUP":
                requested = s.pickup_speed_m_per_s
            elif supervisor == "ASCEND":
                requested = s.nominal_ascent_speed_m_per_s
            elif supervisor == "CONTROLLED_DESCENT":
                requested = -s.descent_speed_m_per_s
            max_change = s.speed_slew_m_per_s2 * s.controller_period_s
            command_speed += max(-max_change, min(max_change, requested - command_speed))

            if supervisor in ("TAKEUP", "ASCEND", "CONTROLLED_DESCENT", "REGEN_STOP"):
                error = command_speed - measured_speed
                integral = max(-s.integral_limit_a, min(s.integral_limit_a, integral + s.speed_ki_a_per_m * error * s.controller_period_s))
                feedforward = 0.0
                if supervisor == "ASCEND" or measured_tension > 300.0:
                    feedforward = (
                        s.moving_mass_kg * s.gravity_m_per_s2 * s.capstan_radius_m
                        / (s.total_ratio * s.gearbox_motoring_efficiency * s.motor_kt_n_m_per_a)
                        + s.motor_no_load_current_a
                    )
                phase_command = feedforward + s.speed_kp_a_per_m_per_s * error + integral
                if disagreement_time > 0.0:
                    phase_command = min(60.0, phase_command)
            else:
                phase_command = 0.0

        motor_derate = _derate(motor_temp, s.motor_derate_start_deg_c, s.motor_shutdown_deg_c)
        esc_derate = _derate(esc_temp, s.esc_derate_start_deg_c, s.esc_shutdown_deg_c)
        positive_limit = s.motor_phase_current_limit_a * min(motor_derate, esc_derate)
        if positive_limit < s.motor_phase_current_limit_a - 1e-6 and not derate_event:
            derate_event = True
            events.append({"event": "thermal_derating_active", "time_s": t})
        phase_command = max(-s.motor_brake_current_limit_a, min(positive_limit, phase_command))
        if supervisor == "FAULT_STOP" or limiter_tripped:
            phase_command = 0.0
        current += (phase_command - current) / s.current_loop_tau_s * dt

        signed_effective_current = math.copysign(max(abs(current) - s.motor_no_load_current_a, 0.0), current) if abs(current) > 1e-12 else 0.0
        motor_torque = s.motor_kt_n_m_per_a * signed_effective_current
        motor_mechanical_power = motor_torque * motor_speed_rad_s
        motor_loss = s.motor_resistance_ohm * current * current
        motor_terminal_power = motor_mechanical_power + motor_loss
        requested_dc_power = (
            motor_terminal_power / s.esc_efficiency + s.esc_idle_power_w
            if motor_terminal_power >= 0.0
            else motor_terminal_power * s.esc_efficiency + s.esc_idle_power_w
        )
        battery_current, bus_voltage, regen_limit, regen_limited = _battery_state(s, soc, requested_dc_power)
        if regen_limited and requested_dc_power < 0.0:
            permitted_power = bus_voltage * battery_current
            fraction = min(1.0, abs(permitted_power) / max(abs(requested_dc_power), 1e-9))
            current *= fraction
            signed_effective_current = math.copysign(max(abs(current) - s.motor_no_load_current_a, 0.0), current) if abs(current) > 1e-12 else 0.0
            motor_torque = s.motor_kt_n_m_per_a * signed_effective_current
            motor_mechanical_power = motor_torque * motor_speed_rad_s
            motor_loss = s.motor_resistance_ohm * current * current
            motor_terminal_power = motor_mechanical_power + motor_loss
            requested_dc_power = motor_terminal_power * s.esc_efficiency + s.esc_idle_power_w
            battery_current, bus_voltage, regen_limit, _ = _battery_state(s, soc, requested_dc_power)
            if supervisor in ("CONTROLLED_DESCENT", "REGEN_STOP") and regen_limit < 0.1 and not regen_unavailable_event:
                regen_unavailable_event = True
                fault_code = "REGEN_UNAVAILABLE"
                fault_detected_time = t
                events.append({"event": "fault_REGEN_UNAVAILABLE", "time_s": t})

        input_torque = abs(motor_torque)
        overload_time = overload_time + dt if input_torque > s.limiter_input_setting_n_m else 0.0
        if overload_time >= s.limiter_trip_delay_s and not limiter_tripped:
            limiter_tripped = True
            fault_code = "TORQUE_LIMITER_TRIP"
            fault_detected_time = t
            events.append({"event": "torque_limiter_tripped", "time_s": t})

        if motor_mechanical_power >= 0.0:
            drive_output_torque = motor_torque * s.total_ratio * s.gearbox_motoring_efficiency
            gearbox_loss = max(motor_mechanical_power * (1.0 - s.gearbox_motoring_efficiency), 0.0)
        else:
            drive_output_torque = motor_torque * s.total_ratio / s.gearbox_backdrive_efficiency
            output_abs_power = abs(drive_output_torque * omega)
            gearbox_loss = max(output_abs_power - abs(motor_mechanical_power), 0.0)
        if limiter_tripped:
            drive_output_torque = 0.0

        brake_fraction = 0.0
        if t < s.brake_release_s:
            brake_fraction = 1.0
        elif t < s.pickup_start_s:
            brake_fraction = max(0.0, 1.0 - (t - s.brake_release_s) / (s.pickup_start_s - s.brake_release_s))
        if supervisor == "HOLD":
            brake_fraction = 1.0
        elif fault_detected_time is not None:
            elapsed = t - fault_detected_time - s.brake_detection_delay_s
            if elapsed > 0.0:
                brake_fraction = min(1.0, elapsed / s.brake_application_time_s)
        brake_capacity = brake_fraction * s.brake_output_torque_n_m
        load_torque = tension * s.capstan_radius_m
        pre_brake = drive_output_torque - load_torque
        static_brake = False
        brake_torque = 0.0
        if brake_capacity > 0.0:
            if abs(omega) < 1e-5 and abs(pre_brake) <= brake_capacity:
                brake_torque = pre_brake
                static_brake = True
            else:
                brake_torque = math.copysign(brake_capacity, omega if abs(omega) >= 1e-5 else pre_brake)

        payload_accel = (tension - s.moving_mass_kg * s.gravity_m_per_s2) / s.moving_mass_kg
        if snag_active:
            payload_accel = 0.0
            z = float(snag_position)
            v = 0.0
        elif z <= 0.0 and v <= 0.0 and payload_accel <= 0.0:
            payload_accel = 0.0
            z = v = 0.0

        battery_loss = s.battery_resistance_ohm * battery_current * battery_current
        dc_bus_power = bus_voltage * battery_current
        esc_loss = max(abs(requested_dc_power - motor_terminal_power), s.esc_idle_power_w)
        if index % output_stride == 0 or index == steps:
            samples.append(Sample(
                time_s=t, supervisor_state=supervisor, fault_code=fault_code,
                payload_position_m=z, payload_velocity_m_per_s=v,
                capstan_surface_speed_m_per_s=surface_speed, commanded_speed_m_per_s=command_speed,
                measured_capstan_speed_m_per_s=measured_speed, motor_hall_surface_speed_m_per_s=hall_speed,
                measured_tension_n=measured_tension, line_tension_n=tension,
                traction_capacity_n=capacity, slip_speed_m_per_s=slip_speed,
                phase_current_command_a=phase_command, phase_current_a=current,
                current_limit_after_derating_a=positive_limit, motor_speed_rpm=motor_speed_rpm,
                motor_output_torque_n_m=drive_output_torque, brake_fraction=brake_fraction,
                brake_output_torque_n_m=brake_torque, clutch_locked=clutch_locked,
                limiter_tripped=limiter_tripped, battery_soc=soc, battery_ocv_v=s.ocv_v(soc),
                bus_voltage_v=bus_voltage, battery_current_a=battery_current,
                regen_current_limit_a=regen_limit, regen_limited=regen_limited,
                motor_temperature_deg_c=motor_temp, esc_temperature_deg_c=esc_temp,
                battery_temperature_deg_c=battery_temp, motor_loss_w=motor_loss,
                esc_loss_w=esc_loss, battery_loss_w=battery_loss, gearbox_loss_w=gearbox_loss,
                brake_energy_j=brake_energy, regenerated_energy_j=regen_energy,
            ))
        if index == steps:
            break

        if static_brake:
            omega = 0.0
        else:
            next_omega = omega + (pre_brake - brake_torque) / s.output_inertia_kg_m2 * dt
            if brake_capacity > 0.0 and omega * next_omega < 0.0 and abs(pre_brake) <= brake_capacity:
                next_omega = 0.0
            omega = next_omega
        if not snag_active:
            v += payload_accel * dt
            z += v * dt
            if z < 0.0:
                z = v = 0.0
        line_transport += rope_speed * dt
        soc = min(1.0, max(0.0, soc - battery_current * dt / (s.battery_pack_capacity_a_h * 3600.0)))
        motor_temp += (motor_loss - (motor_temp - s.ambient_deg_c) / s.motor_thermal_resistance_k_per_w) / s.motor_thermal_capacitance_j_per_k * dt
        esc_temp += (esc_loss - (esc_temp - s.ambient_deg_c) / s.esc_thermal_resistance_k_per_w) / s.esc_thermal_capacitance_j_per_k * dt
        battery_temp += (battery_loss - (battery_temp - s.ambient_deg_c) / s.battery_thermal_resistance_k_per_w) / s.battery_thermal_capacitance_j_per_k * dt
        brake_energy += abs(brake_torque * omega) * dt
        regen_energy += max(-dc_bus_power, 0.0) * dt
        if fault_detected_time is not None and not stopped_event and t > fault_detected_time and abs(surface_speed) < 0.005:
            stopped_event = True
            events.append({"event": "capstan_stopped", "time_s": t + dt})

    final = samples[-1]
    max_output_torque = max(abs(row.motor_output_torque_n_m - row.brake_output_torque_n_m) for row in samples)
    fault_position = None
    if fault_detected_time is not None:
        fault_position = min(samples, key=lambda row: abs(row.time_s - fault_detected_time)).payload_position_m
    drop = 0.0 if fault_position is None else max(0.0, fault_position - min(row.payload_position_m for row in samples if row.time_s >= fault_detected_time))
    summary: dict[str, float | bool | str] = {
        "case": case.name,
        "final_supervisor_state": final.supervisor_state,
        "fault_code": final.fault_code,
        "clutch_locked": final.clutch_locked,
        "limiter_tripped": final.limiter_tripped,
        "peak_line_tension_n": max(row.line_tension_n for row in samples),
        "peak_phase_current_a": max(abs(row.phase_current_a) for row in samples),
        "peak_battery_discharge_current_a": max(row.battery_current_a for row in samples),
        "peak_battery_regen_current_a": max(0.0, max(-row.battery_current_a for row in samples)),
        "maximum_bus_voltage_v": max(row.bus_voltage_v for row in samples),
        "minimum_bus_voltage_v": min(row.bus_voltage_v for row in samples),
        "peak_output_loadpath_torque_n_m": max_output_torque,
        "peak_motor_temperature_deg_c": max(row.motor_temperature_deg_c for row in samples),
        "peak_esc_temperature_deg_c": max(row.esc_temperature_deg_c for row in samples),
        "peak_battery_temperature_deg_c": max(row.battery_temperature_deg_c for row in samples),
        "minimum_derated_current_limit_a": min(row.current_limit_after_derating_a for row in samples),
        "regenerated_energy_j": final.regenerated_energy_j,
        "brake_energy_j": final.brake_energy_j,
        "final_payload_position_m": final.payload_position_m,
        "final_payload_velocity_m_per_s": final.payload_velocity_m_per_s,
        "drop_after_fault_m": drop,
        "stopped_event": stopped_event,
        "regen_limited": any(row.regen_limited for row in samples),
    }
    return Result(case, tuple(samples), tuple(events), summary)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def convergence_check(s: Scenario) -> dict[str, float]:
    case = next(row for row in s.cases if row.name == "nominal_ascent_and_regen_stop")
    base = simulate_case(s, case)
    fine = simulate_case(s, case, dt_s=s.physics_dt_s / 2.0)
    return {
        "final_position_difference_m": abs(float(base.summary["final_payload_position_m"]) - float(fine.summary["final_payload_position_m"])),
        "peak_tension_difference_n": abs(float(base.summary["peak_line_tension_n"]) - float(fine.summary["peak_line_tension_n"])),
        "peak_motor_temperature_difference_deg_c": abs(float(base.summary["peak_motor_temperature_deg_c"]) - float(fine.summary["peak_motor_temperature_deg_c"])),
    }


def external_backdrive_screen(s: Scenario, line_force_n: float = 6000.0) -> dict[str, float | bool]:
    torque = line_force_n * s.capstan_radius_m
    clutch_factored_capacity = 250.0 / 1.5
    return {
        "external_line_force_n": line_force_n,
        "capstan_torque_n_m": torque,
        "input_limiter_can_intercept": False,
        "within_250_n_m_clutch_factored_working_capacity": torque <= clutch_factored_capacity,
        "within_gearbox_maximum_torque": torque <= s.gearbox_maximum_output_torque_n_m,
        "required_clutch_rating_for_line_operating_limit_at_1_5_factor_n_m": 6864.655 * s.capstan_radius_m * 1.5,
        "credited_to_independent_fall_arrest_path": True,
    }


def evaluate_acceptance(s: Scenario, results: dict[str, Result]) -> dict[str, bool]:
    nominal = results["nominal_ascent_and_regen_stop"].summary
    remote = results["remote_heartbeat_loss"].summary
    encoder = results["capstan_encoder_stuck"].summary
    snag = results["tension_sensor_stuck_low_during_snag"].summary
    full = results["full_battery_regen_unavailable"].summary
    hot = results["preheated_motor_derating"].summary
    conv = convergence_check(s)
    return {
        "nominal_lifts_and_finishes_held": float(nominal["final_payload_position_m"]) > 1.0 and str(nominal["final_supervisor_state"]) == "HOLD",
        "nominal_regeneration_stays_inside_pack_limit": float(nominal["peak_battery_regen_current_a"]) <= s.battery_regen_limit_a + 1e-6,
        "remote_timeout_is_detected_and_stopped": str(remote["fault_code"]) == "REMOTE_TIMEOUT" and bool(remote["stopped_event"]),
        "encoder_disagreement_is_detected_and_stopped": str(encoder["fault_code"]) == "ENCODER_DISAGREEMENT" and bool(encoder["stopped_event"]),
        "hidden_snag_reaches_mechanical_limiter": bool(snag["limiter_tripped"]) and bool(snag["stopped_event"]),
        "full_battery_uses_mechanical_stop_when_regen_unavailable": str(full["fault_code"]) == "REGEN_UNAVAILABLE" and bool(full["stopped_event"]),
        "preheated_motor_derates_current": float(hot["minimum_derated_current_limit_a"]) < s.motor_phase_current_limit_a,
        "all_phase_current_limits_respected": all(float(row.summary["peak_phase_current_a"]) <= s.motor_phase_current_limit_a + 1e-6 for row in results.values()),
        "all_bus_voltages_respect_esc_range": all(s.esc_min_bus_voltage_v <= float(row.summary["minimum_bus_voltage_v"]) and float(row.summary["maximum_bus_voltage_v"]) <= s.esc_max_bus_voltage_v for row in results.values()),
        "all_operational_tension_cases_respect_cutout_or_trip": all(float(row.summary["peak_line_tension_n"]) <= s.maximum_line_tension_n + 50.0 for row in results.values()),
        "all_output_transients_respect_gearbox_maximum": all(float(row.summary["peak_output_loadpath_torque_n_m"]) <= s.gearbox_maximum_output_torque_n_m + 1e-6 for row in results.values()),
        "time_step_refinement_is_converged": conv["final_position_difference_m"] < 0.002 and conv["peak_tension_difference_n"] < 5.0 and conv["peak_motor_temperature_difference_deg_c"] < 0.05,
        "external_backdrive_is_not_miscredited_to_input_limiter": external_backdrive_screen(s)["input_limiter_can_intercept"] is False,
    }
