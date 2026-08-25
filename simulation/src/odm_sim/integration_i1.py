"""Integration Gate I1: continuous A3 capture to Stage 5 retraction.

This is deliberately a reduced one-line vertical model.  Its job is state
continuity and sequencing, not a claim that the final 3D human system is safe.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

from .stage05_control import Scenario as DriveScenario
from .stage05_control import _battery_state, _derate, load_stage05_scenario


class IntegrationI1Error(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value = float(item["value"])
        actual = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise IntegrationI1Error(f"invalid measurement {key!r}") from exc
    if actual != unit or not math.isfinite(value):
        raise IntegrationI1Error(f"{key!r} must be finite and use {unit!r}")
    return value


@dataclass(frozen=True)
class Case:
    name: str
    fault: str
    fault_time_s: float | None
    initial_output_speed_m_per_s: float | None
    paid_out_length_override_m: float | None
    capstan_mu_override: float | None


@dataclass(frozen=True)
class Handoff:
    terminal_state: str
    receiver_captured: bool
    receiver_qualification_passed: bool
    paid_out_length_m: float
    payout_speed_m_per_s: float
    a3_added_slack_m: float
    a3_output_brake_work_j: float
    a3_proof_load_n: float
    structural_requirement_n: float
    endpoint_horizontal_offset_m: float
    endpoint_vertical_offset_m: float
    recoil_x_m: float
    recoil_y_m: float
    recoil_vx_m_per_s: float
    recoil_vy_m_per_s: float
    shared_tether_stiffness_n_per_m: float


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    a3_summary_path: Path
    stage05_path: Path
    handoff: Handoff
    drive: DriveScenario
    endpoint_path_length_m: float
    continuity_tolerance_m: float
    stopped_speed_tolerance_m_per_s: float
    initial_soc: float
    initial_temperature_deg_c: float
    clutch_request_s: float
    payout_brake_release_s: float
    holding_brake_release_s: float
    pickup_start_s: float
    seat_check_tension_n: float
    seat_check_hold_s: float
    ascent_distance_m: float
    receiver_release_detection_tension_n: float
    duration_s: float
    physics_dt_s: float
    output_interval_s: float
    cases: tuple[Case, ...]

    @property
    def inherited_slack_m(self) -> float:
        return self.handoff.paid_out_length_m - self.endpoint_path_length_m


@dataclass(frozen=True)
class Sample:
    time_s: float
    supervisor_state: str
    fault_code: str
    receiver_keeper_closed: bool
    receiver_qualification_passed: bool
    clutch_locked: bool
    payout_brake_applied: bool
    holding_brake_fraction: float
    paid_out_length_m: float
    inherited_slack_m: float
    remaining_free_slack_m: float
    retrieved_length_m: float
    line_extension_m: float
    line_tension_n: float
    total_vertical_cable_force_n: float
    line_angle_above_horizontal_deg: float
    traction_capacity_n: float
    slip_speed_m_per_s: float
    payload_position_m: float
    payload_velocity_m_per_s: float
    capstan_surface_speed_m_per_s: float
    commanded_speed_m_per_s: float
    motor_speed_rpm: float
    phase_current_a: float
    phase_current_command_a: float
    battery_soc: float
    bus_voltage_v: float
    battery_current_a: float
    motor_temperature_deg_c: float
    esc_temperature_deg_c: float
    battery_temperature_deg_c: float
    limiter_tripped: bool


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[Sample, ...]
    events: tuple[dict[str, float | str], ...]
    summary: dict[str, float | bool | str]


def load_i1_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    sim_root = source.parent.parent
    dep = data["dependencies"]
    a3_path = (sim_root / dep["anchor_a3_summary"]).resolve()
    drive_path = (sim_root / dep["stage_05_scenario"]).resolve()
    a3 = json.loads(a3_path.read_text(encoding="utf-8"))
    row = a3["cases"][dep["anchor_a3_case"]]
    contract, seq, solver = data["handoff_contract"], data["runtime_sequence"], data["solver"]
    required = str(contract["required_a3_terminal_state"])
    if row["terminal_state"] != required:
        raise IntegrationI1Error(f"A3 terminal state must be {required}")
    handoff = Handoff(
        terminal_state=str(row["terminal_state"]),
        receiver_captured=bool(row["captured"]),
        receiver_qualification_passed=bool(row["proof_passed"]),
        paid_out_length_m=float(row["handoff_deployed_tether_length_m"]),
        payout_speed_m_per_s=float(row["handoff_payout_speed_m_per_s"]),
        a3_added_slack_m=float(row["added_slack_after_impact_m"]),
        a3_output_brake_work_j=float(row["output_brake_work_j"]),
        a3_proof_load_n=float(row["proof_load_n"]),
        structural_requirement_n=float(row["structural_anchor_requirement_n"]),
        endpoint_horizontal_offset_m=float(row["handoff_endpoint_horizontal_offset_m"]),
        endpoint_vertical_offset_m=float(row["handoff_endpoint_vertical_offset_m"]),
        recoil_x_m=float(row["handoff_recoil_x_m"]), recoil_y_m=float(row["handoff_recoil_y_m"]),
        recoil_vx_m_per_s=float(row["handoff_recoil_vx_m_per_s"]),
        recoil_vy_m_per_s=float(row["handoff_recoil_vy_m_per_s"]),
        shared_tether_stiffness_n_per_m=float(row["shared_tether_stiffness_n_per_m"]),
    )
    cases = tuple(Case(
        name=name,
        fault=str(case["fault"]),
        fault_time_s=None if case["fault_time_s"] is None else float(case["fault_time_s"]),
        initial_output_speed_m_per_s=None if case["initial_output_speed_m_per_s"] is None else float(case["initial_output_speed_m_per_s"]),
        paid_out_length_override_m=None if case["paid_out_length_override_m"] is None else float(case["paid_out_length_override_m"]),
        capstan_mu_override=None if case["capstan_mu_override"] is None else float(case["capstan_mu_override"]),
    ) for name, case in data["cases"].items())
    result = Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source, a3_summary_path=a3_path,
        stage05_path=drive_path, handoff=handoff, drive=load_stage05_scenario(drive_path),
        endpoint_path_length_m=_m(contract, "endpoint_path_length_at_capture", "m"),
        continuity_tolerance_m=_m(contract, "maximum_length_continuity_error", "m"),
        stopped_speed_tolerance_m_per_s=_m(contract, "maximum_stopped_output_speed", "m_per_s"),
        initial_soc=_m(contract, "initial_battery_state_of_charge", "ratio"),
        initial_temperature_deg_c=_m(contract, "initial_temperature", "degC"),
        clutch_request_s=_m(seq, "clutch_request_time", "s"),
        payout_brake_release_s=_m(seq, "payout_brake_release_time", "s"),
        holding_brake_release_s=_m(seq, "holding_brake_release_time", "s"),
        pickup_start_s=_m(seq, "pickup_start_time", "s"),
        seat_check_tension_n=_m(seq, "seat_check_tension", "N"),
        seat_check_hold_s=_m(seq, "seat_check_hold_time", "s"),
        ascent_distance_m=_m(seq, "initial_ascent_distance", "m"),
        receiver_release_detection_tension_n=_m(seq, "receiver_release_detection_tension", "N"),
        duration_s=_m(seq, "duration", "s"), physics_dt_s=_m(solver, "physics_time_step", "s"),
        output_interval_s=_m(solver, "output_interval", "s"), cases=cases,
    )
    if result.inherited_slack_m <= 0.0:
        raise IntegrationI1Error("A3 handoff must contain positive slack")
    if abs(result.endpoint_path_length_m - handoff.paid_out_length_m + result.inherited_slack_m) > result.continuity_tolerance_m:
        raise IntegrationI1Error("endpoint length arithmetic does not close")
    if abs(result.endpoint_path_length_m - math.hypot(handoff.endpoint_horizontal_offset_m, handoff.endpoint_vertical_offset_m)) > result.continuity_tolerance_m:
        raise IntegrationI1Error("A3 endpoint vector does not match its chord length")
    if abs(handoff.shared_tether_stiffness_n_per_m - result.drive.line_stiffness_n_per_m) > 1e-9:
        raise IntegrationI1Error("A2/A3 and Stage 5 must use the same tether stiffness at I1")
    return result


def _capacity(d: DriveScenario, mu: float) -> float:
    return d.tail_tension_n * math.exp(mu * 2.0 * math.pi * d.capstan_wraps)


def _add_event(events: list[dict[str, float | str]], event: str, t: float) -> None:
    if not events or events[-1]["event"] != event:
        events.append({"event": event, "time_s": t})


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    d = s.drive
    dt = s.physics_dt_s if dt_s is None else dt_s
    if dt <= 0.0 or abs(s.duration_s / dt - round(s.duration_s / dt)) > 1e-8:
        raise IntegrationI1Error("time step must divide duration")
    control_stride = round(d.controller_period_s / dt)
    output_stride = round(s.output_interval_s / dt)
    if control_stride < 1 or abs(control_stride * dt - d.controller_period_s) > 1e-10:
        raise IntegrationI1Error("time step must divide controller period")
    if output_stride < 1 or abs(output_stride * dt - s.output_interval_s) > 1e-10:
        raise IntegrationI1Error("time step must divide output interval")

    paid_start = s.handoff.paid_out_length_m if case.paid_out_length_override_m is None else case.paid_out_length_override_m
    speed_start = s.handoff.payout_speed_m_per_s if case.initial_output_speed_m_per_s is None else case.initial_output_speed_m_per_s
    inherited_slack = paid_start - s.endpoint_path_length_m
    mu = d.capstan_mu if case.capstan_mu_override is None else case.capstan_mu_override
    capacity = _capacity(d, mu)
    anchor_dx = s.handoff.endpoint_horizontal_offset_m
    anchor_dy = s.handoff.endpoint_vertical_offset_m
    initial_distance = math.hypot(anchor_dx, anchor_dy)
    initial_vertical_direction = anchor_dy / initial_distance
    omega = speed_start / d.capstan_radius_m
    z = v = retrieved = current = integral = command_speed = 0.0
    soc = s.initial_soc
    motor_temp = esc_temp = battery_temp = s.initial_temperature_deg_c
    state, fault = "HANDOFF_VERIFY", "NONE"
    keeper_closed = s.handoff.receiver_captured and case.fault != "keeper_missing"
    qualified = s.handoff.receiver_qualification_passed
    clutch_locked = limiter_tripped = False
    seat_start: float | None = None
    line_contact_time: float | None = None
    seat_complete: float | None = None
    liftoff_time: float | None = None
    hold_time: float | None = None
    settle_start: float | None = None
    settle_good_time = 0.0
    remote_fault_time: float | None = None
    overload_time = 0.0
    phase_command = 0.0
    events: list[dict[str, float | str]] = [{"event": "a3_state_loaded_without_reset", "time_s": 0.0}]
    samples: list[Sample] = []

    length_error = paid_start - s.handoff.paid_out_length_m
    if not keeper_closed:
        fault = "KEEPER_STATE_INVALID"
    elif not qualified:
        fault = "RECEIVER_QUALIFICATION_MISSING"
    elif abs(length_error) > s.continuity_tolerance_m:
        fault = "HANDOFF_LENGTH_DISCONTINUITY"
    elif abs(speed_start) > s.stopped_speed_tolerance_m_per_s:
        fault = "HANDOFF_OUTPUT_MOVING"
    elif 2.0 * capacity * initial_vertical_direction < d.moving_mass_kg * d.gravity_m_per_s2:
        fault = "TRACTION_CAPACITY_BELOW_STATIC_LOAD"
    if fault != "NONE":
        state = "FAULT_STOP"
        events.append({"event": f"fault_{fault}", "time_s": 0.0})

    steps = round(s.duration_s / dt)
    last_state = state
    for index in range(steps + 1):
        t = index * dt
        surface_speed = omega * d.capstan_radius_m
        motor_speed = omega * d.total_ratio
        motor_rpm = motor_speed * 60.0 / (2.0 * math.pi)
        current_distance = math.hypot(anchor_dx, anchor_dy - z)
        vertical_direction = (anchor_dy - z) / current_distance
        extension = retrieved - inherited_slack + (current_distance - initial_distance)
        relative_speed = surface_speed - vertical_direction * v
        if extension < 0.0 or not keeper_closed:
            tension, rope_speed, slip_speed = 0.0, surface_speed, 0.0
        else:
            trial = max(0.0, d.line_stiffness_n_per_m * extension + d.line_damping_n_s_per_m * relative_speed)
            if trial <= capacity:
                tension, rope_speed, slip_speed = trial, surface_speed, 0.0
            else:
                tension = capacity
                rope_speed = v + (capacity - d.line_stiffness_n_per_m * extension) / d.line_damping_n_s_per_m
                slip_speed = surface_speed - rope_speed

        if index % control_stride == 0:
            if case.fault == "remote_loss" and case.fault_time_s is not None and t >= case.fault_time_s + d.heartbeat_timeout_s and fault == "NONE":
                fault, remote_fault_time = "REMOTE_TIMEOUT", t
            if case.fault == "receiver_release" and seat_start is not None and tension >= s.receiver_release_detection_tension_n and keeper_closed:
                keeper_closed = False
                fault = "KEEPER_OPEN_UNDER_LOAD"
                events.append({"event": "receiver_keeper_opened", "time_s": t})
            if tension > d.tension_soft_limit_n and fault == "NONE":
                fault = "TENSION_SOFT_LIMIT"
            if abs(motor_rpm) > d.motor_speed_limit_rpm and fault == "NONE":
                fault = "OVERSPEED"
            if fault != "NONE":
                state = "FAULT_STOP"
                if not any(row["event"] == f"fault_{fault}" for row in events):
                    events.append({"event": f"fault_{fault}", "time_s": t})
            else:
                if not clutch_locked and t >= s.clutch_request_s:
                    if abs(omega) <= d.clutch_engagement_speed_limit_rad_per_s:
                        clutch_locked = True
                        events.append({"event": "clutch_verified_locked", "time_s": t})
                    else:
                        fault, state = "CLUTCH_SPEED_INTERLOCK", "FAULT_STOP"
                        events.append({"event": "fault_CLUTCH_SPEED_INTERLOCK", "time_s": t})
                if fault == "NONE":
                    if t < s.clutch_request_s:
                        state = "HANDOFF_VERIFY"
                    elif t < s.payout_brake_release_s:
                        state = "CLUTCH_VERIFY"
                    elif t < s.holding_brake_release_s:
                        state = "PAYOUT_BRAKE_RELEASE"
                    elif t < s.pickup_start_s:
                        state = "HOLDING_BRAKE_RELEASE"
                    elif line_contact_time is None:
                        state = "SLACK_PICKUP"
                        if tension >= 50.0:
                            line_contact_time = t
                            command_speed = min(command_speed, 0.010)
                            integral = 0.0
                            state = "SEAT_APPROACH"
                            events.append({"event": "slack_removed_line_contact", "time_s": t})
                    elif seat_start is None:
                        state = "SEAT_APPROACH"
                        if 0.90 * s.seat_check_tension_n <= tension <= 1.10 * s.seat_check_tension_n and abs(surface_speed) <= 0.012 and z <= 1e-5:
                            seat_start = t
                            state = "SEAT_CHECK"
                            events.append({"event": "actual_line_seat_load_reached", "time_s": t})
                    elif seat_complete is None:
                        state = "SEAT_CHECK"
                        if t >= seat_start + s.seat_check_hold_s:
                            seat_complete = t
                            state = "INITIAL_ASCENT"
                            integral = 0.0
                            events.append({"event": "seat_check_passed", "time_s": t})
                    elif hold_time is not None:
                        state = "HOLD"
                    elif settle_start is None and z < s.ascent_distance_m:
                        state = "INITIAL_ASCENT"
                    else:
                        if settle_start is None:
                            settle_start = t
                            integral = 0.0
                            events.append({"event": "target_height_first_crossing", "time_s": t})
                        state = "POSITION_SETTLE"
                        settled = abs(z - s.ascent_distance_m) <= 0.005 and abs(v) <= 0.01 and abs(surface_speed) <= 0.01
                        settle_good_time = settle_good_time + d.controller_period_s if settled else 0.0
                        if settle_good_time >= 0.20:
                            hold_time = t
                            state = "HOLD"
                            events.append({"event": "initial_ascent_complete", "time_s": t})
            if state != last_state:
                events.append({"event": f"state_{state}", "time_s": t})
                last_state = state

            requested = 0.0
            if state == "SLACK_PICKUP":
                requested = d.pickup_speed_m_per_s
            elif state in ("SEAT_APPROACH", "SEAT_CHECK"):
                # Low-gain tension trim; this is a 300 N connectivity check, not proof.
                requested = max(-0.015, min(0.015, 0.000025 * (s.seat_check_tension_n - tension)))
            elif state == "INITIAL_ASCENT":
                requested = d.nominal_ascent_speed_m_per_s
            elif state == "POSITION_SETTLE":
                requested = max(-0.08, min(0.08, 0.8 * (s.ascent_distance_m - z)))
            max_change = d.speed_slew_m_per_s2 * d.controller_period_s
            command_speed += max(-max_change, min(max_change, requested - command_speed))
            if state in ("SLACK_PICKUP", "SEAT_APPROACH", "SEAT_CHECK", "INITIAL_ASCENT", "POSITION_SETTLE"):
                error = command_speed - surface_speed
                integral = max(-d.integral_limit_a, min(d.integral_limit_a, integral + d.speed_ki_a_per_m * error * d.controller_period_s))
                feedforward = 0.0
                if state in ("SEAT_APPROACH", "SEAT_CHECK"):
                    feedforward = (s.seat_check_tension_n * d.capstan_radius_m /
                                   (d.total_ratio * d.gearbox_motoring_efficiency * d.motor_kt_n_m_per_a) + d.motor_no_load_current_a)
                elif state in ("INITIAL_ASCENT", "POSITION_SETTLE") or tension > 300.0:
                    required_line_tension = d.moving_mass_kg * d.gravity_m_per_s2 / (2.0 * max(vertical_direction, 1e-6))
                    feedforward = (required_line_tension * d.capstan_radius_m /
                                   (d.total_ratio * d.gearbox_motoring_efficiency * d.motor_kt_n_m_per_a) + d.motor_no_load_current_a)
                phase_command = feedforward + d.speed_kp_a_per_m_per_s * error + integral
            else:
                phase_command = 0.0

        motor_derate = _derate(motor_temp, d.motor_derate_start_deg_c, d.motor_shutdown_deg_c)
        esc_derate = _derate(esc_temp, d.esc_derate_start_deg_c, d.esc_shutdown_deg_c)
        positive_limit = d.motor_phase_current_limit_a * min(motor_derate, esc_derate)
        phase_command = max(-d.motor_brake_current_limit_a, min(positive_limit, phase_command))
        if state in ("FAULT_STOP", "HOLD") or not clutch_locked:
            phase_command = 0.0
        current += (phase_command - current) / d.current_loop_tau_s * dt
        effective_current = math.copysign(max(abs(current) - d.motor_no_load_current_a, 0.0), current) if abs(current) > 1e-12 else 0.0
        motor_torque = d.motor_kt_n_m_per_a * effective_current
        drive_torque = motor_torque * d.total_ratio * d.gearbox_motoring_efficiency if motor_torque >= 0.0 else motor_torque * d.total_ratio / d.gearbox_backdrive_efficiency
        input_torque = abs(motor_torque)
        overload_time = overload_time + dt if input_torque > d.limiter_input_setting_n_m else 0.0
        if overload_time >= d.limiter_trip_delay_s and not limiter_tripped:
            limiter_tripped, fault, state = True, "TORQUE_LIMITER_TRIP", "FAULT_STOP"
            events.append({"event": "fault_TORQUE_LIMITER_TRIP", "time_s": t})
            drive_torque = 0.0

        payout_brake = t < s.payout_brake_release_s
        if t < s.holding_brake_release_s:
            holding_fraction = 1.0
        elif t < s.pickup_start_s:
            holding_fraction = 1.0 - (t - s.holding_brake_release_s) / (s.pickup_start_s - s.holding_brake_release_s)
        elif state in ("FAULT_STOP", "HOLD"):
            trigger = remote_fault_time if remote_fault_time is not None else t
            holding_fraction = min(1.0, max(0.0, (t - trigger) / max(d.brake_application_time_s, dt))) if state == "FAULT_STOP" else 1.0
        else:
            holding_fraction = 0.0
        brake_capacity = holding_fraction * d.brake_output_torque_n_m
        load_torque = tension * d.capstan_radius_m
        pre_brake = drive_torque - load_torque
        static_brake = abs(omega) < 1e-5 and abs(pre_brake) <= brake_capacity
        brake_torque = pre_brake if static_brake else (math.copysign(brake_capacity, omega if abs(omega) >= 1e-5 else pre_brake) if brake_capacity > 0.0 else 0.0)

        motor_mech_power = motor_torque * motor_speed
        motor_loss = d.motor_resistance_ohm * current * current
        motor_terminal = motor_mech_power + motor_loss
        per_axis_requested_dc = motor_terminal / d.esc_efficiency + d.esc_idle_power_w if motor_terminal >= 0.0 else motor_terminal * d.esc_efficiency + d.esc_idle_power_w
        requested_dc = 2.0 * per_axis_requested_dc
        battery_current, bus_voltage, _, _ = _battery_state(d, soc, requested_dc)
        battery_loss = d.battery_resistance_ohm * battery_current * battery_current
        esc_loss = max(abs(per_axis_requested_dc - motor_terminal), d.esc_idle_power_w)

        free_slack = max(0.0, -extension)
        if index % output_stride == 0 or index == steps:
            samples.append(Sample(
                time_s=t, supervisor_state=state, fault_code=fault,
                receiver_keeper_closed=keeper_closed, receiver_qualification_passed=qualified,
                clutch_locked=clutch_locked, payout_brake_applied=payout_brake,
                holding_brake_fraction=holding_fraction, paid_out_length_m=paid_start - retrieved,
                inherited_slack_m=inherited_slack, remaining_free_slack_m=free_slack,
                retrieved_length_m=retrieved, line_extension_m=max(0.0, extension),
                line_tension_n=tension, total_vertical_cable_force_n=2.0 * tension * vertical_direction,
                line_angle_above_horizontal_deg=math.degrees(math.asin(vertical_direction)),
                traction_capacity_n=capacity, slip_speed_m_per_s=slip_speed,
                payload_position_m=z, payload_velocity_m_per_s=v,
                capstan_surface_speed_m_per_s=surface_speed, commanded_speed_m_per_s=command_speed,
                motor_speed_rpm=motor_rpm, phase_current_a=current, phase_current_command_a=phase_command,
                battery_soc=soc, bus_voltage_v=bus_voltage, battery_current_a=battery_current,
                motor_temperature_deg_c=motor_temp, esc_temperature_deg_c=esc_temp,
                battery_temperature_deg_c=battery_temp, limiter_tripped=limiter_tripped,
            ))
        if index == steps:
            break

        if static_brake or payout_brake:
            omega = 0.0
        else:
            next_omega = omega + (pre_brake - brake_torque) / d.output_inertia_kg_m2 * dt
            if brake_capacity > 0.0 and omega * next_omega < 0.0 and abs(pre_brake) <= brake_capacity:
                next_omega = 0.0
            omega = next_omega
        payload_accel = (2.0 * tension * vertical_direction - d.moving_mass_kg * d.gravity_m_per_s2) / d.moving_mass_kg
        if z <= 0.0 and v <= 0.0 and payload_accel <= 0.0:
            z = v = payload_accel = 0.0
        v += payload_accel * dt
        z += v * dt
        if z < 0.0:
            z = v = 0.0
        if liftoff_time is None and z > 1e-5:
            liftoff_time = t + dt
            events.append({"event": "payload_liftoff", "time_s": t + dt})
        retrieved += rope_speed * dt
        soc = min(1.0, max(0.0, soc - battery_current * dt / (d.battery_pack_capacity_a_h * 3600.0)))
        motor_temp += (motor_loss - (motor_temp - d.ambient_deg_c) / d.motor_thermal_resistance_k_per_w) / d.motor_thermal_capacitance_j_per_k * dt
        esc_temp += (esc_loss - (esc_temp - d.ambient_deg_c) / d.esc_thermal_resistance_k_per_w) / d.esc_thermal_capacitance_j_per_k * dt
        battery_temp += (battery_loss - (battery_temp - d.ambient_deg_c) / d.battery_thermal_resistance_k_per_w) / d.battery_thermal_capacitance_j_per_k * dt

    peak_tension = max(row.line_tension_n for row in samples)
    summary: dict[str, float | bool | str] = {
        "case": case.name, "final_supervisor_state": samples[-1].supervisor_state,
        "fault_code": samples[-1].fault_code, "handoff_paid_out_length_m": paid_start,
        "source_handoff_paid_out_length_m": s.handoff.paid_out_length_m,
        "length_continuity_error_m": length_error, "inherited_slack_m": inherited_slack,
        "a3_added_slack_m": s.handoff.a3_added_slack_m,
        "initial_output_speed_m_per_s": speed_start, "receiver_qualification_carried_across": qualified,
        "mirrored_axes": 2.0,
        "anchor_horizontal_offset_each_m": anchor_dx,
        "anchor_vertical_offset_each_m": anchor_dy,
        "initial_line_angle_above_horizontal_deg": math.degrees(math.atan2(anchor_dy, anchor_dx)),
        "initial_static_tension_required_each_n": d.moving_mass_kg * d.gravity_m_per_s2 / (2.0 * initial_vertical_direction),
        "initial_recoil_x_m": s.handoff.recoil_x_m, "initial_recoil_y_m": s.handoff.recoil_y_m,
        "initial_recoil_vx_m_per_s": s.handoff.recoil_vx_m_per_s,
        "initial_recoil_vy_m_per_s": s.handoff.recoil_vy_m_per_s,
        "seat_check_completed": seat_complete is not None, "seat_check_time_s": -1.0 if seat_complete is None else seat_complete,
        "liftoff_time_s": -1.0 if liftoff_time is None else liftoff_time,
        "initial_ascent_complete": hold_time is not None, "initial_ascent_complete_time_s": -1.0 if hold_time is None else hold_time,
        "final_payload_position_m": samples[-1].payload_position_m,
        "final_retrieved_length_m": samples[-1].retrieved_length_m,
        "final_remaining_slack_m": samples[-1].remaining_free_slack_m,
        "peak_line_tension_n": peak_tension,
        "peak_total_vertical_cable_force_n": max(row.total_vertical_cable_force_n for row in samples),
        "peak_phase_current_a": max(abs(row.phase_current_a) for row in samples),
        "peak_battery_current_a": max(row.battery_current_a for row in samples),
        "minimum_bus_voltage_v": min(row.bus_voltage_v for row in samples),
        "peak_motor_temperature_deg_c": max(row.motor_temperature_deg_c for row in samples),
        "traction_capacity_n": capacity, "limiter_tripped": limiter_tripped,
        "a3_prescribed_proof_load_n": s.handoff.a3_proof_load_n,
        "runtime_stationary_check_target_n": s.seat_check_tension_n,
        "structural_requirement_n": s.handoff.structural_requirement_n,
        "structural_requirement_demonstrated": False,
    }
    return Result(case, tuple(samples), tuple(events), summary)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def convergence_check(s: Scenario) -> dict[str, float]:
    case = next(row for row in s.cases if row.name == "nominal_continuous_handoff")
    base = simulate_case(s, case)
    fine = simulate_case(s, case, dt_s=s.physics_dt_s / 2.0)
    return {
        "final_position_difference_m": abs(float(base.summary["final_payload_position_m"]) - float(fine.summary["final_payload_position_m"])),
        "peak_tension_difference_n": abs(float(base.summary["peak_line_tension_n"]) - float(fine.summary["peak_line_tension_n"])),
        "seat_check_time_difference_s": abs(float(base.summary["seat_check_time_s"]) - float(fine.summary["seat_check_time_s"])),
    }


def proof_interpretation(s: Scenario) -> dict[str, float | bool | str]:
    weight = s.drive.moving_mass_kg * s.drive.gravity_m_per_s2
    ux = s.handoff.endpoint_horizontal_offset_m / s.endpoint_path_length_m
    uy = s.handoff.endpoint_vertical_offset_m / s.endpoint_path_length_m
    proof_vertical = s.handoff.a3_proof_load_n * uy
    remaining_normal = max(weight - proof_vertical, 1e-9)
    return {
        "payload_weight_n": weight,
        "a3_prescribed_proof_n": s.handoff.a3_proof_load_n,
        "runtime_seat_check_n": s.seat_check_tension_n,
        "anchor_angle_above_horizontal_deg": math.degrees(math.asin(uy)),
        "one_side_proof_horizontal_force_n": s.handoff.a3_proof_load_n * ux,
        "one_side_proof_vertical_force_n": proof_vertical,
        "minimum_ground_friction_coefficient_for_unrestrained_one_side_proof": s.handoff.a3_proof_load_n * ux / remaining_normal,
        "simultaneous_two_side_proof_would_lift": 2.0 * proof_vertical > weight,
        "decision": "retain A3 proof as offline restrained qualification; use a low-load runtime seat check and actual line force during symmetric lift",
    }


def evaluate_acceptance(s: Scenario, results: dict[str, Result]) -> dict[str, bool]:
    nominal = results["nominal_continuous_handoff"].summary
    moving = results["moving_output_rejected"].summary
    keeper = results["keeper_state_missing"].summary
    reset = results["manual_slack_reset_rejected"].summary
    remote = results["remote_loss_during_pickup"].summary
    release = results["receiver_releases_during_seat_check"].summary
    traction = results["insufficient_capstan_traction"].summary
    conv = convergence_check(s)
    return {
        "exact_a3_paid_out_length_is_loaded": abs(float(nominal["length_continuity_error_m"])) <= s.continuity_tolerance_m,
        "a3_slack_is_not_reset": abs(float(nominal["inherited_slack_m"]) - s.inherited_slack_m) <= s.continuity_tolerance_m,
        "nominal_sequence_seats_lifts_and_holds": bool(nominal["seat_check_completed"]) and bool(nominal["initial_ascent_complete"]) and str(nominal["final_supervisor_state"]) == "HOLD",
        "nominal_respects_operating_limits": float(nominal["peak_line_tension_n"]) <= s.drive.maximum_line_tension_n and float(nominal["peak_phase_current_a"]) <= s.drive.motor_phase_current_limit_a,
        "moving_output_is_rejected_before_clutch": str(moving["fault_code"]) == "HANDOFF_OUTPUT_MOVING",
        "missing_keeper_state_blocks_retraction": str(keeper["fault_code"]) == "KEEPER_STATE_INVALID",
        "manual_length_reset_is_detected": str(reset["fault_code"]) == "HANDOFF_LENGTH_DISCONTINUITY",
        "remote_loss_stops_before_liftoff": str(remote["fault_code"]) == "REMOTE_TIMEOUT" and float(remote["final_payload_position_m"]) < 0.001,
        "keeper_release_under_load_is_detected": str(release["fault_code"]) == "KEEPER_OPEN_UNDER_LOAD",
        "insufficient_traction_is_rejected_preflight": str(traction["fault_code"]) == "TRACTION_CAPACITY_BELOW_STATIC_LOAD",
        "runtime_check_is_not_misrepresented_as_structural_proof": s.seat_check_tension_n < s.handoff.a3_proof_load_n and not bool(nominal["structural_requirement_demonstrated"]),
        "time_step_refinement_is_converged": conv["final_position_difference_m"] < 0.003 and conv["peak_tension_difference_n"] < 10.0 and conv["seat_check_time_difference_s"] < 0.01,
    }
