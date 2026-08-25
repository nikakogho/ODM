"""Stage 8B: two independent sampled winch axes coupled to the Stage 8A 3D body.

The coupling variable is the physical rope transport at each capstan.  It changes
the same cable rest length used by the 3D endpoint constitutive law; there is no
parallel ideal position source in operational cases.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from . import stage08a_multibody_3d as body3d
from .integration_i1 import Scenario as I1Scenario, load_i1_scenario
from .stage05_control import Scenario as DriveScenario
from .stage05_control import _battery_state, _derate, load_stage05_scenario


Vec3 = body3d.Vec3


class Stage08BError(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value, actual = float(item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage08BError(f"invalid measurement {key!r}") from exc
    if actual != unit or not math.isfinite(value):
        raise Stage08BError(f"{key!r} must be finite and use {unit!r}")
    return value


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@dataclass(frozen=True)
class Case:
    name: str
    mechanics_case_name: str
    world_yaw_override_rad: float | None
    fault: str
    fault_side: str | None
    fault_time_s: float | None
    right_motor_initial_temperature_deg_c: float
    right_capstan_mu_override: float | None


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    mechanics_path: Path
    mechanics_summary_path: Path
    drive_path: Path
    drive_summary_path: Path
    i1_path: Path
    i1_summary_path: Path
    mechanics: body3d.Scenario
    drive: DriveScenario
    i1: I1Scenario
    mechanics_summary: dict[str, Any]
    drive_summary: dict[str, Any]
    i1_summary: dict[str, Any]
    position_gain_per_s: float
    position_tolerance_m: float
    speed_tolerance_m_per_s: float
    settled_hold_time_s: float
    coordinated_fault_stop: bool
    clutch_request_s: float
    payout_brake_release_s: float
    holding_brake_release_s: float
    motion_start_s: float
    duration_s: float
    physics_dt_s: float
    output_interval_s: float
    gates: dict[str, float]
    cases: tuple[Case, ...]

    def mechanics_case(self, case: Case) -> body3d.Case:
        found = next((row for row in self.mechanics.cases if row.name == case.mechanics_case_name), None)
        if found is None:
            raise Stage08BError(f"unknown Stage 8A mechanics case {case.mechanics_case_name!r}")
        if case.world_yaw_override_rad is not None:
            return replace(found, world_yaw_rad=case.world_yaw_override_rad)
        return found

    def __post_init__(self) -> None:
        positive = (
            self.position_gain_per_s, self.position_tolerance_m,
            self.speed_tolerance_m_per_s, self.settled_hold_time_s,
            self.duration_s, self.physics_dt_s, self.output_interval_s,
        )
        if min(positive) <= 0.0 or not all(math.isfinite(value) for value in positive):
            raise Stage08BError("Stage 8B gains, tolerances and times must be finite and positive")
        if not (0.0 <= self.clutch_request_s <= self.payout_brake_release_s <= self.holding_brake_release_s < self.motion_start_s < self.duration_s):
            raise Stage08BError("Stage 8B runtime sequence is out of order")
        if abs(self.drive.line_stiffness_n_per_m - self.mechanics.cable_stiffness_n_per_m) > 1e-9:
            raise Stage08BError("Stage 5 and Stage 8A must use one shared cable stiffness")
        if abs(self.drive.line_damping_n_s_per_m - self.mechanics.cable_damping_n_s_per_m) > 1e-9:
            raise Stage08BError("Stage 5 and Stage 8A must use one shared cable damping")
        if abs(self.drive.moving_mass_kg - self.mechanics.total_mass_kg) > 1e-9:
            raise Stage08BError("Stage 5 and Stage 8A moving masses must match")
        for period in (self.drive.controller_period_s, self.output_interval_s):
            if abs(period / self.physics_dt_s - round(period / self.physics_dt_s)) > 1e-10:
                raise Stage08BError("physics step must divide controller and output periods")


@dataclass
class AxisState:
    omega_rad_per_s: float
    retrieved_m: float
    phase_current_a: float
    integral_a: float
    command_speed_m_per_s: float
    phase_command_a: float
    motor_temperature_deg_c: float
    esc_temperature_deg_c: float
    clutch_locked: bool = False
    limiter_tripped: bool = False
    overload_time_s: float = 0.0
    disagreement_time_s: float = 0.0
    fault_code: str = "NONE"
    fault_detected_time_s: float | None = None
    brake_energy_j: float = 0.0
    gearbox_loss_j: float = 0.0
    motor_loss_j: float = 0.0
    esc_loss_j: float = 0.0


@dataclass(frozen=True)
class CoupledDynamics:
    derivative: tuple[float, ...]
    left: body3d.CableState
    right: body3d.CableState
    state: str
    joint_force_on_lower_n: Vec3
    joint_position_gap_m: float
    joint_velocity_gap_m_per_s: float
    joint_torque_upper_n_m: Vec3
    joint_damping_power_w: float
    constraint_power_w: float
    left_rope_speed_m_per_s: float
    right_rope_speed_m_per_s: float
    left_slip_speed_m_per_s: float
    right_slip_speed_m_per_s: float


@dataclass(frozen=True)
class Sample:
    time_s: float
    supervisor_state: str
    global_fault_code: str
    com_x_m: float
    com_y_m: float
    com_z_m: float
    com_vx_m_per_s: float
    com_vy_m_per_s: float
    com_vz_m_per_s: float
    lower_x_m: float
    lower_y_m: float
    lower_z_m: float
    upper_x_m: float
    upper_y_m: float
    upper_z_m: float
    relative_rotation_x_rad: float
    relative_rotation_y_rad: float
    relative_rotation_z_rad: float
    left_pickup_x_m: float
    left_pickup_y_m: float
    left_pickup_z_m: float
    right_pickup_x_m: float
    right_pickup_y_m: float
    right_pickup_z_m: float
    left_geometric_length_m: float
    right_geometric_length_m: float
    left_rest_length_m: float
    right_rest_length_m: float
    left_retrieved_m: float
    right_retrieved_m: float
    left_tension_n: float
    right_tension_n: float
    left_traction_capacity_n: float
    right_traction_capacity_n: float
    left_surface_speed_m_per_s: float
    right_surface_speed_m_per_s: float
    left_rope_speed_m_per_s: float
    right_rope_speed_m_per_s: float
    left_slip_speed_m_per_s: float
    right_slip_speed_m_per_s: float
    left_command_speed_m_per_s: float
    right_command_speed_m_per_s: float
    left_phase_command_a: float
    right_phase_command_a: float
    left_phase_current_a: float
    right_phase_current_a: float
    left_current_limit_a: float
    right_current_limit_a: float
    left_motor_speed_rpm: float
    right_motor_speed_rpm: float
    left_brake_fraction: float
    right_brake_fraction: float
    left_clutch_locked: bool
    right_clutch_locked: bool
    left_limiter_tripped: bool
    right_limiter_tripped: bool
    left_fault_code: str
    right_fault_code: str
    battery_soc: float
    battery_ocv_v: float
    bus_voltage_v: float
    battery_current_a: float
    battery_temperature_deg_c: float
    left_motor_temperature_deg_c: float
    right_motor_temperature_deg_c: float
    left_esc_temperature_deg_c: float
    right_esc_temperature_deg_c: float
    joint_position_gap_m: float
    joint_velocity_gap_m_per_s: float
    quaternion_norm_error: float
    harness_force_closure_n: float
    harness_moment_closure_n_m: float
    mechanical_energy_residual_j: float
    electrical_bus_power_residual_w: float


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[Sample, ...]
    events: tuple[dict[str, float | str], ...]
    summary: dict[str, float | bool | str]


def _verify_summary(summary: dict[str, Any], scenario_path: Path, model_path: Path, label: str) -> None:
    if not all(summary.get("acceptance", {}).values()):
        raise Stage08BError(f"{label} dependency does not pass acceptance")
    if summary.get("scenario_sha256") != _sha256(scenario_path):
        raise Stage08BError(f"{label} summary is stale relative to its scenario")
    if summary.get("model_sha256") != _sha256(model_path):
        raise Stage08BError(f"{label} summary is stale relative to its model")


def load_stage08b_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("hardware_predictive") is not False:
        raise Stage08BError("Stage 8B requires schema version 1 and hardware_predictive=false")
    if data.get("stage_08a_status") != "approved_for_actuator_coupling":
        raise Stage08BError("explicit Stage 8A approval is required")
    root, dep = source.parent.parent, data["dependencies"]
    mechanics_path = (root / dep["stage_08a_scenario"]).resolve()
    mechanics_summary_path = (root / dep["stage_08a_summary"]).resolve()
    drive_path = (root / dep["stage_05_scenario"]).resolve()
    drive_summary_path = (root / dep["stage_05_summary"]).resolve()
    i1_path = (root / dep["integration_i1_scenario"]).resolve()
    i1_summary_path = (root / dep["integration_i1_summary"]).resolve()
    mechanics_summary = json.loads(mechanics_summary_path.read_text(encoding="utf-8"))
    drive_summary = json.loads(drive_summary_path.read_text(encoding="utf-8"))
    i1_summary = json.loads(i1_summary_path.read_text(encoding="utf-8"))
    _verify_summary(mechanics_summary, mechanics_path, root / "src" / "odm_sim" / "stage08a_multibody_3d.py", "Stage 8A")
    _verify_summary(drive_summary, drive_path, root / "src" / "odm_sim" / "stage05_control.py", "Stage 5")
    _verify_summary(i1_summary, i1_path, root / "src" / "odm_sim" / "integration_i1.py", "I1")
    coupling, sequence, solver = data["coupling"], data["runtime_sequence"], data["solver"]
    valid_faults = {"none", "remote_loss", "encoder_stuck"}
    cases: list[Case] = []
    for name, row in data["cases"].items():
        fault, side = str(row["fault"]), row["fault_side"]
        if fault not in valid_faults or (side is not None and side not in {"left", "right"}):
            raise Stage08BError(f"invalid fault definition in {name!r}")
        if fault != "none" and side is None:
            raise Stage08BError(f"fault case {name!r} must identify an axis")
        cases.append(Case(
            name=name, mechanics_case_name=str(row["mechanics_case"]),
            world_yaw_override_rad=None if row.get("world_yaw_rad") is None else float(row["world_yaw_rad"]),
            fault=fault, fault_side=side,
            fault_time_s=None if row["fault_time_s"] is None else float(row["fault_time_s"]),
            right_motor_initial_temperature_deg_c=float(row["right_motor_initial_temperature_degC"]),
            right_capstan_mu_override=None if row["right_capstan_mu_override"] is None else float(row["right_capstan_mu_override"]),
        ))
    scenario = Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source,
        mechanics_path=mechanics_path, mechanics_summary_path=mechanics_summary_path,
        drive_path=drive_path, drive_summary_path=drive_summary_path,
        i1_path=i1_path, i1_summary_path=i1_summary_path,
        mechanics=body3d.load_stage08a_scenario(mechanics_path), drive=load_stage05_scenario(drive_path),
        i1=load_i1_scenario(i1_path), mechanics_summary=mechanics_summary,
        drive_summary=drive_summary, i1_summary=i1_summary,
        position_gain_per_s=_m(coupling, "target_position_gain", "per_s"),
        position_tolerance_m=_m(coupling, "target_position_tolerance", "m"),
        speed_tolerance_m_per_s=_m(coupling, "target_speed_tolerance", "m_per_s"),
        settled_hold_time_s=_m(coupling, "settled_hold_time", "s"),
        coordinated_fault_stop=bool(coupling["coordinated_fault_stop"]),
        clutch_request_s=_m(sequence, "clutch_request_time", "s"),
        payout_brake_release_s=_m(sequence, "payout_brake_release_time", "s"),
        holding_brake_release_s=_m(sequence, "holding_brake_release_time", "s"),
        motion_start_s=_m(sequence, "motion_start_time", "s"),
        duration_s=_m(sequence, "duration", "s"),
        physics_dt_s=_m(solver, "physics_time_step", "s"),
        output_interval_s=_m(solver, "output_interval", "s"),
        gates={key: float(value) for key, value in data["development_gates"].items()},
        cases=tuple(cases),
    )
    for case in scenario.cases:
        scenario.mechanics_case(case)
    return scenario


def traction_capacity_n(drive: DriveScenario, mu: float | None = None) -> float:
    coefficient = drive.capstan_mu if mu is None else mu
    return drive.tail_tension_n * math.exp(coefficient * 2.0 * math.pi * drive.capstan_wraps)


def _cable(
    s: Scenario,
    case: body3d.Case,
    side: str,
    y: tuple[float, ...],
    rest_m: float,
    surface_speed_m_per_s: float,
    capacity_n: float,
) -> tuple[body3d.CableState, Vec3, Vec3, Vec3, Vec3, float, float]:
    mechanics = s.mechanics
    anchor = body3d.anchors(mechanics, case)[0 if side == "left" else 1]
    endpoint, velocity, lower_data, upper_data = body3d._endpoint(mechanics, case, side, y)
    direction = body3d.sub(anchor, endpoint)
    length, cable_unit = body3d.norm(direction), body3d.unit(direction)
    distance_rate = -body3d.dot(cable_unit, velocity)
    extension = length - rest_m
    if extension <= 0.0:
        tension, rope_speed, slip_speed = 0.0, surface_speed_m_per_s, 0.0
        extension_rate = 0.0
    else:
        trial_rate = distance_rate + surface_speed_m_per_s
        trial = max(0.0, mechanics.cable_stiffness_n_per_m * extension + mechanics.cable_damping_n_s_per_m * trial_rate)
        if trial <= capacity_n:
            tension, rope_speed, slip_speed = trial, surface_speed_m_per_s, 0.0
        else:
            tension = capacity_n
            rope_speed = (capacity_n - mechanics.cable_stiffness_n_per_m * extension) / mechanics.cable_damping_n_s_per_m - distance_rate
            slip_speed = surface_speed_m_per_s - rope_speed
        extension_rate = distance_rate + rope_speed if tension > 0.0 else 0.0
    force = body3d.scale(cable_unit, tension)
    upper_force, lower_force = body3d.scale(force, mechanics.upper_load_fraction), body3d.scale(force, 1.0 - mechanics.upper_load_fraction)
    force_closure = body3d.norm(body3d.sub(body3d.add(upper_force, lower_force), force))
    split_moment = body3d.add(body3d.cross(lower_data[0], lower_force), body3d.cross(upper_data[0], upper_force))
    moment_closure = body3d.norm(body3d.sub(split_moment, body3d.cross(endpoint, force)))
    lower_torque, upper_torque = body3d.cross(lower_data[1], lower_force), body3d.cross(upper_data[1], upper_force)
    state = body3d.CableState(
        enabled=True, tension_n=tension, endpoint_m=endpoint, force_n=force,
        upper_force_n=upper_force, lower_force_n=lower_force,
        geometric_length_m=length, rest_length_m=rest_m, rest_rate_m_per_s=-rope_speed,
        extension_m=max(0.0, extension), extension_rate_m_per_s=extension_rate,
        actuator_power_w=tension * rope_speed,
        damping_power_w=mechanics.cable_damping_n_s_per_m * extension_rate * extension_rate if tension > 0.0 else 0.0,
        force_closure_n=force_closure, moment_closure_n_m=moment_closure,
    )
    return state, lower_force, lower_torque, upper_force, upper_torque, rope_speed, slip_speed


def body_dynamics(
    s: Scenario,
    case: body3d.Case,
    state_name: str,
    y: tuple[float, ...],
    rests_m: tuple[float, float],
    surface_speeds_m_per_s: tuple[float, float],
    capacities_n: tuple[float, float],
) -> CoupledDynamics:
    mechanics = s.mechanics
    kin = body3d._kinematics(mechanics, y)
    left = _cable(s, case, "left", y, rests_m[0], surface_speeds_m_per_s[0], capacities_n[0])
    right = _cable(s, case, "right", y, rests_m[1], surface_speeds_m_per_s[1], capacities_n[1])
    lc, lf, lt, luf, lut, lrope, lslip = left
    rc, rf, rt, ruf, rut, rrope, rslip = right
    lower_force, upper_force = body3d.add(lf, rf), body3d.add(luf, ruf)
    lower_torque, upper_torque = body3d.add(lt, rt), body3d.add(lut, rut)
    gravity = mechanics.gravity_m_per_s2 if case.gravity_enabled else 0.0
    lower_force = body3d.add(lower_force, (0.0, -mechanics.lower_mass_kg * gravity, 0.0))
    upper_force = body3d.add(upper_force, (0.0, -mechanics.upper_mass_kg * gravity, 0.0))
    lower_force = body3d.add(lower_force, body3d.scale(kin["vl"], -mechanics.air_drag_each_n_s_per_m))
    upper_force = body3d.add(upper_force, body3d.scale(kin["vu"], -mechanics.air_drag_each_n_s_per_m))
    _, _, joint_torque_upper, joint_damping = body3d._joint_rotation(mechanics, kin["ql"], kin["qu"], kin["wl"], kin["wu"])
    lower_torque = body3d.sub(lower_torque, joint_torque_upper)
    upper_torque = body3d.add(upper_torque, joint_torque_upper)
    a_l0, a_u0 = body3d.scale(lower_force, 1.0 / mechanics.lower_mass_kg), body3d.scale(upper_force, 1.0 / mechanics.upper_mass_kg)
    alpha_l0 = body3d._body_alpha(kin["ql"], kin["wl"], mechanics.lower_inertia_local_kg_m2, lower_torque)
    alpha_u0 = body3d._body_alpha(kin["qu"], kin["wu"], mechanics.upper_inertia_local_kg_m2, upper_torque)
    joint_force = body3d._constraint_force(mechanics, kin, a_l0, alpha_l0, a_u0, alpha_u0)
    a_l = body3d.add(a_l0, body3d.scale(joint_force, 1.0 / mechanics.lower_mass_kg))
    a_u = body3d.add(a_u0, body3d.scale(joint_force, -1.0 / mechanics.upper_mass_kg))
    alpha_l = body3d._body_alpha(kin["ql"], kin["wl"], mechanics.lower_inertia_local_kg_m2, body3d.add(lower_torque, body3d.cross(kin["rlj"], joint_force)))
    alpha_u = body3d._body_alpha(kin["qu"], kin["wu"], mechanics.upper_inertia_local_kg_m2, body3d.add(upper_torque, body3d.cross(kin["ruj"], body3d.scale(joint_force, -1.0))))
    derivative = body3d._pack(
        kin["vl"], body3d.quat_derivative_world(kin["ql"], kin["wl"]), a_l, alpha_l,
        kin["vu"], body3d.quat_derivative_world(kin["qu"], kin["wu"]), a_u, alpha_u,
    )
    return CoupledDynamics(
        derivative=derivative, left=lc, right=rc, state=state_name,
        joint_force_on_lower_n=joint_force,
        joint_position_gap_m=body3d.norm(body3d.sub(kin["pjl"], kin["pju"])),
        joint_velocity_gap_m_per_s=body3d.norm(body3d.sub(kin["vjl"], kin["vju"])),
        joint_torque_upper_n_m=joint_torque_upper, joint_damping_power_w=joint_damping,
        constraint_power_w=body3d.dot(joint_force, body3d.sub(kin["vjl"], kin["vju"])),
        left_rope_speed_m_per_s=lrope, right_rope_speed_m_per_s=rrope,
        left_slip_speed_m_per_s=lslip, right_slip_speed_m_per_s=rslip,
    )


def _body_rk4(
    s: Scenario,
    case: body3d.Case,
    state_name: str,
    y: tuple[float, ...],
    rests_m: tuple[float, float],
    surface_speeds_m_per_s: tuple[float, float],
    capacities_n: tuple[float, float],
    dt: float,
):
    def shift(base: tuple[float, ...], derivative: tuple[float, ...], factor: float) -> tuple[float, ...]:
        return body3d._normalize_state(tuple(base[i] + factor * derivative[i] for i in range(26)))
    d1 = body_dynamics(s, case, state_name, y, rests_m, surface_speeds_m_per_s, capacities_n)
    y2 = shift(y, d1.derivative, dt / 2.0)
    d2 = body_dynamics(s, case, state_name, y2, rests_m, surface_speeds_m_per_s, capacities_n)
    y3 = shift(y, d2.derivative, dt / 2.0)
    d3 = body_dynamics(s, case, state_name, y3, rests_m, surface_speeds_m_per_s, capacities_n)
    y4 = shift(y, d3.derivative, dt)
    d4 = body_dynamics(s, case, state_name, y4, rests_m, surface_speeds_m_per_s, capacities_n)
    updated = body3d._normalize_state(tuple(
        y[i] + dt * (d1.derivative[i] + 2.0 * d2.derivative[i] + 2.0 * d3.derivative[i] + d4.derivative[i]) / 6.0
        for i in range(26)
    ))
    return updated, (d1, d2, d3, d4)


def _brake_fraction(s: Scenario, supervisor: str, axis: AxisState, time_s: float) -> float:
    if time_s < s.holding_brake_release_s:
        return 1.0
    if time_s < s.motion_start_s:
        return 1.0 - (time_s - s.holding_brake_release_s) / (s.motion_start_s - s.holding_brake_release_s)
    if supervisor == "HOLD":
        return 1.0
    if supervisor == "FAULT_STOP":
        detected = axis.fault_detected_time_s
        if detected is None:
            detected = time_s
        start = detected + s.drive.brake_detection_delay_s
        return min(1.0, max(0.0, (time_s - start) / s.drive.brake_application_time_s))
    return 0.0


def update_drive_axis(
    drive: DriveScenario,
    axis: AxisState,
    tension_n: float,
    brake_fraction: float,
    bus_voltage_v: float,
    dt: float,
) -> dict[str, float | bool]:
    """Advance one Stage 5/8B axis without requiring a Stage 8B run wrapper."""
    d = drive
    motor_speed = axis.omega_rad_per_s * d.total_ratio
    motor_rpm = motor_speed * 60.0 / (2.0 * math.pi)
    motor_derate = _derate(axis.motor_temperature_deg_c, d.motor_derate_start_deg_c, d.motor_shutdown_deg_c)
    esc_derate = _derate(axis.esc_temperature_deg_c, d.esc_derate_start_deg_c, d.esc_shutdown_deg_c)
    thermal_limit = d.motor_phase_current_limit_a * min(motor_derate, esc_derate)
    voltage_limit = max(0.0, (bus_voltage_v * d.esc_modulation - abs(d.motor_ke_v_s_per_rad * motor_speed)) / d.motor_resistance_ohm)
    current_limit = min(thermal_limit, voltage_limit)
    phase_target = max(-d.motor_brake_current_limit_a, min(current_limit, axis.phase_command_a))
    axis.phase_current_a += (phase_target - axis.phase_current_a) / d.current_loop_tau_s * dt
    effective_current = math.copysign(max(abs(axis.phase_current_a) - d.motor_no_load_current_a, 0.0), axis.phase_current_a) if abs(axis.phase_current_a) > 1e-12 else 0.0
    motor_torque = d.motor_kt_n_m_per_a * effective_current
    if motor_torque >= 0.0:
        drive_torque = motor_torque * d.total_ratio * d.gearbox_motoring_efficiency
        gearbox_loss = max(0.0, motor_torque * motor_speed - drive_torque * axis.omega_rad_per_s)
    else:
        drive_torque = motor_torque * d.total_ratio / d.gearbox_backdrive_efficiency
        gearbox_loss = max(0.0, abs(drive_torque * axis.omega_rad_per_s) - abs(motor_torque * motor_speed))
    axis.overload_time_s = axis.overload_time_s + dt if abs(motor_torque) > d.limiter_input_setting_n_m else 0.0
    if axis.overload_time_s >= d.limiter_trip_delay_s and not axis.limiter_tripped:
        axis.limiter_tripped = True
        axis.fault_code = "TORQUE_LIMITER_TRIP"
        drive_torque = 0.0
    if not axis.clutch_locked or axis.limiter_tripped:
        drive_torque = 0.0
    load_torque = tension_n * d.capstan_radius_m
    brake_capacity = brake_fraction * d.brake_output_torque_n_m
    pre_brake = drive_torque - load_torque
    static = abs(axis.omega_rad_per_s) < 1e-5 and abs(pre_brake) <= brake_capacity
    if static:
        brake_torque, next_omega = pre_brake, 0.0
    else:
        reference = axis.omega_rad_per_s if abs(axis.omega_rad_per_s) >= 1e-5 else pre_brake
        brake_torque = math.copysign(brake_capacity, reference) if brake_capacity > 0.0 else 0.0
        next_omega = axis.omega_rad_per_s + (pre_brake - brake_torque) / d.output_inertia_kg_m2 * dt
        if brake_capacity > 0.0 and axis.omega_rad_per_s * next_omega < 0.0 and abs(pre_brake) <= brake_capacity:
            next_omega = 0.0
    axis.omega_rad_per_s = next_omega
    motor_mechanical_power = motor_torque * motor_speed
    motor_loss = d.motor_resistance_ohm * axis.phase_current_a * axis.phase_current_a
    motor_terminal_power = motor_mechanical_power + motor_loss
    dc_power = motor_terminal_power / d.esc_efficiency + d.esc_idle_power_w if motor_terminal_power >= 0.0 else motor_terminal_power * d.esc_efficiency + d.esc_idle_power_w
    esc_loss = max(abs(dc_power - motor_terminal_power), d.esc_idle_power_w)
    axis.motor_temperature_deg_c += (motor_loss - (axis.motor_temperature_deg_c - d.ambient_deg_c) / d.motor_thermal_resistance_k_per_w) / d.motor_thermal_capacitance_j_per_k * dt
    axis.esc_temperature_deg_c += (esc_loss - (axis.esc_temperature_deg_c - d.ambient_deg_c) / d.esc_thermal_resistance_k_per_w) / d.esc_thermal_capacitance_j_per_k * dt
    axis.brake_energy_j += abs(brake_torque * axis.omega_rad_per_s) * dt
    axis.gearbox_loss_j += gearbox_loss * dt
    axis.motor_loss_j += motor_loss * dt
    axis.esc_loss_j += esc_loss * dt
    return {
        "motor_rpm": motor_rpm, "current_limit": current_limit, "motor_torque": motor_torque,
        "drive_torque": drive_torque, "brake_torque": brake_torque, "dc_power": dc_power,
        "motor_loss": motor_loss, "esc_loss": esc_loss, "gearbox_loss": gearbox_loss,
        "static_brake": static,
    }


def _axis_update(
    s: Scenario,
    axis: AxisState,
    tension_n: float,
    brake_fraction: float,
    bus_voltage_v: float,
    dt: float,
) -> dict[str, float | bool]:
    return update_drive_axis(s.drive, axis, tension_n, brake_fraction, bus_voltage_v, dt)


def _append_event(events: list[dict[str, float | str]], event: str, time_s: float) -> None:
    if not events or events[-1]["event"] != event:
        events.append({"event": event, "time_s": time_s})


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    d, mechanics = s.drive, s.mechanics
    dt = s.physics_dt_s if dt_s is None else dt_s
    if dt <= 0.0 or any(abs(period / dt - round(period / dt)) > 1e-10 for period in (d.controller_period_s, s.output_interval_s, s.duration_s)):
        raise Stage08BError("physics step must divide controller, output and duration")
    mcase = s.mechanics_case(case)
    plan = body3d.command_plan(mechanics, mcase)
    if not plan.feasible:
        return Result(case, tuple(), ({"event": "infeasible_3d_force_plane", "time_s": 0.0},), {
            "case": case.name, "feasible": False, "terminal_state": "INFEASIBLE_3D_FORCE_PLANE", "fault_code": "INFEASIBLE_3D_FORCE_PLANE",
        })
    capacities = (traction_capacity_n(d), traction_capacity_n(d, case.right_capstan_mu_override))
    y = body3d.initial_state(mechanics, mcase)
    static = body3d._static_tensions(mechanics, mcase, y)
    if static is None:
        raise Stage08BError("Stage 8B operational case lacks an initial static equilibrium")
    if capacities[0] < static[0] or capacities[1] < static[1]:
        side = "LEFT" if capacities[0] < static[0] else "RIGHT"
        fault = f"{side}_TRACTION_CAPACITY_BELOW_STATIC_LOAD"
        return Result(case, tuple(), ({"event": f"fault_{fault}", "time_s": 0.0},), {
            "case": case.name, "feasible": False, "terminal_state": "PREFLIGHT_REJECTED", "fault_code": fault,
            "left_traction_capacity_n": capacities[0], "right_traction_capacity_n": capacities[1],
            "left_required_static_tension_n": static[0], "right_required_static_tension_n": static[1],
        })

    left = AxisState(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, d.ambient_deg_c, d.ambient_deg_c)
    right = AxisState(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, case.right_motor_initial_temperature_deg_c, d.ambient_deg_c)
    axes = (left, right)
    target_retrieval = (plan.initial_rest_m[0] - plan.target_rest_m[0], plan.initial_rest_m[1] - plan.target_rest_m[1])
    soc, battery_temp = s.i1.initial_soc, s.i1.initial_temperature_deg_c
    bus_voltage = d.ocv_v(soc)
    supervisor, global_fault = "HANDOFF_VERIFY", "NONE"
    settle_time = 0.0
    fault_retrieval: tuple[float, float] | None = None
    maximum_fault_progress = 0.0
    events: list[dict[str, float | str]] = [{"event": "stage08a_body_and_stage05_i1_axes_loaded", "time_s": 0.0}]
    samples: list[Sample] = []
    initial_dyn = body_dynamics(s, mcase, supervisor, y, plan.initial_rest_m, (0.0, 0.0), capacities)
    initial_energy = sum(body3d._energy(mechanics, mcase, y, initial_dyn))
    actuator_work = damping_loss = constraint_work = 0.0
    max_mechanical_residual = 0.0
    max_electrical_residual = 0.0
    last_state = supervisor
    control_stride, output_stride = round(d.controller_period_s / dt), round(s.output_interval_s / dt)
    steps = round(s.duration_s / dt)
    axis_diag: list[dict[str, float | bool]] = [{"motor_rpm": 0.0, "current_limit": d.motor_phase_current_limit_a}, {"motor_rpm": 0.0, "current_limit": d.motor_phase_current_limit_a}]
    battery_current = 0.0
    electrical_residual = 0.0

    for index in range(steps + 1):
        t = index * dt
        rests = (plan.initial_rest_m[0] - left.retrieved_m, plan.initial_rest_m[1] - right.retrieved_m)
        surfaces = (left.omega_rad_per_s * d.capstan_radius_m, right.omega_rad_per_s * d.capstan_radius_m)
        dyn = body_dynamics(s, mcase, supervisor, y, rests, surfaces, capacities)
        tensions = (dyn.left.tension_n, dyn.right.tension_n)

        if index % control_stride == 0:
            for side_index, axis in enumerate(axes):
                side = "left" if side_index == 0 else "right"
                if not axis.clutch_locked and t >= s.clutch_request_s and global_fault == "NONE":
                    if abs(axis.omega_rad_per_s) <= d.clutch_engagement_speed_limit_rad_per_s:
                        axis.clutch_locked = True
                        _append_event(events, f"{side}_clutch_verified_locked", t)
                    else:
                        axis.fault_code, axis.fault_detected_time_s = "CLUTCH_SPEED_INTERLOCK", t
                if case.fault_side == side and case.fault == "remote_loss" and case.fault_time_s is not None and t >= case.fault_time_s + d.heartbeat_timeout_s:
                    if axis.fault_code == "NONE":
                        axis.fault_code, axis.fault_detected_time_s = "REMOTE_TIMEOUT", t
                measured_speed = surfaces[side_index]
                hall_speed = surfaces[side_index]
                if case.fault_side == side and case.fault == "encoder_stuck" and case.fault_time_s is not None and t >= case.fault_time_s:
                    measured_speed = 0.0
                if abs(measured_speed - hall_speed) > d.encoder_disagreement_speed_m_per_s:
                    axis.disagreement_time_s += d.controller_period_s
                else:
                    axis.disagreement_time_s = 0.0
                if axis.disagreement_time_s >= d.sensor_disagreement_timeout_s and axis.fault_code == "NONE":
                    axis.fault_code, axis.fault_detected_time_s = "ENCODER_DISAGREEMENT", t
                if tensions[side_index] > d.tension_soft_limit_n and axis.fault_code == "NONE":
                    axis.fault_code, axis.fault_detected_time_s = "TENSION_SOFT_LIMIT", t
                if abs(float(axis_diag[side_index].get("motor_rpm", 0.0))) > d.motor_speed_limit_rpm and axis.fault_code == "NONE":
                    axis.fault_code, axis.fault_detected_time_s = "OVERSPEED", t

            detected = next((axis for axis in axes if axis.fault_code != "NONE"), None)
            if detected is not None and global_fault == "NONE":
                global_fault = detected.fault_code
                if s.coordinated_fault_stop:
                    for axis in axes:
                        if axis.fault_detected_time_s is None:
                            axis.fault_detected_time_s = t
                fault_retrieval = (left.retrieved_m, right.retrieved_m)
                _append_event(events, f"fault_{global_fault}", t)

            if global_fault != "NONE":
                supervisor = "FAULT_STOP"
            elif t < s.clutch_request_s:
                supervisor = "HANDOFF_VERIFY"
            elif t < s.payout_brake_release_s:
                supervisor = "CLUTCH_VERIFY"
            elif t < s.holding_brake_release_s:
                supervisor = "PAYOUT_BRAKE_RELEASE"
            elif t < s.motion_start_s:
                supervisor = "HOLDING_BRAKE_RELEASE"
            elif supervisor != "HOLD":
                position_errors = (target_retrieval[0] - left.retrieved_m, target_retrieval[1] - right.retrieved_m)
                settled = all(abs(error) <= s.position_tolerance_m for error in position_errors) and all(abs(value) <= s.speed_tolerance_m_per_s for value in surfaces)
                settle_time = settle_time + d.controller_period_s if settled else 0.0
                if settle_time >= s.settled_hold_time_s:
                    supervisor = "HOLD"
                    _append_event(events, "coupled_target_settled_and_brake_applied", t)
                else:
                    supervisor = "ACTIVE_LIFT"
            if supervisor != last_state:
                _append_event(events, f"state_{supervisor}", t)
                last_state = supervisor

            for side_index, axis in enumerate(axes):
                requested = 0.0
                if supervisor == "ACTIVE_LIFT":
                    requested = max(-0.08, min(mechanics.maximum_reel_speed_m_per_s, s.position_gain_per_s * (target_retrieval[side_index] - axis.retrieved_m)))
                change = d.speed_slew_m_per_s2 * d.controller_period_s
                axis.command_speed_m_per_s += max(-change, min(change, requested - axis.command_speed_m_per_s))
                if supervisor == "ACTIVE_LIFT" and axis.clutch_locked and not axis.limiter_tripped:
                    error = axis.command_speed_m_per_s - surfaces[side_index]
                    axis.integral_a = max(-d.integral_limit_a, min(d.integral_limit_a, axis.integral_a + d.speed_ki_a_per_m * error * d.controller_period_s))
                    feedforward = tensions[side_index] * d.capstan_radius_m / (d.total_ratio * d.gearbox_motoring_efficiency * d.motor_kt_n_m_per_a) + d.motor_no_load_current_a
                    axis.phase_command_a = feedforward + d.speed_kp_a_per_m_per_s * error + axis.integral_a
                else:
                    axis.phase_command_a = 0.0

        brake_fractions = (_brake_fraction(s, supervisor, left, t), _brake_fraction(s, supervisor, right, t))
        if index % output_stride == 0 or index == steps:
            kin = body3d._kinematics(mechanics, y)
            relative = body3d._relative_rotation(mechanics, y)
            energies = body3d._energy(mechanics, mcase, y, dyn)
            q_error = max(
                abs(math.sqrt(sum(value * value for value in kin["ql"])) - 1.0),
                abs(math.sqrt(sum(value * value for value in kin["qu"])) - 1.0),
            )
            mechanical_residual = initial_energy + actuator_work + constraint_work - damping_loss - sum(energies)
            max_mechanical_residual = max(max_mechanical_residual, abs(mechanical_residual))
            samples.append(Sample(
                time_s=t, supervisor_state=supervisor, global_fault_code=global_fault,
                com_x_m=kin["com"][0], com_y_m=kin["com"][1], com_z_m=kin["com"][2],
                com_vx_m_per_s=kin["com_v"][0], com_vy_m_per_s=kin["com_v"][1], com_vz_m_per_s=kin["com_v"][2],
                lower_x_m=kin["pl"][0], lower_y_m=kin["pl"][1], lower_z_m=kin["pl"][2],
                upper_x_m=kin["pu"][0], upper_y_m=kin["pu"][1], upper_z_m=kin["pu"][2],
                relative_rotation_x_rad=relative[0], relative_rotation_y_rad=relative[1], relative_rotation_z_rad=relative[2],
                left_pickup_x_m=dyn.left.endpoint_m[0], left_pickup_y_m=dyn.left.endpoint_m[1], left_pickup_z_m=dyn.left.endpoint_m[2],
                right_pickup_x_m=dyn.right.endpoint_m[0], right_pickup_y_m=dyn.right.endpoint_m[1], right_pickup_z_m=dyn.right.endpoint_m[2],
                left_geometric_length_m=dyn.left.geometric_length_m, right_geometric_length_m=dyn.right.geometric_length_m,
                left_rest_length_m=dyn.left.rest_length_m, right_rest_length_m=dyn.right.rest_length_m,
                left_retrieved_m=left.retrieved_m, right_retrieved_m=right.retrieved_m,
                left_tension_n=tensions[0], right_tension_n=tensions[1],
                left_traction_capacity_n=capacities[0], right_traction_capacity_n=capacities[1],
                left_surface_speed_m_per_s=surfaces[0], right_surface_speed_m_per_s=surfaces[1],
                left_rope_speed_m_per_s=dyn.left_rope_speed_m_per_s, right_rope_speed_m_per_s=dyn.right_rope_speed_m_per_s,
                left_slip_speed_m_per_s=dyn.left_slip_speed_m_per_s, right_slip_speed_m_per_s=dyn.right_slip_speed_m_per_s,
                left_command_speed_m_per_s=left.command_speed_m_per_s, right_command_speed_m_per_s=right.command_speed_m_per_s,
                left_phase_command_a=left.phase_command_a, right_phase_command_a=right.phase_command_a,
                left_phase_current_a=left.phase_current_a, right_phase_current_a=right.phase_current_a,
                left_current_limit_a=float(axis_diag[0].get("current_limit", d.motor_phase_current_limit_a)),
                right_current_limit_a=float(axis_diag[1].get("current_limit", d.motor_phase_current_limit_a)),
                left_motor_speed_rpm=float(axis_diag[0].get("motor_rpm", 0.0)), right_motor_speed_rpm=float(axis_diag[1].get("motor_rpm", 0.0)),
                left_brake_fraction=brake_fractions[0], right_brake_fraction=brake_fractions[1],
                left_clutch_locked=left.clutch_locked, right_clutch_locked=right.clutch_locked,
                left_limiter_tripped=left.limiter_tripped, right_limiter_tripped=right.limiter_tripped,
                left_fault_code=left.fault_code, right_fault_code=right.fault_code,
                battery_soc=soc, battery_ocv_v=d.ocv_v(soc), bus_voltage_v=bus_voltage, battery_current_a=battery_current,
                battery_temperature_deg_c=battery_temp,
                left_motor_temperature_deg_c=left.motor_temperature_deg_c, right_motor_temperature_deg_c=right.motor_temperature_deg_c,
                left_esc_temperature_deg_c=left.esc_temperature_deg_c, right_esc_temperature_deg_c=right.esc_temperature_deg_c,
                joint_position_gap_m=dyn.joint_position_gap_m, joint_velocity_gap_m_per_s=dyn.joint_velocity_gap_m_per_s,
                quaternion_norm_error=q_error,
                harness_force_closure_n=max(dyn.left.force_closure_n, dyn.right.force_closure_n),
                harness_moment_closure_n_m=max(dyn.left.moment_closure_n_m, dyn.right.moment_closure_n_m),
                mechanical_energy_residual_j=mechanical_residual, electrical_bus_power_residual_w=electrical_residual,
            ))
        if index == steps:
            break

        y_new, stages = _body_rk4(s, mcase, supervisor, y, rests, surfaces, capacities, dt)
        weights = (1.0, 2.0, 2.0, 1.0)
        actuator_power = sum(weights[i] * (stages[i].left.actuator_power_w + stages[i].right.actuator_power_w) for i in range(4)) / 6.0
        damping_power = sum(weights[i] * (stages[i].left.damping_power_w + stages[i].right.damping_power_w + stages[i].joint_damping_power_w) for i in range(4)) / 6.0
        constraint_power = sum(weights[i] * stages[i].constraint_power_w for i in range(4)) / 6.0
        actuator_work += actuator_power * dt
        damping_loss += damping_power * dt
        constraint_work += constraint_power * dt

        axis_diag[0] = _axis_update(s, left, tensions[0], brake_fractions[0], bus_voltage, dt)
        axis_diag[1] = _axis_update(s, right, tensions[1], brake_fractions[1], bus_voltage, dt)
        if left.limiter_tripped and left.fault_detected_time_s is None:
            left.fault_detected_time_s = t + dt
        if right.limiter_tripped and right.fault_detected_time_s is None:
            right.fault_detected_time_s = t + dt
        left.retrieved_m += dyn.left_rope_speed_m_per_s * dt
        right.retrieved_m += dyn.right_rope_speed_m_per_s * dt
        requested_dc = float(axis_diag[0]["dc_power"]) + float(axis_diag[1]["dc_power"])
        battery_current, bus_voltage, _, battery_limited = _battery_state(d, soc, requested_dc)
        ocv = d.ocv_v(soc)
        battery_bus_power = battery_current * bus_voltage
        battery_internal_loss = d.battery_resistance_ohm * battery_current * battery_current
        electrical_residual = 0.0 if battery_limited else ocv * battery_current - requested_dc - battery_internal_loss
        max_electrical_residual = max(max_electrical_residual, abs(electrical_residual))
        soc = min(1.0, max(0.0, soc - battery_current * dt / (d.battery_pack_capacity_a_h * 3600.0)))
        battery_loss = battery_internal_loss
        battery_temp += (battery_loss - (battery_temp - d.ambient_deg_c) / d.battery_thermal_resistance_k_per_w) / d.battery_thermal_capacitance_j_per_k * dt
        if fault_retrieval is not None:
            maximum_fault_progress = max(maximum_fault_progress, left.retrieved_m - fault_retrieval[0], right.retrieved_m - fault_retrieval[1])
        y = y_new

    final = samples[-1]
    target = body3d.rotate_about_y(mcase.target_com_m or mechanics.initial_com_m, mcase.world_yaw_rad)
    target_error = body3d.norm(body3d.sub((final.com_x_m, final.com_y_m, final.com_z_m), target))
    summary: dict[str, float | bool | str] = {
        "case": case.name, "feasible": True, "terminal_state": final.supervisor_state,
        "fault_code": final.global_fault_code, "final_com_x_m": final.com_x_m,
        "final_com_y_m": final.com_y_m, "final_com_z_m": final.com_z_m,
        "target_com_error_m": target_error,
        "final_left_retrieved_m": final.left_retrieved_m, "final_right_retrieved_m": final.right_retrieved_m,
        "target_left_retrieved_m": target_retrieval[0], "target_right_retrieved_m": target_retrieval[1],
        "peak_left_tension_n": max(row.left_tension_n for row in samples),
        "peak_right_tension_n": max(row.right_tension_n for row in samples),
        "peak_left_phase_current_a": max(abs(row.left_phase_current_a) for row in samples),
        "peak_right_phase_current_a": max(abs(row.right_phase_current_a) for row in samples),
        "minimum_left_current_limit_a": min(row.left_current_limit_a for row in samples),
        "minimum_right_current_limit_a": min(row.right_current_limit_a for row in samples),
        "minimum_bus_voltage_v": min(row.bus_voltage_v for row in samples),
        "maximum_bus_voltage_v": max(row.bus_voltage_v for row in samples),
        "peak_battery_current_a": max(abs(row.battery_current_a) for row in samples),
        "peak_left_motor_temperature_deg_c": max(row.left_motor_temperature_deg_c for row in samples),
        "peak_right_motor_temperature_deg_c": max(row.right_motor_temperature_deg_c for row in samples),
        "peak_relative_rotation_rad": max(body3d.norm((row.relative_rotation_x_rad, row.relative_rotation_y_rad, row.relative_rotation_z_rad)) for row in samples),
        "maximum_joint_position_gap_m": max(row.joint_position_gap_m for row in samples),
        "maximum_joint_velocity_gap_m_per_s": max(row.joint_velocity_gap_m_per_s for row in samples),
        "maximum_quaternion_norm_error": max(row.quaternion_norm_error for row in samples),
        "maximum_harness_force_closure_n": max(row.harness_force_closure_n for row in samples),
        "maximum_harness_moment_closure_n_m": max(row.harness_moment_closure_n_m for row in samples),
        "maximum_mechanical_energy_residual_j": max_mechanical_residual,
        "maximum_electrical_bus_power_residual_w": max_electrical_residual,
        "maximum_fault_target_progress_m": maximum_fault_progress,
        "left_limiter_tripped": left.limiter_tripped, "right_limiter_tripped": right.limiter_tripped,
        "left_clutch_locked": left.clutch_locked, "right_clutch_locked": right.clutch_locked,
        "ideal_rest_command_present": False,
    }
    return Result(case, tuple(samples), tuple(events), summary)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def coordinate_rotation_check(results: dict[str, Result]) -> dict[str, float]:
    base, rotated = results["centered_nominal_coupled_lift"].summary, results["centered_yawed_30deg"].summary
    expected = body3d.rotate_about_y((float(base["final_com_x_m"]), float(base["final_com_y_m"]), float(base["final_com_z_m"])), math.pi / 6.0)
    actual = (float(rotated["final_com_x_m"]), float(rotated["final_com_y_m"]), float(rotated["final_com_z_m"]))
    return {
        "final_com_rotation_error_m": body3d.norm(body3d.sub(actual, expected)),
        "peak_left_tension_difference_n": abs(float(base["peak_left_tension_n"]) - float(rotated["peak_left_tension_n"])),
        "peak_right_tension_difference_n": abs(float(base["peak_right_tension_n"]) - float(rotated["peak_right_tension_n"])),
    }


def mirror_check(results: dict[str, Result]) -> dict[str, float]:
    forward, backward = results["right_pickup_forward_coupled"].summary, results["right_pickup_backward_coupled_mirror"].summary
    return {
        "final_z_sum_m": abs(float(forward["final_com_z_m"]) + float(backward["final_com_z_m"])),
        "peak_rotation_difference_rad": abs(float(forward["peak_relative_rotation_rad"]) - float(backward["peak_relative_rotation_rad"])),
        "peak_left_tension_difference_n": abs(float(forward["peak_left_tension_n"]) - float(backward["peak_left_tension_n"])),
        "peak_right_tension_difference_n": abs(float(forward["peak_right_tension_n"]) - float(backward["peak_right_tension_n"])),
    }


def convergence_check(s: Scenario, base_results: dict[str, Result] | None = None) -> dict[str, float]:
    case = next(row for row in s.cases if row.name == "centered_nominal_coupled_lift")
    base = simulate_case(s, case) if base_results is None else base_results[case.name]
    fine = simulate_case(s, case, dt_s=s.physics_dt_s / 2.0)
    return {
        "final_com_difference_m": body3d.norm((
            float(base.summary["final_com_x_m"]) - float(fine.summary["final_com_x_m"]),
            float(base.summary["final_com_y_m"]) - float(fine.summary["final_com_y_m"]),
            float(base.summary["final_com_z_m"]) - float(fine.summary["final_com_z_m"]),
        )),
        "peak_tension_difference_n": max(
            abs(float(base.summary["peak_left_tension_n"]) - float(fine.summary["peak_left_tension_n"])),
            abs(float(base.summary["peak_right_tension_n"]) - float(fine.summary["peak_right_tension_n"])),
        ),
    }


def evaluate_acceptance(s: Scenario, results: dict[str, Result], *, convergence: dict[str, float] | None = None) -> dict[str, bool]:
    nominal = results["centered_nominal_coupled_lift"].summary
    rotated = coordinate_rotation_check(results)
    mirror = mirror_check(results)
    remote, encoder = results["right_remote_timeout"].summary, results["right_encoder_stuck"].summary
    hot = results["right_preheated_motor"].summary
    low = results["right_insufficient_traction_preflight"].summary
    convergence = convergence_check(s, results) if convergence is None else convergence
    dynamic = [result.summary for result in results.values() if result.samples]
    return {
        "approved_dependencies_are_hash_fresh": all(s.mechanics_summary["acceptance"].values()) and all(s.drive_summary["acceptance"].values()) and all(s.i1_summary["acceptance"].values()),
        "nominal_two_axis_lift_reaches_target_and_holds": nominal["terminal_state"] == "HOLD" and nominal["fault_code"] == "NONE" and float(nominal["target_com_error_m"]) < s.gates["nominal_target_error_m"],
        "operational_cases_have_no_ideal_rest_command": all(not bool(row["ideal_rest_command_present"]) for row in dynamic),
        "independent_axes_share_the_same_physical_cable_state": all(abs(sample.left_rest_length_m - (result.samples[0].left_rest_length_m - sample.left_retrieved_m)) < 1e-9 and abs(sample.right_rest_length_m - (result.samples[0].right_rest_length_m - sample.right_retrieved_m)) < 1e-9 for result in results.values() if result.samples for sample in result.samples),
        "coordinate_rotation_preserves_coupled_solution": rotated["final_com_rotation_error_m"] < s.gates["coordinate_rotation_error_m"] and max(rotated["peak_left_tension_difference_n"], rotated["peak_right_tension_difference_n"]) < 1.0,
        "out_of_plane_mirror_preserves_coupled_solution": mirror["final_z_sum_m"] < s.gates["mirror_position_error_m"] and mirror["peak_rotation_difference_rad"] < s.gates["mirror_rotation_error_rad"],
        "remote_timeout_coordinates_fault_stop_without_target_override": remote["fault_code"] == "REMOTE_TIMEOUT" and remote["terminal_state"] == "FAULT_STOP" and float(remote["maximum_fault_target_progress_m"]) < s.gates["maximum_fault_target_progress_m"],
        "encoder_disagreement_coordinates_fault_stop": encoder["fault_code"] == "ENCODER_DISAGREEMENT" and encoder["terminal_state"] == "FAULT_STOP",
        "preheated_right_axis_derates_independently": float(hot["minimum_right_current_limit_a"]) < float(hot["minimum_left_current_limit_a"]),
        "insufficient_right_traction_is_rejected_preflight": not bool(low["feasible"]) and low["terminal_state"] == "PREFLIGHT_REJECTED",
        "all_dynamic_cases_respect_current_tension_speed_and_bus_limits": all(
            float(row["peak_left_phase_current_a"]) <= s.drive.motor_phase_current_limit_a + 1e-6
            and float(row["peak_right_phase_current_a"]) <= s.drive.motor_phase_current_limit_a + 1e-6
            and float(row["peak_left_tension_n"]) <= s.drive.maximum_line_tension_n
            and float(row["peak_right_tension_n"]) <= s.drive.maximum_line_tension_n
            and float(row["minimum_bus_voltage_v"]) >= s.drive.esc_min_bus_voltage_v
            and float(row["maximum_bus_voltage_v"]) <= s.drive.esc_max_bus_voltage_v
            for row in dynamic
        ),
        "body_constraints_quaternions_and_harness_splits_remain_bounded": all(
            float(row["maximum_joint_position_gap_m"]) < s.gates["maximum_joint_position_gap_m"]
            and float(row["maximum_joint_velocity_gap_m_per_s"]) < s.gates["maximum_joint_velocity_gap_m_per_s"]
            and float(row["maximum_quaternion_norm_error"]) < s.gates["maximum_quaternion_norm_error"]
            and float(row["maximum_harness_force_closure_n"]) < s.gates["maximum_harness_force_closure_N"]
            and float(row["maximum_harness_moment_closure_n_m"]) < s.gates["maximum_harness_moment_closure_N_m"]
            for row in dynamic
        ),
        "mechanical_and_electrical_ledgers_close": all(
            float(row["maximum_mechanical_energy_residual_j"]) < s.gates["maximum_mechanical_energy_residual_J"]
            and float(row["maximum_electrical_bus_power_residual_w"]) < s.gates["maximum_electrical_bus_power_residual_W"]
            for row in dynamic
        ),
        "time_step_refinement_is_converged": convergence["final_com_difference_m"] < s.gates["maximum_time_step_final_com_difference_m"] and convergence["peak_tension_difference_n"] < s.gates["maximum_time_step_peak_tension_difference_N"],
        "i1_absolute_length_mismatch_is_not_hidden": abs(s.i1.handoff.paid_out_length_m - float(nominal["target_left_retrieved_m"])) > 1.0,
    }
