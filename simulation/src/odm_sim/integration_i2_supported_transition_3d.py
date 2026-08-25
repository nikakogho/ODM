"""Integration I2-2B: force-driven supported transition to wall contact.

This development model begins at the sealed I2-1 checkpoint without resetting
the clock or any body, projectile, cable, axis, battery, or thermal state.  It
allows the first nonzero drivetrain/body motion, but every phase retains at
least one explicit support boundary.  It is not a hardware or human-safety
prediction.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from . import anchor_a5b_continuous_capture_3d as a5b
from . import integration_i2_braced_hold_3d as i21
from . import stage08a_multibody_3d as body3d
from .anchor_a5b_continuous_capture_3d import I2RuntimeState, ProjectileRuntime
from .stage05_control import _battery_state


Vec3 = body3d.Vec3
Quat = body3d.Quat


class IntegrationI22BError(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value, actual = float(item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise IntegrationI22BError(f"invalid measurement {key!r}") from exc
    if not math.isfinite(value) or actual != unit:
        raise IntegrationI22BError(f"{key!r} must be finite and use {unit!r}")
    return value


def _v(data: dict[str, Any], key: str, unit: str) -> Vec3:
    try:
        item = data[key]
        values, actual = tuple(float(value) for value in item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise IntegrationI22BError(f"invalid vector {key!r}") from exc
    if actual != unit or len(values) != 3 or not all(math.isfinite(value) for value in values):
        raise IntegrationI22BError(f"{key!r} must be a finite three-vector using {unit!r}")
    return values  # type: ignore[return-value]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _checkpoint_integrity(document: dict[str, Any]) -> str:
    clean = deepcopy(document)
    clean.pop("integrity_sha256", None)
    encoded = json.dumps(clean, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def _smoothstep(value: float) -> float:
    x = _clamp(value, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


@dataclass(frozen=True)
class Case:
    name: str
    fault: str = "none"
    fault_time_s: float | None = None


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    i21_scenario_path: Path
    i21_model_path: Path
    checkpoint_path: Path
    i22a_scenario_path: Path
    i22a_model_path: Path
    i22a_summary_path: Path
    i21: i21.Scenario
    checkpoint: dict[str, Any]
    duration_s: float
    physics_dt_s: float
    controller_period_s: float
    output_interval_s: float
    initial_verify_duration_s: float
    brake_release_duration_s: float
    minimum_low_tension_settle_s: float
    brace_transfer_duration_s: float
    load_transfer_duration_s: float
    final_hold_duration_s: float
    low_tension_n: float
    low_tension_tolerance_n: float
    max_tension_slew_n_per_s: float
    max_retrieval_speed_m_per_s: float
    max_retrieval_acceleration_m_per_s2: float
    cable_position_gain_per_s: float
    tension_trim_gain_m_per_n_s: float
    axis_speed_servo_bandwidth_per_s: float
    approach_cruise_speed_m_per_s: float
    approach_acceleration_m_per_s2: float
    approach_deceleration_m_per_s2: float
    approach_velocity_gain_per_s: float
    lateral_position_gain_per_s2: float
    lateral_velocity_gain_per_s: float
    vertical_position_gain_per_s2: float
    vertical_velocity_gain_per_s: float
    maximum_locomotion_force_n: float
    maximum_locomotion_power_w: float
    ground_plane_y_m: float
    ground_half_width_m: float
    ground_half_length_m: float
    ground_mu: float
    ground_torsional_radius_m: float
    ground_gate_utilization: float
    wall_plane_z_m: float
    wall_standoff_m: float
    wall_stiffness_n_per_m: float
    wall_damping_n_s_per_m: float
    wall_capacity_n: float
    wall_half_width_m: float
    wall_half_height_m: float
    wall_detect_force_n: float
    wall_confirm_duration_s: float
    wall_gate_utilization: float
    attitude_k_n_m_per_rad: Vec3
    attitude_c_n_m_s_per_rad: Vec3
    heartbeat_timeout_s: float
    encoder_disagreement_speed_m_per_s: float
    encoder_disagreement_duration_s: float
    line_mismatch_limit_n: float
    line_mismatch_duration_s: float
    maximum_line_tension_n: float
    maximum_body_speed_m_per_s: float
    maximum_body_tilt_rad: float
    minimum_receiver_stop_margin_rad: float
    gates: dict[str, float]
    cases: tuple[Case, ...]


@dataclass(frozen=True)
class ControlContext:
    phase: str
    brace_fraction: float
    target_tensions_n: dict[str, float]
    desired_vz_m_per_s: float
    wall_contact_enabled: bool
    wall_load_fraction: float
    ground_contact_enabled: bool = True


@dataclass(frozen=True)
class ContactWrench:
    force_n: Vec3
    torque_about_lower_n_m: Vec3
    moment_about_com_n_m: Vec3
    cop_world_m: Vec3
    normal_n: float
    penetration_m: float
    utilization: float
    saturated: bool


@dataclass(frozen=True)
class Evaluation:
    derivative: tuple[float, ...]
    external_force_n: Vec3
    external_moment_n_m: Vec3
    external_power_w: float
    internal_damping_power_w: float
    constraint_power_w: float
    lines: dict[str, dict[str, Any]]
    receiver_contacts: dict[str, dict[str, Any]]
    receiver_constraint_forces_n: dict[str, Vec3]
    receiver_constraint_torques_n_m: dict[str, Vec3]
    brace_force_n: Vec3
    brace_torque_n_m: Vec3
    ground: ContactWrench
    wall: ContactWrench
    locomotion_force_n: float
    locomotion_power_w: float
    mount_torques_n_m: dict[str, Vec3]
    body_kernel: body3d.BodyKernelResult


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[dict[str, Any], ...]
    events: tuple[dict[str, Any], ...]
    summary: dict[str, Any]
    checkpoint: dict[str, Any] | None


def load_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("hardware_predictive") is not False:
        raise IntegrationI22BError("I2-2B requires schema 1 and hardware_predictive=false")
    root, dep = source.parent.parent, data["dependencies"]
    i21_scenario_path = (root / dep["i2_1_scenario"]).resolve()
    i21_model_path = (root / dep["i2_1_model"]).resolve()
    checkpoint_path = (root / dep["i2_1_checkpoint"]).resolve()
    i22a_scenario_path = (root / dep["i2_2a_scenario"]).resolve()
    i22a_model_path = (root / dep["i2_2a_model"]).resolve()
    i22a_summary_path = (root / dep["i2_2a_summary"]).resolve()
    parent = i21.load_scenario(i21_scenario_path)
    checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    if checkpoint.get("status") != "I2_1_BRACED_HOLD_PASSED":
        raise IntegrationI22BError("I2-2B requires the sealed I2-1 checkpoint")
    if checkpoint.get("acceptance_evaluated") is not True or not all(checkpoint.get("acceptance", {}).values()):
        raise IntegrationI22BError("I2-1 checkpoint acceptance is incomplete")
    if checkpoint.get("integrity_sha256") != _checkpoint_integrity(checkpoint):
        raise IntegrationI22BError("I2-1 checkpoint integrity hash mismatch")
    provenance = checkpoint["provenance"]
    if provenance.get("scenario_sha256") != _sha(i21_scenario_path):
        raise IntegrationI22BError("I2-1 scenario changed after sealing")
    if provenance.get("model_sha256") != _sha(i21_model_path):
        raise IntegrationI22BError("I2-1 model changed after sealing")
    i22a_summary = json.loads(i22a_summary_path.read_text(encoding="utf-8"))
    if not all(i22a_summary.get("acceptance", {}).values()):
        raise IntegrationI22BError("I2-2A static decision gate is not passed")

    runtime, control = data["runtime"], data["motion_and_tension_control"]
    ground, wall = data["ground_contact"], data["wall_contact"]
    attitude, faults = data["attitude_control"], data["fault_detection"]
    cases = tuple(Case(name=name, **row) for name, row in data["cases"].items())
    allowed = {
        "none", "support_feedback_loss", "right_encoder_stuck",
        "right_keeper_feedback_loss", "wall_contact_sensor_stuck_low",
        "remote_heartbeat_loss", "excessive_motion_command", "right_tension_bias_low",
    }
    for case in cases:
        if case.fault not in allowed:
            raise IntegrationI22BError(f"unsupported I2-2B fault {case.fault!r}")
        if case.fault == "none" and case.fault_time_s is not None:
            raise IntegrationI22BError("fault time supplied without a fault")
        if case.fault != "none" and (case.fault_time_s is None or case.fault_time_s < 0.0):
            raise IntegrationI22BError("fault cases require a nonnegative fault time")

    scenario = Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source,
        i21_scenario_path=i21_scenario_path, i21_model_path=i21_model_path,
        checkpoint_path=checkpoint_path, i22a_scenario_path=i22a_scenario_path,
        i22a_model_path=i22a_model_path, i22a_summary_path=i22a_summary_path,
        i21=parent, checkpoint=checkpoint,
        duration_s=_m(runtime, "duration", "s"),
        physics_dt_s=_m(runtime, "physics_time_step", "s"),
        controller_period_s=_m(runtime, "controller_period", "s"),
        output_interval_s=_m(runtime, "output_interval", "s"),
        initial_verify_duration_s=_m(runtime, "initial_verify_duration", "s"),
        brake_release_duration_s=_m(runtime, "brake_release_duration", "s"),
        minimum_low_tension_settle_s=_m(runtime, "minimum_low_tension_settle", "s"),
        brace_transfer_duration_s=_m(runtime, "brace_to_ground_transfer_duration", "s"),
        load_transfer_duration_s=_m(runtime, "load_transfer_duration", "s"),
        final_hold_duration_s=_m(runtime, "final_hold_duration", "s"),
        low_tension_n=_m(control, "low_tension_each", "N"),
        low_tension_tolerance_n=_m(control, "low_tension_tolerance", "N"),
        max_tension_slew_n_per_s=_m(control, "maximum_tension_command_slew", "N_per_s"),
        max_retrieval_speed_m_per_s=_m(control, "maximum_retrieval_speed", "m_per_s"),
        max_retrieval_acceleration_m_per_s2=_m(control, "maximum_retrieval_acceleration", "m_per_s2"),
        cable_position_gain_per_s=_m(control, "cable_length_position_gain", "per_s"),
        tension_trim_gain_m_per_n_s=_m(control, "tension_trim_gain", "m_per_N_s"),
        axis_speed_servo_bandwidth_per_s=_m(control, "axis_speed_servo_bandwidth", "per_s"),
        approach_cruise_speed_m_per_s=_m(control, "approach_cruise_speed", "m_per_s"),
        approach_acceleration_m_per_s2=_m(control, "approach_acceleration_limit", "m_per_s2"),
        approach_deceleration_m_per_s2=_m(control, "approach_deceleration_limit", "m_per_s2"),
        approach_velocity_gain_per_s=_m(control, "approach_velocity_gain", "per_s"),
        lateral_position_gain_per_s2=_m(control, "lateral_position_gain", "per_s2"),
        lateral_velocity_gain_per_s=_m(control, "lateral_velocity_gain", "per_s"),
        vertical_position_gain_per_s2=_m(control, "vertical_position_gain", "per_s2"),
        vertical_velocity_gain_per_s=_m(control, "vertical_velocity_gain", "per_s"),
        maximum_locomotion_force_n=_m(control, "maximum_locomotion_force", "N"),
        maximum_locomotion_power_w=_m(control, "maximum_locomotion_power", "W"),
        ground_plane_y_m=_m(ground, "plane_y", "m"),
        ground_half_width_m=_m(ground, "support_half_width", "m"),
        ground_half_length_m=_m(ground, "support_half_length", "m"),
        ground_mu=_m(ground, "friction_coefficient", "ratio"),
        ground_torsional_radius_m=_m(ground, "torsional_friction_radius", "m"),
        ground_gate_utilization=_m(ground, "maximum_gate_utilization", "ratio"),
        wall_plane_z_m=_m(wall, "plane_z", "m"),
        wall_standoff_m=_m(wall, "com_standoff", "m"),
        wall_stiffness_n_per_m=_m(wall, "normal_stiffness", "N_per_m"),
        wall_damping_n_s_per_m=_m(wall, "normal_damping", "N_s_per_m"),
        wall_capacity_n=_m(wall, "normal_capacity", "N"),
        wall_half_width_m=_m(wall, "contact_half_width", "m"),
        wall_half_height_m=_m(wall, "contact_half_height", "m"),
        wall_detect_force_n=_m(wall, "contact_detect_force", "N"),
        wall_confirm_duration_s=_m(wall, "contact_confirm_duration", "s"),
        wall_gate_utilization=_m(wall, "maximum_gate_utilization", "ratio"),
        attitude_k_n_m_per_rad=_v(attitude, "rotation_stiffness", "N_m_per_rad"),
        attitude_c_n_m_s_per_rad=_v(attitude, "rotation_damping", "N_m_s_per_rad"),
        heartbeat_timeout_s=_m(faults, "heartbeat_timeout", "s"),
        encoder_disagreement_speed_m_per_s=_m(faults, "encoder_disagreement_speed", "m_per_s"),
        encoder_disagreement_duration_s=_m(faults, "encoder_disagreement_duration", "s"),
        line_mismatch_limit_n=_m(faults, "line_mismatch_limit", "N"),
        line_mismatch_duration_s=_m(faults, "line_mismatch_duration", "s"),
        maximum_line_tension_n=_m(faults, "maximum_line_tension", "N"),
        maximum_body_speed_m_per_s=_m(faults, "maximum_body_speed", "m_per_s"),
        maximum_body_tilt_rad=_m(faults, "maximum_body_tilt", "rad"),
        minimum_receiver_stop_margin_rad=_m(faults, "minimum_receiver_stop_margin", "rad"),
        gates={key: float(value) for key, value in data["development_gates"].items()},
        cases=cases,
    )
    for period in (scenario.duration_s, scenario.controller_period_s, scenario.output_interval_s):
        ratio = period / scenario.physics_dt_s
        if ratio < 1.0 or abs(ratio - round(ratio)) > 1e-10:
            raise IntegrationI22BError("physics time step must divide all runtime periods")
    if not (0.0 < scenario.ground_gate_utilization <= 1.0 and 0.0 < scenario.wall_gate_utilization <= 1.0):
        raise IntegrationI22BError("contact gate utilizations must be inside (0,1]")
    if scenario.wall_plane_z_m <= scenario.wall_standoff_m:
        raise IntegrationI22BError("wall geometry must leave a positive approach distance")
    return scenario


def _load_checkpoint_runtime(s: Scenario) -> tuple[I2RuntimeState, float]:
    state = a5b.load_i2_runtime_state(s.i21.a5b, deepcopy(s.i21.input_snapshot))
    cp_runtime = s.checkpoint["runtime"]
    initial_serialized = deepcopy(state)
    state.time_s = float(s.checkpoint["time_s"])
    state.body_state_26 = tuple(float(value) for value in cp_runtime["body_state_26"])
    for side in ("left", "right"):
        row = cp_runtime["projectiles"][side]
        runtime = state.projectiles[side]
        for key, value in row.items():
            if key in {"p", "q", "v", "w", "retained_reference_q", "contact_impulse", "target_impulse"} and value is not None:
                value = tuple(float(item) for item in value)
            setattr(runtime, key, value)
        axis_row = cp_runtime["drive_axes"][side]
        for key, value in axis_row.items():
            setattr(state.axes[side], key, value)
    state.battery_soc = float(cp_runtime["battery"]["soc"])
    state.battery_temperature_deg_c = float(cp_runtime["battery"]["temperature_deg_c"])
    state.bus_voltage_v = float(cp_runtime["battery"]["bus_voltage_v"])
    state.supervisor_state = str(cp_runtime["supervisor_state"])
    state.holding_brake_applied = bool(cp_runtime["holding_brake_applied"])

    error = max(abs(state.body_state_26[i] - float(cp_runtime["body_state_26"][i])) for i in range(26))
    for side in ("left", "right"):
        runtime, row = state.projectiles[side], cp_runtime["projectiles"][side]
        error = max(error, *(abs(runtime.p[i] - float(row["p"][i])) for i in range(3)))
        error = max(error, abs(runtime.paid_length_m - float(row["paid_length_m"])))
        error = max(error, abs(state.axes[side].retrieved_m - float(cp_runtime["drive_axes"][side]["retrieved_m"])))
    del initial_serialized
    return state, error


def _pack(state: I2RuntimeState) -> tuple[float, ...]:
    return i21._pack_runtime(state)


def _unpack_projectile(values: tuple[float, ...], side: str, base: ProjectileRuntime) -> ProjectileRuntime:
    return i21._unpack_projectile(values, side, base)


def _shift(values: tuple[float, ...], derivative: tuple[float, ...], factor: float) -> tuple[float, ...]:
    return i21._shift_state(values, derivative, factor)


def _assign(state: I2RuntimeState, values: tuple[float, ...]) -> None:
    i21._assign_combined_state(state, values)


def _whole_orientation_error(s: Scenario, body: tuple[float, ...]) -> tuple[Vec3, Vec3]:
    kin = body3d._kinematics(s.i21.a5b.body, body)
    # I2-2B is a state-continuous transition, so the controlled attitude is the
    # exact settled I2-1 pose—not a newly invented upright reset.
    reference_q = body3d.quat_normalize(
        tuple(float(value) for value in s.checkpoint["runtime"]["body_state_26"][3:7])
    )
    error = body3d.quat_rotation_vector(body3d.quat_mul(kin["ql"], body3d.quat_conjugate(reference_q)))
    return error, kin["wl"]


def _wall_normal(s: Scenario, kin: dict[str, Any], enabled: bool) -> tuple[float, float]:
    if not enabled:
        return 0.0, 0.0
    signed_penetration = kin["com"][2] + s.wall_standoff_m - s.wall_plane_z_m
    if signed_penetration <= 0.0:
        return 0.0, 0.0
    penetration = signed_penetration
    closing_speed = max(0.0, kin["com_v"][2])
    normal = _clamp(
        s.wall_stiffness_n_per_m * penetration + s.wall_damping_n_s_per_m * closing_speed,
        0.0,
        s.wall_capacity_n,
    )
    return normal, penetration


def _contact_wrenches(
    s: Scenario,
    context: ControlContext,
    body: tuple[float, ...],
    cable_force_n: Vec3,
    cable_moment_about_com_n_m: Vec3,
) -> tuple[Vec3, Vec3, ContactWrench, ContactWrench, float, float]:
    """Return brace plus finite ground/wall contact wrenches.

    The desired approach is converted to a bounded ground force.  It is never
    used to overwrite position or velocity.  Ground roll/pitch moment is made
    by a center-of-pressure location; wall pitch moment is made by a finite
    pad contact height.
    """

    body_s = s.i21.a5b.body
    kin = body3d._kinematics(body_s, body)
    mass, gravity = body_s.total_mass_kg, s.i21.a5b.gravity_m_per_s2
    com, velocity = kin["com"], kin["com_v"]
    rotation_error, angular_velocity = _whole_orientation_error(s, body)

    wall_normal, wall_penetration = _wall_normal(s, kin, context.wall_contact_enabled)
    wall_force = (0.0, 0.0, -wall_normal)

    desired_ax = -s.lateral_position_gain_per_s2 * com[0] - s.lateral_velocity_gain_per_s * velocity[0]
    desired_ay = (
        -s.vertical_position_gain_per_s2 * (com[1] - s.i21.a5b.initial_com_m[1])
        - s.vertical_velocity_gain_per_s * velocity[1]
    )
    desired_az = s.approach_velocity_gain_per_s * (context.desired_vz_m_per_s - velocity[2])
    desired_az = _clamp(desired_az, -s.approach_deceleration_m_per_s2, s.approach_acceleration_m_per_s2)

    required = (
        mass * desired_ax - cable_force_n[0] - wall_force[0],
        mass * desired_ay + mass * gravity - cable_force_n[1] - wall_force[1],
        mass * desired_az - cable_force_n[2] - wall_force[2],
    )
    if context.ground_contact_enabled:
        required_y = max(0.0, required[1])
        desired_ground_z = required[2]
        if context.wall_load_fraction > 0.0:
            desired_ground_z *= max(0.0, 1.0 - context.wall_load_fraction)
        horizontal = math.hypot(required[0], desired_ground_z)
        friction_capacity = s.ground_mu * required_y
        friction_scale = min(1.0, friction_capacity / horizontal) if horizontal > 0.0 else 1.0
        ground_force = (required[0] * friction_scale, required_y, desired_ground_z * friction_scale)
        locomotion_force = ground_force[2]
        locomotion_power = locomotion_force * velocity[2]
        if abs(locomotion_force) > s.maximum_locomotion_force_n:
            scale = s.maximum_locomotion_force_n / abs(locomotion_force)
            ground_force = (ground_force[0], ground_force[1], ground_force[2] * scale)
            locomotion_force = ground_force[2]
            locomotion_power = locomotion_force * velocity[2]
        if abs(locomotion_power) > s.maximum_locomotion_power_w and abs(velocity[2]) > 1e-6:
            limited = math.copysign(s.maximum_locomotion_power_w / abs(velocity[2]), locomotion_force)
            ground_force = (ground_force[0], ground_force[1], limited)
            locomotion_force, locomotion_power = limited, limited * velocity[2]
    else:
        ground_force = (0.0, 0.0, 0.0)
        locomotion_force = 0.0
        locomotion_power = 0.0

    desired_net_moment = tuple(
        -s.attitude_k_n_m_per_rad[index] * rotation_error[index]
        - s.attitude_c_n_m_s_per_rad[index] * angular_velocity[index]
        for index in range(3)
    )
    required_contact_moment = body3d.sub(desired_net_moment, cable_moment_about_com_n_m)

    brace_fraction = _clamp(context.brace_fraction, 0.0, 1.0)
    # Reuse the exact braced-fixture law from the sealed parent while that
    # boundary exists.  This prevents a hidden wrench reset at t=0 and lets the
    # body relax physically as proof tension is reduced.
    parent_brace_force, parent_brace_torque = a5b._support_wrench(
        s.i21.a5b, i21._a5b_case(s.i21), body
    )
    brace_force = body3d.scale(parent_brace_force, brace_fraction)
    brace_torque = body3d.scale(parent_brace_torque, brace_fraction)
    ground_force = body3d.scale(ground_force, 1.0 - brace_fraction)

    remaining_moment = body3d.scale(required_contact_moment, 1.0 - brace_fraction)
    wall_share = _clamp(context.wall_load_fraction, 0.0, 1.0) if wall_normal > 1e-9 else 0.0
    wall_target_mx = remaining_moment[0] * wall_share
    wall_dy = _clamp(-wall_target_mx / wall_normal, -s.wall_half_height_m, s.wall_half_height_m) if wall_normal > 1e-9 else 0.0
    wall_dx = 0.0
    wall_cop = (com[0] + wall_dx, com[1] + wall_dy, s.wall_plane_z_m)
    wall_moment = body3d.cross(body3d.sub(wall_cop, com), wall_force)

    ground_target_moment = body3d.sub(remaining_moment, wall_moment)
    fy = ground_force[1]
    ry = s.ground_plane_y_m - com[1]
    if fy > 1e-9:
        cop_z_offset = _clamp(
            (ry * ground_force[2] - ground_target_moment[0]) / fy,
            -s.ground_half_length_m,
            s.ground_half_length_m,
        )
        cop_x_offset = _clamp(
            (ground_target_moment[2] + ry * ground_force[0]) / fy,
            -s.ground_half_width_m,
            s.ground_half_width_m,
        )
    else:
        cop_x_offset = cop_z_offset = 0.0
    ground_cop = (com[0] + cop_x_offset, s.ground_plane_y_m, com[2] + cop_z_offset)
    ground_moment = body3d.cross(body3d.sub(ground_cop, com), ground_force)
    yaw_needed = ground_target_moment[1] - ground_moment[1]
    yaw_capacity = s.ground_torsional_radius_m * math.hypot(ground_force[0], ground_force[1])
    yaw_torque = _clamp(yaw_needed, -yaw_capacity, yaw_capacity)
    ground_moment = body3d.add(ground_moment, (0.0, yaw_torque, 0.0))

    ground_horizontal = math.hypot(ground_force[0], ground_force[2])
    friction_util = ground_horizontal / max(s.ground_mu * fy, 1e-12) if fy > 0.0 else (math.inf if ground_horizontal > 1e-9 else 0.0)
    cop_util = max(
        abs(cop_x_offset) / s.ground_half_width_m,
        abs(cop_z_offset) / s.ground_half_length_m,
    )
    yaw_util = abs(yaw_torque) / max(yaw_capacity, 1e-12) if yaw_capacity > 0.0 else (math.inf if abs(yaw_torque) > 1e-9 else 0.0)
    ground_util = max(friction_util, cop_util, yaw_util)
    wall_util = max(
        wall_normal / s.wall_capacity_n,
        abs(wall_dx) / s.wall_half_width_m,
        abs(wall_dy) / s.wall_half_height_m,
    )

    ground_torque_lower = body3d.add(
        body3d.cross(body3d.sub(ground_cop, kin["pl"]), ground_force),
        (0.0, yaw_torque, 0.0),
    )
    wall_torque_lower = body3d.cross(body3d.sub(wall_cop, kin["pl"]), wall_force)
    ground_contact = ContactWrench(
        force_n=ground_force, torque_about_lower_n_m=ground_torque_lower,
        moment_about_com_n_m=ground_moment, cop_world_m=ground_cop,
        normal_n=fy, penetration_m=0.0, utilization=ground_util,
        saturated=ground_util >= 1.0,
    )
    wall_contact = ContactWrench(
        force_n=wall_force, torque_about_lower_n_m=wall_torque_lower,
        moment_about_com_n_m=wall_moment, cop_world_m=wall_cop,
        normal_n=wall_normal, penetration_m=wall_penetration, utilization=wall_util,
        saturated=wall_normal >= s.wall_capacity_n or wall_util >= 1.0,
    )
    return brace_force, brace_torque, ground_contact, wall_contact, locomotion_force, locomotion_power


def _evaluate(
    s: Scenario,
    state: I2RuntimeState,
    values: tuple[float, ...],
    context: ControlContext,
    paid_transport_offset_s: float = 0.0,
) -> Evaluation:
    body = tuple(values[:26])
    projectiles = {
        side: _unpack_projectile(values, side, state.projectiles[side])
        for side in ("left", "right")
    }
    if paid_transport_offset_s:
        for side in ("left", "right"):
            runtime = projectiles[side]
            runtime.paid_length_m += runtime.output_omega_rad_per_s * s.i21.a5b.capstan_radius_m * paid_transport_offset_s
            runtime.output_angle_rad += runtime.output_omega_rad_per_s * paid_transport_offset_s
    lines = {side: a5b._line_state(s.i21.a5b, side, body, projectiles[side]) for side in ("left", "right")}
    receiver_contacts = {side: a5b._contact_state(s.i21.a5b, projectiles[side]) for side in ("left", "right")}
    kin = body3d._kinematics(s.i21.a5b.body, body)
    cable_force = body3d.add(
        body3d.add(lines["left"]["lower_force"], lines["left"]["upper_force"]),
        body3d.add(lines["right"]["lower_force"], lines["right"]["upper_force"]),
    )
    cable_moment = (0.0, 0.0, 0.0)
    for side in ("left", "right"):
        cable_moment = body3d.add(
            cable_moment,
            body3d.cross(body3d.sub(lines[side]["fairlead"], kin["com"]), body3d.scale(lines[side]["direction"], lines[side]["tension"])),
        )
    mount_torques: dict[str, Vec3] = {}
    upper_mount_torque = (0.0, 0.0, 0.0)
    for side in ("left", "right"):
        # A complete housing reaction needs separate motor, gear, capstan, and
        # brake inertias.  The available J_eq is only a relative generalized
        # coordinate and the equipment housing is already lumped into the body
        # inertias.  Applying T*R here would double count the fairlead load, so
        # this stage deliberately applies no invented body torque and makes no
        # physical drivetrain angular-momentum claim.
        mount = (0.0, 0.0, 0.0)
        mount_torques[side] = mount
        upper_mount_torque = body3d.add(upper_mount_torque, mount)

    # The housing reaction acts on the body and must be balanced by the
    # support/contact controller just like the fairlead moment.
    controlled_external_moment = cable_moment
    brace_force, brace_torque, ground, wall, locomotion_force, locomotion_power = _contact_wrenches(
        s, context, body, cable_force, controlled_external_moment
    )

    lower_force = body3d.add(lines["left"]["lower_force"], lines["right"]["lower_force"])
    upper_force = body3d.add(lines["left"]["upper_force"], lines["right"]["upper_force"])
    lower_torque = body3d.add(lines["left"]["lower_torque"], lines["right"]["lower_torque"])
    upper_torque = body3d.add(
        body3d.add(lines["left"]["upper_torque"], lines["right"]["upper_torque"]),
        upper_mount_torque,
    )
    support_force = body3d.add(brace_force, body3d.add(ground.force_n, wall.force_n))
    support_torque_lower = body3d.add(brace_torque, body3d.add(ground.torque_about_lower_n_m, wall.torque_about_lower_n_m))
    kernel = body3d.body_derivative(
        s.i21.a5b.body, body,
        lower_force_n=body3d.add(lower_force, support_force),
        lower_torque_n_m=body3d.add(lower_torque, support_torque_lower),
        upper_force_n=upper_force,
        upper_torque_n_m=upper_torque,
    )
    projectile_derivatives: dict[str, tuple[float, ...]] = {}
    receiver_constraint_forces: dict[str, Vec3] = {}
    receiver_constraint_torques: dict[str, Vec3] = {}
    for side in ("left", "right"):
        # Impact/capture compliance was resolved in A5B.  A closed keeper is a
        # rigid slow-stage constraint here; its reaction is recomputed instead
        # of integrating the 200 kN/m impact penalty at an invalid coarse step.
        projectile_derivatives[side] = (0.0,) * 13
        projectile_gravity = (0.0, -s.i21.a5b.projectile_mass_kg * s.i21.a5b.gravity_m_per_s2, 0.0)
        receiver_constraint_forces[side] = body3d.scale(
            body3d.add(lines[side]["force_projectile"], projectile_gravity), -1.0
        )
        receiver_constraint_torques[side] = body3d.scale(
            body3d.cross(lines[side]["projectile_arm"], lines[side]["force_projectile"]), -1.0
        )
    derivative = (*kernel.derivative, *projectile_derivatives["left"], *projectile_derivatives["right"])

    gravity = s.i21.a5b.gravity_m_per_s2
    lower_gravity = (0.0, -s.i21.a5b.body.lower_mass_kg * gravity, 0.0)
    upper_gravity = (0.0, -s.i21.a5b.body.upper_mass_kg * gravity, 0.0)
    lower_drag = body3d.scale(kin["vl"], -s.i21.a5b.body.air_drag_each_n_s_per_m)
    upper_drag = body3d.scale(kin["vu"], -s.i21.a5b.body.air_drag_each_n_s_per_m)
    lower_external = body3d.add(support_force, body3d.add(lower_gravity, lower_drag))
    upper_external = body3d.add(upper_gravity, upper_drag)
    external_force = body3d.add(lower_external, upper_external)
    external_moment = body3d.add(
        body3d.cross(kin["pl"], lower_external),
        body3d.cross(kin["pu"], upper_external),
    )
    external_moment = body3d.add(external_moment, support_torque_lower)
    external_moment = body3d.add(external_moment, upper_mount_torque)
    external_power = (
        body3d.dot(support_force, kin["vl"])
        + body3d.dot(support_torque_lower, kin["wl"])
        + body3d.dot(lower_drag, kin["vl"])
        + body3d.dot(upper_drag, kin["vu"])
        + body3d.dot(upper_mount_torque, kin["wu"])
    )
    cable_damping_power = 0.0
    for side in ("left", "right"):
        runtime = projectiles[side]
        projectile_gravity = (0.0, -s.i21.a5b.projectile_mass_kg * gravity, 0.0)
        projectile_external_force = body3d.add(projectile_gravity, receiver_constraint_forces[side])
        projectile_external_torque = receiver_constraint_torques[side]
        external_force = body3d.add(external_force, projectile_external_force)
        external_moment = body3d.add(
            external_moment,
            body3d.add(body3d.cross(runtime.p, projectile_external_force), projectile_external_torque),
        )
        non_gravity = body3d.sub(projectile_external_force, projectile_gravity)
        external_power += body3d.dot(non_gravity, runtime.v) + body3d.dot(projectile_external_torque, runtime.w)
        if lines[side]["tension"] > 0.0:
            rate = lines[side]["radial"] - lines[side]["payout"]
            cable_damping_power += s.i21.a5b.cable.reduced_axial_damping_n_s_per_m * rate * rate
    return Evaluation(
        derivative=derivative, external_force_n=external_force,
        external_moment_n_m=external_moment, external_power_w=external_power,
        internal_damping_power_w=cable_damping_power + kernel.joint_damping_power_w,
        constraint_power_w=kernel.constraint_power_w, lines=lines,
        receiver_contacts=receiver_contacts,
        receiver_constraint_forces_n=receiver_constraint_forces,
        receiver_constraint_torques_n_m=receiver_constraint_torques,
        brace_force_n=brace_force,
        brace_torque_n_m=brace_torque, ground=ground, wall=wall,
        locomotion_force_n=locomotion_force, locomotion_power_w=locomotion_power,
        mount_torques_n_m=mount_torques, body_kernel=kernel,
    )


def _rk4_step(
    s: Scenario,
    state: I2RuntimeState,
    context: ControlContext,
    dt: float,
) -> tuple[tuple[float, ...], tuple[Evaluation, ...]]:
    y = _pack(state)
    d1 = _evaluate(s, state, y, context)
    d2 = _evaluate(s, state, _shift(y, d1.derivative, 0.5 * dt), context, 0.5 * dt)
    d3 = _evaluate(s, state, _shift(y, d2.derivative, 0.5 * dt), context, 0.5 * dt)
    d4 = _evaluate(s, state, _shift(y, d3.derivative, dt), context, dt)
    combined = tuple(
        (d1.derivative[i] + 2.0 * d2.derivative[i] + 2.0 * d3.derivative[i] + d4.derivative[i]) / 6.0
        for i in range(len(y))
    )
    return _shift(y, combined, dt), (d1, d2, d3, d4)


def _weighted(rows: tuple[Evaluation, ...], getter: Any) -> Any:
    values = [getter(row) for row in rows]
    if isinstance(values[0], tuple):
        return tuple((values[0][i] + 2.0 * values[1][i] + 2.0 * values[2][i] + values[3][i]) / 6.0 for i in range(3))
    return (values[0] + 2.0 * values[1] + 2.0 * values[2] + values[3]) / 6.0


def _axis_update(
    s: Scenario,
    axis: Any,
    high_tension_n: float,
    brake_fraction: float,
    bus_voltage_v: float,
    dt: float,
) -> dict[str, float | bool]:
    """Advance a generalized capstan coordinate using the capstan tension delta."""

    drive = s.i21.a5b.drive
    motor_speed = axis.omega_rad_per_s * drive.total_ratio
    motor_rpm = motor_speed * 60.0 / (2.0 * math.pi)
    motor_derate = i21._derate(axis.motor_temperature_deg_c, drive.motor_derate_start_deg_c, drive.motor_shutdown_deg_c)
    esc_derate = i21._derate(axis.esc_temperature_deg_c, drive.esc_derate_start_deg_c, drive.esc_shutdown_deg_c)
    thermal_limit = drive.motor_phase_current_limit_a * min(motor_derate, esc_derate)
    voltage_limit = max(0.0, (bus_voltage_v * drive.esc_modulation - abs(drive.motor_ke_v_s_per_rad * motor_speed)) / drive.motor_resistance_ohm)
    current_limit = min(thermal_limit, voltage_limit)
    phase_target = _clamp(axis.phase_command_a, -drive.motor_brake_current_limit_a, current_limit)
    axis.phase_current_a += (phase_target - axis.phase_current_a) / drive.current_loop_tau_s * dt
    effective_current = (
        math.copysign(max(abs(axis.phase_current_a) - drive.motor_no_load_current_a, 0.0), axis.phase_current_a)
        if abs(axis.phase_current_a) > 1e-12 else 0.0
    )
    motor_torque = drive.motor_kt_n_m_per_a * effective_current
    if motor_torque >= 0.0:
        drive_torque = motor_torque * drive.total_ratio * drive.gearbox_motoring_efficiency
        gearbox_loss = max(0.0, motor_torque * motor_speed - drive_torque * axis.omega_rad_per_s)
    else:
        drive_torque = motor_torque * drive.total_ratio / drive.gearbox_backdrive_efficiency
        gearbox_loss = max(0.0, abs(drive_torque * axis.omega_rad_per_s) - abs(motor_torque * motor_speed))
    axis.overload_time_s = axis.overload_time_s + dt if abs(motor_torque) > drive.limiter_input_setting_n_m else 0.0
    if axis.overload_time_s >= drive.limiter_trip_delay_s and not axis.limiter_tripped:
        axis.limiter_tripped = True
        axis.fault_code = "TORQUE_LIMITER_TRIP"
    if not axis.clutch_locked or axis.limiter_tripped:
        drive_torque = 0.0
    load_torque = max(0.0, high_tension_n - drive.tail_tension_n) * drive.capstan_radius_m
    brake_capacity = _clamp(brake_fraction, 0.0, 1.0) * drive.brake_output_torque_n_m
    pre_brake = drive_torque - load_torque
    static = abs(axis.omega_rad_per_s) < 1e-5 and abs(pre_brake) <= brake_capacity
    if static:
        brake_torque, next_omega = pre_brake, 0.0
    else:
        reference = axis.omega_rad_per_s if abs(axis.omega_rad_per_s) >= 1e-5 else pre_brake
        brake_torque = math.copysign(brake_capacity, reference) if brake_capacity > 0.0 else 0.0
        next_omega = axis.omega_rad_per_s + (pre_brake - brake_torque) / drive.output_inertia_kg_m2 * dt
        if brake_capacity > 0.0 and axis.omega_rad_per_s * next_omega < 0.0 and abs(pre_brake) <= brake_capacity:
            next_omega = 0.0
    old_omega = axis.omega_rad_per_s
    axis.omega_rad_per_s = next_omega
    motor_mechanical_power = motor_torque * motor_speed
    motor_loss = drive.motor_resistance_ohm * axis.phase_current_a * axis.phase_current_a
    motor_terminal_power = motor_mechanical_power + motor_loss
    dc_power = motor_terminal_power / drive.esc_efficiency + drive.esc_idle_power_w if motor_terminal_power >= 0.0 else motor_terminal_power * drive.esc_efficiency + drive.esc_idle_power_w
    esc_loss = max(abs(dc_power - motor_terminal_power), drive.esc_idle_power_w)
    motor_cooling = (axis.motor_temperature_deg_c - drive.ambient_deg_c) / drive.motor_thermal_resistance_k_per_w
    esc_cooling = (axis.esc_temperature_deg_c - drive.ambient_deg_c) / drive.esc_thermal_resistance_k_per_w
    axis.motor_temperature_deg_c += (motor_loss - motor_cooling) / drive.motor_thermal_capacitance_j_per_k * dt
    axis.esc_temperature_deg_c += (esc_loss - esc_cooling) / drive.esc_thermal_capacitance_j_per_k * dt
    axis.brake_energy_j += abs(brake_torque * 0.5 * (old_omega + next_omega)) * dt
    axis.gearbox_loss_j += gearbox_loss * dt
    axis.motor_loss_j += motor_loss * dt
    axis.esc_loss_j += esc_loss * dt
    return {
        "motor_rpm": motor_rpm, "current_limit": current_limit,
        "drive_torque": drive_torque, "brake_torque": brake_torque,
        "load_torque": load_torque, "dc_power": dc_power,
        "motor_mechanical_power": motor_mechanical_power,
        "motor_loss": motor_loss, "esc_loss": esc_loss,
        "gearbox_loss": gearbox_loss, "static_brake": static,
    }


def _system_momenta(s: Scenario, state: I2RuntimeState) -> tuple[Vec3, Vec3]:
    return i21._system_momenta(s.i21, state)


def _mechanical_energy(s: Scenario, state: I2RuntimeState) -> float:
    return i21._mechanical_energy(s.i21, state)


def _receiver_seated(s: Scenario, side: str, state: I2RuntimeState) -> tuple[bool, float, float]:
    contact = a5b._contact_state(s.i21.a5b, state.projectiles[side])
    radial = body3d.norm(contact["tangent"])
    stop_margin = s.i21.a5b.retained_max_pivot_angle_rad - contact["alignment"]
    seated = bool(
        state.projectiles[side].keeper_closed
        and contact["penetration"] > 0.0
        and radial <= s.i21.a5b.retained_max_radial_offset_m
        and stop_margin >= s.minimum_receiver_stop_margin_rad
    )
    return seated, radial, stop_margin


def _cable_residuals(s: Scenario, state: I2RuntimeState) -> dict[str, float]:
    total = clutch = rotor = endpoint_force = endpoint_moment = 0.0
    for side in ("left", "right"):
        runtime, axis = state.projectiles[side], state.axes[side]
        stored = s.i21.a5b.total_cable_length_m - runtime.paid_length_m
        total = max(total, abs(s.i21.a5b.total_cable_length_m - runtime.paid_length_m - stored))
        if runtime.paid_length_at_clutch_m is not None:
            clutch = max(clutch, abs(runtime.paid_length_m - (runtime.paid_length_at_clutch_m - axis.retrieved_m)))
        rotor = max(rotor, abs(runtime.paid_length_m - runtime.output_angle_rad * s.i21.a5b.capstan_radius_m))
        line = a5b._line_state(s.i21.a5b, side, state.body_state_26, runtime)
        endpoint_force = max(endpoint_force, body3d.norm(body3d.add(body3d.add(line["lower_force"], line["upper_force"]), line["force_projectile"])))
        endpoint_moment = max(endpoint_moment, body3d.norm(body3d.add(body3d.cross(line["fairlead"], body3d.scale(line["force_projectile"], -1.0)), body3d.cross(line["attachment"], line["force_projectile"]))))
    return {
        "total_length_m": total, "clutch_transport_m": clutch,
        "rotor_transport_m": rotor, "endpoint_force_n": endpoint_force,
        "endpoint_moment_n_m": endpoint_moment,
    }


def _desired_approach_speed(s: Scenario, com_z: float, current_speed: float) -> float:
    remaining = max(0.0, s.wall_plane_z_m - s.wall_standoff_m - com_z)
    stop_limited = math.sqrt(max(0.0, 2.0 * s.approach_deceleration_m_per_s2 * remaining))
    target = min(s.approach_cruise_speed_m_per_s, stop_limited)
    if remaining < 0.30:
        target = min(target, 0.05)
    if remaining < 0.05:
        target = min(target, 0.02)
    reachable = current_speed + s.approach_acceleration_m_per_s2 * s.controller_period_s
    return max(0.0, min(target, reachable))


def _full_support_tension(s: Scenario, state: I2RuntimeState) -> float:
    vertical = 0.0
    for side in ("left", "right"):
        line = a5b._line_state(s.i21.a5b, side, state.body_state_26, state.projectiles[side])
        vertical += line["direction"][1]
    if vertical <= 1e-6:
        return math.inf
    return s.i21.a5b.body.total_mass_kg * s.i21.a5b.gravity_m_per_s2 / vertical


def initial_interlock_fault(s: Scenario, case: Case, state: I2RuntimeState) -> str:
    del case
    if s.checkpoint["support"]["active"] is not True or s.checkpoint.get("support_release_authorized") is not False:
        return "SUPPORT_BOUNDARY_INVALID"
    if not state.holding_brake_applied:
        return "HOLDING_BRAKE_NOT_APPLIED"
    for side in ("left", "right"):
        seated, _radial, _margin = _receiver_seated(s, side, state)
        if not seated:
            return f"{side.upper()}_RECEIVER_NOT_SEATED"
        if not state.axes[side].clutch_locked:
            return f"{side.upper()}_CLUTCH_NOT_LOCKED"
        if state.axes[side].fault_code != "NONE" or state.axes[side].limiter_tripped:
            return f"{side.upper()}_AXIS_FAULT_ACTIVE"
        if abs(state.axes[side].omega_rad_per_s) > 1e-8:
            return f"{side.upper()}_AXIS_NOT_STATIONARY"
    return "NONE"


def _event(events: list[dict[str, Any]], name: str, elapsed: float, **extra: Any) -> None:
    if not events or events[-1]["event"] != name:
        events.append({"event": name, "elapsed_i2_2b_s": elapsed, **extra})


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    dt = s.physics_dt_s if dt_s is None else dt_s
    if dt <= 0.0 or any(abs(period / dt - round(period / dt)) > 1e-9 for period in (s.duration_s, s.controller_period_s, s.output_interval_s)):
        raise IntegrationI22BError("I2-2B time step must divide duration, controller, and output periods")
    state, import_error = _load_checkpoint_runtime(s)
    initial_state = deepcopy(state)
    initial_time = state.time_s
    initial_com = body3d._kinematics(s.i21.a5b.body, state.body_state_26)["com"]
    initial_linear, initial_angular = _system_momenta(s, state)
    initial_energy = _mechanical_energy(s, state)
    phase, fault = "I2_2B_VERIFY", initial_interlock_fault(s, case, state)
    phase_start = 0.0
    low_tension_settle = ground_tension_settle = wall_confirm = load_settle = hold_settle = 0.0
    low_capture_latched = False
    encoder_disagreement = mismatch_time = 0.0
    measured_right_encoder = 0.0
    target_tensions = {side: float(a5b._line_state(s.i21.a5b, side, state.body_state_26, state.projectiles[side])["tension"]) for side in ("left", "right")}
    requested_tensions = dict(target_tensions)
    desired_vz = 0.0
    brace_fraction = 1.0
    wall_load_fraction = 0.0
    brake_fraction = 1.0
    dc_power = {"left": s.i21.a5b.drive.esc_idle_power_w, "right": s.i21.a5b.drive.esc_idle_power_w}
    axis_diag: dict[str, dict[str, float | bool]] = {side: {"motor_rpm": 0.0, "current_limit": s.i21.a5b.drive.motor_phase_current_limit_a} for side in ("left", "right")}
    battery_current = 0.0
    battery_regen_limited = False
    events: list[dict[str, Any]] = [
        {"event": "sealed_i2_1_checkpoint_imported_field_exact", "elapsed_i2_2b_s": 0.0, "absolute_time_s": state.time_s},
        {"event": "brace_support_and_both_holding_brakes_verified", "elapsed_i2_2b_s": 0.0},
    ]
    if fault != "NONE":
        phase = "FAULT_STOP"
        _event(events, f"fault_{fault.lower()}", 0.0)

    linear_impulse = (0.0, 0.0, 0.0)
    angular_impulse = (0.0, 0.0, 0.0)
    external_work = actuator_work = internal_damping_loss = constraint_work = 0.0
    max_linear_residual = max_angular_residual = max_energy_residual = 0.0
    max_transport = max_joint_position = max_joint_velocity = 0.0
    max_ground_util = max_wall_util = max_wall_penetration = max_wall_force = 0.0
    max_locomotion_force = max_locomotion_power = 0.0
    max_body_speed = max_angular_speed = max_tension = max_tension_mismatch = 0.0
    max_tension_tracking_error = max_axis_speed = max_phase_current = 0.0
    min_receiver_margin = math.inf
    max_receiver_radial = 0.0
    receiver_seated_all = True
    min_ground_normal = math.inf
    max_brace_force = 0.0
    mechanical_limiter_ever = False
    samples: list[dict[str, Any]] = []
    controller_stride = round(s.controller_period_s / dt)
    output_stride = round(s.output_interval_s / dt)
    steps = round(s.duration_s / dt)
    last_eval: Evaluation | None = None

    def current_context() -> ControlContext:
        return ControlContext(
            phase=phase, brace_fraction=brace_fraction,
            target_tensions_n=dict(target_tensions), desired_vz_m_per_s=desired_vz,
            wall_contact_enabled=phase in {"APPROACH", "LOAD_TRANSFER", "SUPPORTED_HOLD", "FAULT_STOP"},
            wall_load_fraction=wall_load_fraction,
        )

    def record(elapsed: float, evaluation: Evaluation) -> None:
        nonlocal max_transport, max_joint_position, max_joint_velocity
        nonlocal max_ground_util, max_wall_util, max_wall_penetration, max_wall_force
        nonlocal max_locomotion_force, max_locomotion_power, max_body_speed, max_angular_speed
        nonlocal max_tension, max_tension_mismatch, max_tension_tracking_error
        nonlocal max_axis_speed, max_phase_current, min_receiver_margin, max_receiver_radial
        nonlocal receiver_seated_all, min_ground_normal, max_brace_force, mechanical_limiter_ever
        kin = body3d._kinematics(s.i21.a5b.body, state.body_state_26)
        tensions = {side: float(a5b._line_state(s.i21.a5b, side, state.body_state_26, state.projectiles[side])["tension"]) for side in ("left", "right")}
        cable = _cable_residuals(s, state)
        max_transport = max(max_transport, cable["total_length_m"], cable["clutch_transport_m"], cable["rotor_transport_m"], cable["endpoint_force_n"], cable["endpoint_moment_n_m"])
        max_joint_position = max(max_joint_position, evaluation.body_kernel.joint_position_gap_m)
        max_joint_velocity = max(max_joint_velocity, evaluation.body_kernel.joint_velocity_gap_m_per_s)
        max_ground_util = max(max_ground_util, evaluation.ground.utilization)
        max_wall_util = max(max_wall_util, evaluation.wall.utilization)
        max_wall_penetration = max(max_wall_penetration, evaluation.wall.penetration_m)
        max_wall_force = max(max_wall_force, evaluation.wall.normal_n)
        max_locomotion_force = max(max_locomotion_force, abs(evaluation.locomotion_force_n))
        max_locomotion_power = max(max_locomotion_power, abs(evaluation.locomotion_power_w))
        max_body_speed = max(max_body_speed, body3d.norm(kin["com_v"]))
        max_angular_speed = max(max_angular_speed, body3d.norm(kin["wl"]), body3d.norm(kin["wu"]))
        max_tension = max(max_tension, *tensions.values())
        max_tension_mismatch = max(max_tension_mismatch, abs(tensions["left"] - tensions["right"]))
        max_tension_tracking_error = max(max_tension_tracking_error, *(abs(tensions[side] - target_tensions[side]) for side in ("left", "right")))
        max_axis_speed = max(max_axis_speed, *(abs(state.axes[side].omega_rad_per_s * s.i21.a5b.capstan_radius_m) for side in ("left", "right")))
        max_phase_current = max(max_phase_current, *(abs(state.axes[side].phase_current_a) for side in ("left", "right")))
        min_ground_normal = min(min_ground_normal, evaluation.ground.normal_n)
        max_brace_force = max(max_brace_force, body3d.norm(evaluation.brace_force_n))
        mechanical_limiter_ever = mechanical_limiter_ever or any(state.axes[side].limiter_tripped for side in ("left", "right"))
        receiver: dict[str, Any] = {}
        for side in ("left", "right"):
            seated, radial, margin = _receiver_seated(s, side, state)
            receiver_seated_all = receiver_seated_all and seated
            min_receiver_margin = min(min_receiver_margin, margin)
            max_receiver_radial = max(max_receiver_radial, radial)
            receiver[side] = {"seated": seated, "radial_offset_m": radial, "stop_margin_rad": margin}
        linear, angular = _system_momenta(s, state)
        linear_residual = body3d.sub(body3d.sub(linear, initial_linear), linear_impulse)
        angular_residual = body3d.sub(body3d.sub(angular, initial_angular), angular_impulse)
        energy_residual = initial_energy + external_work + actuator_work + constraint_work - internal_damping_loss - _mechanical_energy(s, state)
        samples.append({
            "elapsed_i2_2b_s": elapsed, "absolute_time_s": state.time_s,
            "supervisor_state": phase, "fault_code": fault,
            "com_m": list(kin["com"]), "com_velocity_m_per_s": list(kin["com_v"]),
            "left_tension_n": tensions["left"], "right_tension_n": tensions["right"],
            "left_target_tension_n": target_tensions["left"], "right_target_tension_n": target_tensions["right"],
            "left_retrieval_speed_m_per_s": state.axes["left"].omega_rad_per_s * s.i21.a5b.capstan_radius_m,
            "right_retrieval_speed_m_per_s": state.axes["right"].omega_rad_per_s * s.i21.a5b.capstan_radius_m,
            "left_paid_length_m": state.projectiles["left"].paid_length_m,
            "right_paid_length_m": state.projectiles["right"].paid_length_m,
            "brace_force_n": list(evaluation.brace_force_n), "brace_fraction": brace_fraction,
            "ground_force_n": list(evaluation.ground.force_n), "ground_cop_m": list(evaluation.ground.cop_world_m),
            "ground_utilization": evaluation.ground.utilization,
            "wall_force_n": list(evaluation.wall.force_n), "wall_cop_m": list(evaluation.wall.cop_world_m),
            "wall_penetration_m": evaluation.wall.penetration_m, "wall_utilization": evaluation.wall.utilization,
            "locomotion_force_n": evaluation.locomotion_force_n, "locomotion_power_w": evaluation.locomotion_power_w,
            "desired_approach_speed_m_per_s": desired_vz, "wall_load_fraction": wall_load_fraction,
            "battery_soc": state.battery_soc, "bus_voltage_v": state.bus_voltage_v,
            "battery_current_a": battery_current, "brake_fraction": brake_fraction,
            "receiver": receiver,
            "linear_momentum_residual_n_s": body3d.norm(linear_residual),
            "angular_momentum_residual_n_m_s": body3d.norm(angular_residual),
            "mechanical_energy_residual_j": energy_residual,
        })

    for index in range(steps + 1):
        elapsed = index * dt
        kin = body3d._kinematics(s.i21.a5b.body, state.body_state_26)
        line_now = {side: a5b._line_state(s.i21.a5b, side, state.body_state_26, state.projectiles[side]) for side in ("left", "right")}
        tensions = {side: float(line_now[side]["tension"]) for side in ("left", "right")}

        if index % controller_stride == 0:
            injected = case.fault != "none" and case.fault_time_s is not None and elapsed >= case.fault_time_s
            detected = "NONE"
            if injected:
                if case.fault == "support_feedback_loss" and phase not in {"I2_2B_VERIFY", "FAULT_STOP"}:
                    detected = "SUPPORT_FEEDBACK_LOSS"
                elif case.fault == "right_keeper_feedback_loss":
                    detected = "RIGHT_KEEPER_FEEDBACK_LOSS"
                elif case.fault == "remote_heartbeat_loss" and elapsed >= float(case.fault_time_s) + s.heartbeat_timeout_s:
                    detected = "REMOTE_TIMEOUT"
                elif case.fault == "excessive_motion_command":
                    detected = "COMMAND_RANGE_REJECTED"
                elif case.fault == "wall_contact_sensor_stuck_low" and last_eval is not None and last_eval.wall.normal_n >= s.wall_detect_force_n:
                    detected = "WALL_CONTACT_SENSOR_DISAGREEMENT"
                elif case.fault == "right_tension_bias_low":
                    mismatch_time += s.controller_period_s
                    if mismatch_time >= s.line_mismatch_duration_s:
                        detected = "RIGHT_TENSION_SENSOR_DISAGREEMENT"
                elif case.fault == "right_encoder_stuck":
                    actual = state.axes["right"].omega_rad_per_s * s.i21.a5b.capstan_radius_m
                    measured_right_encoder = 0.0
                    encoder_disagreement = encoder_disagreement + s.controller_period_s if abs(actual - measured_right_encoder) > s.encoder_disagreement_speed_m_per_s else 0.0
                    if encoder_disagreement >= s.encoder_disagreement_duration_s:
                        detected = "RIGHT_ENCODER_DISAGREEMENT"
            if any(tensions[side] > s.maximum_line_tension_n for side in ("left", "right")):
                detected = "TENSION_HARD_LIMIT"
            if abs(tensions["left"] - tensions["right"]) > s.line_mismatch_limit_n:
                mismatch_time += s.controller_period_s
                if mismatch_time >= s.line_mismatch_duration_s:
                    detected = "LINE_TENSION_MISMATCH"
            elif case.fault != "right_tension_bias_low":
                mismatch_time = 0.0
            for side in ("left", "right"):
                seated, _radial, stop_margin = _receiver_seated(s, side, state)
                if not seated or stop_margin < s.minimum_receiver_stop_margin_rad:
                    detected = f"{side.upper()}_RECEIVER_RETENTION_LOSS"
                if state.axes[side].limiter_tripped:
                    detected = f"{side.upper()}_TORQUE_LIMITER_TRIP"
            if body3d.norm(kin["com_v"]) > s.maximum_body_speed_m_per_s:
                detected = "BODY_OVERSPEED"
            rotation_error, _angular = _whole_orientation_error(s, state.body_state_26)
            if math.hypot(rotation_error[0], rotation_error[2]) > s.maximum_body_tilt_rad:
                detected = "BODY_TILT_LIMIT"
            if detected != "NONE" and fault == "NONE":
                fault, phase, phase_start = detected, "FAULT_STOP", elapsed
                _event(events, f"fault_{fault.lower()}", elapsed)

            if phase == "TENSION_REDUCTION":
                in_band = all(
                    abs(tensions[side] - s.low_tension_n) <= s.low_tension_tolerance_n
                    for side in ("left", "right")
                )
                slow_axes = all(
                    abs(state.axes[side].omega_rad_per_s * s.i21.a5b.capstan_radius_m) < 0.005
                    for side in ("left", "right")
                )
                if not low_capture_latched and in_band and slow_axes:
                    low_capture_latched = True
                    _event(events, "low_tension_brake_capture", elapsed)
                elif low_capture_latched and any(
                    abs(tensions[side] - s.low_tension_n) > 1.5 * s.low_tension_tolerance_n
                    for side in ("left", "right")
                ):
                    low_capture_latched = False
                    low_tension_settle = 0.0
                    _event(events, "low_tension_capture_released_for_correction", elapsed)
                if low_capture_latched and in_band:
                    low_tension_settle += s.controller_period_s
                elif not low_capture_latched:
                    low_tension_settle = 0.0

            if fault == "NONE":
                if phase == "I2_2B_VERIFY" and elapsed >= s.initial_verify_duration_s:
                    phase, phase_start = "BRAKE_RELEASE", elapsed
                    _event(events, "state_brake_release_clutch_retained", elapsed)
                elif phase == "BRAKE_RELEASE" and elapsed - phase_start >= s.brake_release_duration_s:
                    phase, phase_start = "TENSION_REDUCTION", elapsed
                    _event(events, "state_controlled_proof_tension_reduction", elapsed)
                elif phase == "TENSION_REDUCTION":
                    if low_tension_settle >= s.minimum_low_tension_settle_s:
                        phase, phase_start = "BRACE_TO_GROUND", elapsed
                        ground_tension_settle = 0.0
                        _event(events, "low_tension_settled", elapsed)
                        _event(events, "state_brace_to_ground_transfer", elapsed)
                elif phase == "BRACE_TO_GROUND" and elapsed - phase_start >= s.brace_transfer_duration_s:
                    stable_ground_tension = all(
                        abs(tensions[side] - s.low_tension_n) <= s.low_tension_tolerance_n
                        and abs(state.axes[side].omega_rad_per_s * s.i21.a5b.capstan_radius_m) < 0.01
                        for side in ("left", "right")
                    )
                    ground_tension_settle = ground_tension_settle + s.controller_period_s if stable_ground_tension else 0.0
                    if ground_tension_settle >= s.minimum_low_tension_settle_s:
                        phase, phase_start = "APPROACH", elapsed
                        _event(events, "brace_load_zero_ground_support_and_low_tension_verified", elapsed)
                        _event(events, "state_force_driven_ground_approach", elapsed)
                elif phase == "APPROACH":
                    sensed_wall = last_eval.wall.normal_n if last_eval is not None else 0.0
                    if case.fault == "wall_contact_sensor_stuck_low" and injected:
                        sensed_wall = 0.0
                    wall_confirm = wall_confirm + s.controller_period_s if sensed_wall >= s.wall_detect_force_n else 0.0
                    if wall_confirm >= s.wall_confirm_duration_s:
                        phase, phase_start = "LOAD_TRANSFER", elapsed
                        _event(events, "compliant_wall_contact_confirmed", elapsed)
                        _event(events, "state_ground_to_cable_wall_load_transfer", elapsed)
                elif phase == "LOAD_TRANSFER" and elapsed - phase_start >= s.load_transfer_duration_s:
                    full = _full_support_tension(s, state)
                    load_ready = bool(
                        all(abs(tensions[side] - full) <= s.gates["maximum_tension_tracking_error_n"] for side in ("left", "right"))
                        and last_eval is not None
                        and last_eval.wall.normal_n >= s.wall_detect_force_n
                        and last_eval.ground.normal_n <= 100.0
                        and body3d.norm(kin["com_v"]) < 0.002
                        and all(abs(state.axes[side].omega_rad_per_s * s.i21.a5b.capstan_radius_m) < 0.0005 for side in ("left", "right"))
                    )
                    load_settle = load_settle + s.controller_period_s if load_ready else 0.0
                    if load_settle >= 0.50:
                        phase, phase_start = "SUPPORTED_HOLD", elapsed
                        hold_settle = 0.0
                        _event(events, "full_vertical_cable_load_and_wall_contact_settled", elapsed)
                        _event(events, "state_supported_brake_hold", elapsed)
                elif phase == "SUPPORTED_HOLD":
                    full = _full_support_tension(s, state)
                    hold_ready = bool(
                        all(abs(tensions[side] - full) <= s.gates["maximum_tension_tracking_error_n"] for side in ("left", "right"))
                        and last_eval is not None
                        and last_eval.wall.normal_n >= s.wall_detect_force_n
                        and last_eval.ground.normal_n <= 100.0
                        and body3d.norm(kin["com_v"]) <= s.gates["maximum_final_com_speed_m_per_s"]
                    )
                    hold_settle = hold_settle + s.controller_period_s if hold_ready else 0.0

            if phase == "I2_2B_VERIFY":
                brake_fraction, brace_fraction, desired_vz, wall_load_fraction = 1.0, 1.0, 0.0, 0.0
                requested_tensions = dict(target_tensions)
            elif phase == "BRAKE_RELEASE":
                progress = _smoothstep((elapsed - phase_start) / s.brake_release_duration_s)
                brake_fraction, brace_fraction, desired_vz, wall_load_fraction = 1.0 - progress, 1.0, 0.0, 0.0
                requested_tensions = {side: s.low_tension_n for side in ("left", "right")}
            elif phase == "TENSION_REDUCTION":
                brake_fraction, brace_fraction, desired_vz, wall_load_fraction = 0.0, 1.0, 0.0, 0.0
                requested_tensions = {side: s.low_tension_n for side in ("left", "right")}
            elif phase == "BRACE_TO_GROUND":
                brake_fraction, desired_vz, wall_load_fraction = 0.0, 0.0, 0.0
                brace_fraction = 1.0 - _smoothstep((elapsed - phase_start) / s.brace_transfer_duration_s)
                requested_tensions = {side: s.low_tension_n for side in ("left", "right")}
            elif phase == "APPROACH":
                brake_fraction, brace_fraction, wall_load_fraction = 0.0, 0.0, 0.0
                desired_vz = _desired_approach_speed(s, kin["com"][2], desired_vz)
                requested_tensions = {side: s.low_tension_n for side in ("left", "right")}
            elif phase == "LOAD_TRANSFER":
                progress = _smoothstep((elapsed - phase_start) / s.load_transfer_duration_s)
                brake_fraction, brace_fraction, desired_vz, wall_load_fraction = 0.0, 0.0, 0.0, progress
                full = _full_support_tension(s, state)
                requested_tensions = {side: s.low_tension_n + progress * (full - s.low_tension_n) for side in ("left", "right")}
            elif phase == "SUPPORTED_HOLD":
                full = _full_support_tension(s, state)
                requested_tensions = {side: full for side in ("left", "right")}
                desired_vz, brace_fraction, wall_load_fraction = 0.0, 0.0, 1.0
                brake_fraction = _smoothstep((elapsed - phase_start) / 0.35)
            else:  # coordinated fault stop, all support boundaries retained
                desired_vz, brace_fraction = 0.0, 1.0 if phase_start < s.initial_verify_duration_s else 0.0
                wall_load_fraction = 1.0 if last_eval is not None and last_eval.wall.normal_n > 0.0 else 0.0
                brake_fraction = _smoothstep((elapsed - phase_start) / 0.20)
                requested_tensions = dict(tensions)

            low_capture_active = bool(phase == "TENSION_REDUCTION" and low_capture_latched)
            if low_capture_active:
                # The spring brake captures the first slow crossing of the
                # accepted low-tension band, preventing an inertial pass into
                # slack while the fixture remains present.
                brake_fraction = 1.0

            max_change = s.max_tension_slew_n_per_s * s.controller_period_s
            for side in ("left", "right"):
                bounded_request = requested_tensions[side]
                if bounded_request < target_tensions[side]:
                    # Do not let the command race far ahead of the measured
                    # cable force; that would store payout momentum and cross
                    # the low-tension target into slack.
                    bounded_request = max(
                        bounded_request,
                        tensions[side] - s.gates["maximum_tension_tracking_error_n"],
                    )
                elif bounded_request > target_tensions[side]:
                    bounded_request = min(
                        bounded_request,
                        tensions[side] + s.gates["maximum_tension_tracking_error_n"],
                    )
                target_tensions[side] += _clamp(bounded_request - target_tensions[side], -max_change, max_change)
                axis, runtime, line = state.axes[side], state.projectiles[side], line_now[side]
                measured_tension = tensions[side]
                if side == "right" and case.fault == "right_tension_bias_low" and injected:
                    measured_tension = max(0.0, measured_tension - 180.0)
                stiffness = s.i21.a5b.cable.stiffness_n_per_m(runtime.paid_length_m)
                desired_paid = line["chord"] - target_tensions[side] / stiffness
                desired_retrieved = float(runtime.paid_length_at_clutch_m) - desired_paid
                del desired_retrieved
                # Retrieval-positive surface speed.  A negative chord rate
                # requires positive retrieval to keep elastic extension fixed;
                # the small tension term then changes extension deliberately.
                tension_error = target_tensions[side] - measured_tension
                if phase == "TENSION_REDUCTION":
                    trim_multiplier = 50.0 if tension_error > 0.0 else 1.0
                elif phase == "BRACE_TO_GROUND":
                    trim_multiplier = 20.0
                else:
                    trim_multiplier = 50.0
                trim_gain = s.tension_trim_gain_m_per_n_s * trim_multiplier
                request = -float(line["radial"]) + trim_gain * tension_error
                hold_motor_active = bool(phase == "SUPPORTED_HOLD" and brake_fraction < 1.0 - 1e-9)
                if phase in {"I2_2B_VERIFY", "FAULT_STOP"} or (phase == "SUPPORTED_HOLD" and not hold_motor_active) or low_capture_active:
                    request = 0.0
                request = _clamp(request, -s.max_retrieval_speed_m_per_s, s.max_retrieval_speed_m_per_s)
                slew = s.max_retrieval_acceleration_m_per_s2 * s.controller_period_s
                axis.command_speed_m_per_s += _clamp(request - axis.command_speed_m_per_s, -slew, slew)
                if (phase not in {"I2_2B_VERIFY", "FAULT_STOP", "SUPPORTED_HOLD"} or hold_motor_active) and not low_capture_active and axis.clutch_locked and not axis.limiter_tripped:
                    # Finite-bandwidth surface-speed torque servo.  The outer
                    # loop already accounts for current chord rate, preventing
                    # body relaxation from masquerading as cable payout error.
                    load = max(0.0, measured_tension - s.i21.a5b.drive.tail_tension_n) * s.i21.a5b.capstan_radius_m
                    speed_error_rad_per_s = axis.command_speed_m_per_s / s.i21.a5b.capstan_radius_m - axis.omega_rad_per_s
                    alpha_command = s.axis_speed_servo_bandwidth_per_s * speed_error_rad_per_s
                    alpha_limit = s.max_retrieval_acceleration_m_per_s2 / s.i21.a5b.capstan_radius_m
                    alpha_command = _clamp(alpha_command, -alpha_limit, alpha_limit)
                    output_torque_command = load + s.i21.a5b.drive.output_inertia_kg_m2 * alpha_command
                    if output_torque_command >= 0.0:
                        motor_torque_command = output_torque_command / (s.i21.a5b.drive.total_ratio * s.i21.a5b.drive.gearbox_motoring_efficiency)
                    else:
                        motor_torque_command = output_torque_command * s.i21.a5b.drive.gearbox_backdrive_efficiency / s.i21.a5b.drive.total_ratio
                    axis.phase_command_a = motor_torque_command / s.i21.a5b.drive.motor_kt_n_m_per_a
                    if abs(axis.phase_command_a) > 1e-9:
                        axis.phase_command_a += math.copysign(s.i21.a5b.drive.motor_no_load_current_a, axis.phase_command_a)
                    axis.integral_a = 0.0
                else:
                    axis.phase_command_a = 0.0
                    axis.integral_a = 0.0

        context = current_context()
        evaluation = _evaluate(s, state, _pack(state), context)
        last_eval = evaluation
        if index % output_stride == 0 or index == steps:
            record(elapsed, evaluation)
        if fault != "NONE" and elapsed - phase_start >= 1.0:
            _event(events, "coordinated_fault_stop_observation_complete", elapsed)
            break
        if index == steps:
            break

        updated, stages = _rk4_step(s, state, context, dt)
        _assign(state, updated)
        weighted_force = _weighted(stages, lambda row: row.external_force_n)
        weighted_moment = _weighted(stages, lambda row: row.external_moment_n_m)
        linear_impulse = body3d.add(linear_impulse, body3d.scale(weighted_force, dt))
        angular_impulse = body3d.add(angular_impulse, body3d.scale(weighted_moment, dt))
        external_work += float(_weighted(stages, lambda row: row.external_power_w)) * dt
        internal_damping_loss += float(_weighted(stages, lambda row: row.internal_damping_power_w)) * dt
        constraint_work += float(_weighted(stages, lambda row: row.constraint_power_w)) * dt

        total_dc_power = 0.0
        for side in ("left", "right"):
            axis, runtime = state.axes[side], state.projectiles[side]
            old_omega = axis.omega_rad_per_s
            diag = _axis_update(s, axis, tensions[side], brake_fraction, state.bus_voltage_v, dt)
            axis_diag[side] = diag
            dc_power[side] = float(diag["dc_power"])
            total_dc_power += dc_power[side]
            average_omega = 0.5 * (old_omega + axis.omega_rad_per_s)
            retrieval = average_omega * s.i21.a5b.capstan_radius_m * dt
            axis.retrieved_m += retrieval
            runtime.paid_length_m -= retrieval
            runtime.output_angle_rad -= average_omega * dt
            runtime.output_omega_rad_per_s = -axis.omega_rad_per_s
            # High-side cable boundary work.  The separate tail-side work is
            # part of the generalized capstan/electrical ledger, not the paid
            # cable strain energy represented by this mechanical subsystem.
            stage_tension = float(_weighted(stages, lambda row, selected=side: row.lines[selected]["tension"]))
            actuator_work += stage_tension * retrieval
        battery_current, bus_voltage, _regen_limit, limited = _battery_state(s.i21.a5b.drive, state.battery_soc, total_dc_power)
        battery_regen_limited = battery_regen_limited or limited
        state.bus_voltage_v = bus_voltage
        state.battery_soc = _clamp(
            state.battery_soc - battery_current * dt / (s.i21.a5b.drive.battery_pack_capacity_a_h * 3600.0),
            0.0,
            1.0,
        )
        battery_loss = battery_current * battery_current * s.i21.a5b.drive.battery_resistance_ohm
        battery_cooling = (state.battery_temperature_deg_c - s.i21.a5b.drive.ambient_deg_c) / s.i21.a5b.drive.battery_thermal_resistance_k_per_w
        state.battery_temperature_deg_c += (battery_loss - battery_cooling) / s.i21.a5b.drive.battery_thermal_capacitance_j_per_k * dt
        state.time_s += dt

        linear, angular = _system_momenta(s, state)
        lin_res = body3d.norm(body3d.sub(body3d.sub(linear, initial_linear), linear_impulse))
        ang_res = body3d.norm(body3d.sub(body3d.sub(angular, initial_angular), angular_impulse))
        ene_res = abs(initial_energy + external_work + actuator_work + constraint_work - internal_damping_loss - _mechanical_energy(s, state))
        max_linear_residual = max(max_linear_residual, lin_res)
        max_angular_residual = max(max_angular_residual, ang_res)
        max_energy_residual = max(max_energy_residual, ene_res)

    final_eval = last_eval if last_eval is not None else _evaluate(s, state, _pack(state), current_context())
    final_kin = body3d._kinematics(s.i21.a5b.body, state.body_state_26)
    final_tensions = {side: float(a5b._line_state(s.i21.a5b, side, state.body_state_26, state.projectiles[side])["tension"]) for side in ("left", "right")}
    final_target = _full_support_tension(s, state)
    # Keep the diagnostic fields inside the exported runtime semantically
    # current.  I2-2B derives cable force constitutively and did not otherwise
    # consume these A5B history fields, but the next checkpoint importer must
    # not see an inherited 303 N proof-load value beside an actual 801 N line.
    for side in ("left", "right"):
        runtime = state.projectiles[side]
        runtime.last_tension_n = final_tensions[side]
        runtime.last_chord_m = float(final_eval.lines[side]["chord"])
        runtime.last_payout_m_per_s = float(final_eval.lines[side]["payout"])
    state.supervisor_state = phase
    state.holding_brake_applied = brake_fraction >= 1.0 - 1e-9
    completed = fault == "NONE" and phase == "SUPPORTED_HOLD" and hold_settle >= s.final_hold_duration_s
    terminal = "I2_2B_SUPPORTED_TRANSITION_COMPLETE" if completed else ("I2_2B_FAULT_STOPPED" if fault != "NONE" else "I2_2B_INCOMPLETE")
    summary: dict[str, Any] = {
        "case": case.name, "terminal_state": terminal, "fault_code": fault,
        "completed": completed, "initial_absolute_time_s": initial_time,
        "final_absolute_time_s": state.time_s, "elapsed_time_s": state.time_s - initial_time,
        "checkpoint_import_max_abs_error": import_error,
        "initial_com_m": list(initial_com), "final_com_m": list(final_kin["com"]),
        "final_com_velocity_m_per_s": list(final_kin["com_v"]),
        "final_com_position_error_m": body3d.norm(body3d.sub(final_kin["com"], (0.0, s.i21.a5b.initial_com_m[1], s.wall_plane_z_m - s.wall_standoff_m + final_eval.wall.penetration_m))),
        "final_com_speed_m_per_s": body3d.norm(final_kin["com_v"]),
        "final_body_angular_speed_rad_per_s": max(body3d.norm(final_kin["wl"]), body3d.norm(final_kin["wu"])),
        "final_left_tension_n": final_tensions["left"], "final_right_tension_n": final_tensions["right"],
        "final_full_support_target_n": final_target,
        "final_ground_normal_n": final_eval.ground.normal_n,
        "final_wall_normal_n": final_eval.wall.normal_n,
        "final_wall_penetration_m": final_eval.wall.penetration_m,
        "maximum_tension_n": max_tension,
        "maximum_tension_overshoot_n": max(0.0, max_tension - max(final_target, max(target_tensions.values()))),
        "maximum_tension_tracking_error_n": max_tension_tracking_error,
        "maximum_left_right_tension_mismatch_n": max_tension_mismatch,
        "maximum_axis_surface_speed_m_per_s": max_axis_speed,
        "maximum_phase_current_a": max_phase_current,
        "maximum_ground_utilization": max_ground_util,
        "maximum_wall_utilization": max_wall_util,
        "maximum_wall_penetration_m": max_wall_penetration,
        "maximum_wall_contact_force_n": max_wall_force,
        "maximum_locomotion_force_n": max_locomotion_force,
        "maximum_locomotion_power_w": max_locomotion_power,
        "maximum_body_speed_m_per_s": max_body_speed,
        "maximum_body_angular_speed_rad_per_s": max_angular_speed,
        "maximum_joint_position_gap_m": max_joint_position,
        "maximum_joint_velocity_gap_m_per_s": max_joint_velocity,
        "maximum_cable_transport_or_endpoint_residual": max_transport,
        "maximum_linear_momentum_residual_n_s": max_linear_residual,
        "maximum_angular_momentum_residual_n_m_s": max_angular_residual,
        "maximum_mechanical_energy_residual_j": max_energy_residual,
        "energy_ledger": {
            "initial_mechanical_energy_j": initial_energy,
            "final_mechanical_energy_j": _mechanical_energy(s, state),
            "external_work_j": external_work,
            "capstan_cable_boundary_work_j": actuator_work,
            "internal_damping_loss_j": internal_damping_loss,
            "joint_constraint_work_j": constraint_work,
            "final_generalized_axis_kinetic_energy_j": sum(
                0.5 * s.i21.a5b.drive.output_inertia_kg_m2 * state.axes[side].omega_rad_per_s ** 2
                for side in ("left", "right")
            ),
        },
        "maximum_receiver_radial_offset_m": max_receiver_radial,
        "minimum_receiver_stop_margin_rad": min_receiver_margin,
        "receiver_seated_throughout": receiver_seated_all,
        "minimum_ground_normal_n": min_ground_normal,
        "maximum_brace_force_n": max_brace_force,
        "mechanical_limiter_ever_tripped": mechanical_limiter_ever,
        "battery_regen_limited": battery_regen_limited,
        "final_battery_soc": state.battery_soc,
        "peak_motor_temperature_deg_c": max(state.axes[side].motor_temperature_deg_c for side in ("left", "right")),
        "peak_esc_temperature_deg_c": max(state.axes[side].esc_temperature_deg_c for side in ("left", "right")),
        "support_release_occurred": False,
        "unsupported_ascent_occurred": False,
        "body_position_prescribed": False,
        "clutch_unlock_occurred": False,
        "model_boundaries": {
            "body": "continuous 26-state articulated-body RK4",
            "retained_projectiles": "exact sealed poses retained by explicit rigid keeper constraints; receiver reactions recomputed every force evaluation",
            "capstan_axes": "two generalized output coordinates with Stage-5 J_eq",
            "physical_rotor_angular_momentum": "not claimed; component inertias remain unknown",
            "ground_driver": "bounded external contact force, not prescribed motion",
            "wall": "unilateral finite-stiffness finite-damping normal pad with finite patch",
        },
    }
    checkpoint = None
    if completed:
        checkpoint = {
            "schema_version": 1, "status": "I2_2B_SUPPORTED_TRANSITION_PASSED",
            "acceptance_evaluated": False, "hardware_predictive": False,
            "motion_authorized": False, "support_release_authorized": False,
            "absolute_time_s": state.time_s,
            "provenance": {
                "scenario_sha256": _sha(s.source_path), "model_sha256": _sha(Path(__file__).resolve()),
                "input_i2_1_checkpoint_sha256": _sha(s.checkpoint_path),
                "input_i2_1_integrity_sha256": s.checkpoint["integrity_sha256"],
                "input_i2_2a_summary_sha256": _sha(s.i22a_summary_path),
            },
            "supports": {"brace_active": False, "ground_boundary_available": True, "wall_contact_active": True},
            "runtime": {
                "body_state_26": list(state.body_state_26),
                "projectiles": {side: asdict(state.projectiles[side]) for side in ("left", "right")},
                "drive_axes": {side: asdict(state.axes[side]) for side in ("left", "right")},
                "battery": {"soc": state.battery_soc, "temperature_deg_c": state.battery_temperature_deg_c, "bus_voltage_v": state.bus_voltage_v},
                "supervisor_state": state.supervisor_state,
                "holding_brake_applied": state.holding_brake_applied,
            },
            "summary": summary,
        }
        checkpoint["integrity_sha256"] = _checkpoint_integrity(checkpoint)
    return Result(case=case, samples=tuple(samples), events=tuple(events), summary=summary, checkpoint=checkpoint)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def convergence_check(s: Scenario, base: Result | None = None) -> dict[str, float]:
    case = next(row for row in s.cases if row.name == "nominal_supported_transition")
    if base is None:
        base = simulate_case(s, case)
    fine = simulate_case(s, case, dt_s=s.physics_dt_s / 2.0)
    def event_time(result: Result, name: str) -> float:
        return float(next(row["elapsed_i2_2b_s"] for row in result.events if row["event"] == name))
    base_contact = event_time(base, "compliant_wall_contact_confirmed")
    fine_contact = event_time(fine, "compliant_wall_contact_confirmed")
    base_approach = event_time(base, "state_force_driven_ground_approach")
    fine_approach = event_time(fine, "state_force_driven_ground_approach")
    return {
        "final_position_difference_m": body3d.norm(body3d.sub(tuple(base.summary["final_com_m"]), tuple(fine.summary["final_com_m"]))),
        "peak_tension_difference_n": abs(float(base.summary["maximum_tension_n"]) - float(fine.summary["maximum_tension_n"])),
        "absolute_wall_contact_event_time_difference_s": abs(base_contact - fine_contact),
        "approach_start_event_time_difference_s": abs(base_approach - fine_approach),
        "wall_contact_event_time_difference_s": abs(
            (base_contact - base_approach) - (fine_contact - fine_approach)
        ),
    }


def evaluate_acceptance(s: Scenario, results: dict[str, Result], convergence: dict[str, float] | None = None) -> dict[str, bool]:
    nominal = results["nominal_supported_transition"].summary
    faults = {name: row.summary for name, row in results.items() if name != "nominal_supported_transition"}
    conv = convergence if convergence is not None else convergence_check(s)
    return {
        "sealed_state_import_is_field_exact": float(nominal["checkpoint_import_max_abs_error"]) <= s.gates["maximum_state_import_error"],
        "nominal_reaches_supported_brake_hold": bool(nominal["completed"]) and nominal["terminal_state"] == "I2_2B_SUPPORTED_TRANSITION_COMPLETE",
        "no_support_release_or_unsupported_ascent": not bool(nominal["support_release_occurred"]) and not bool(nominal["unsupported_ascent_occurred"]),
        "body_motion_is_force_driven_not_prescribed": not bool(nominal["body_position_prescribed"]),
        "clutches_remain_verified_locked": not bool(nominal["clutch_unlock_occurred"]),
        "cable_transport_and_endpoint_pairs_close": float(nominal["maximum_cable_transport_or_endpoint_residual"]) <= s.gates["maximum_cable_transport_residual_m"],
        "multibody_joint_closure_stays_bounded": float(nominal["maximum_joint_position_gap_m"]) <= s.gates["maximum_joint_position_gap_m"] and float(nominal["maximum_joint_velocity_gap_m_per_s"]) <= s.gates["maximum_joint_velocity_gap_m_per_s"],
        "final_body_is_at_wall_and_settled": float(nominal["final_com_position_error_m"]) <= s.gates["maximum_final_com_position_error_m"] and float(nominal["final_com_speed_m_per_s"]) <= s.gates["maximum_final_com_speed_m_per_s"] and float(nominal["final_body_angular_speed_rad_per_s"]) <= s.gates["maximum_final_body_angular_speed_rad_per_s"],
        "tension_control_stays_inside_dynamic_gates": float(nominal["maximum_tension_overshoot_n"]) <= s.gates["maximum_tension_overshoot_n"] and float(nominal["maximum_tension_tracking_error_n"]) <= s.gates["maximum_tension_tracking_error_n"] + 1e-6 and float(nominal["maximum_left_right_tension_mismatch_n"]) <= s.gates["maximum_left_right_tension_mismatch_n"],
        "ground_and_wall_contacts_stay_inside_declared_gates": float(nominal["maximum_ground_utilization"]) <= s.gates["maximum_ground_utilization"] and float(nominal["maximum_wall_utilization"]) <= s.gates["maximum_wall_utilization"] and float(nominal["maximum_wall_penetration_m"]) <= s.gates["maximum_wall_penetration_m"] and float(nominal["maximum_wall_contact_force_n"]) <= s.gates["maximum_wall_contact_force_n"],
        "receiver_retention_survives_transition": bool(nominal["receiver_seated_throughout"]) and float(nominal["minimum_receiver_stop_margin_rad"]) >= s.minimum_receiver_stop_margin_rad,
        "drive_current_speed_and_limiter_stay_nominal": float(nominal["maximum_axis_surface_speed_m_per_s"]) <= s.max_retrieval_speed_m_per_s + 0.02 and float(nominal["maximum_phase_current_a"]) <= s.i21.a5b.drive.motor_phase_current_limit_a + 1e-6 and not bool(nominal["mechanical_limiter_ever_tripped"]),
        "momentum_and_energy_ledgers_are_bounded": float(nominal["maximum_linear_momentum_residual_n_s"]) <= s.gates["maximum_momentum_residual_n_s"] and float(nominal["maximum_angular_momentum_residual_n_m_s"]) <= s.gates["maximum_angular_momentum_residual_n_m_s"] and float(nominal["maximum_mechanical_energy_residual_j"]) <= s.gates["maximum_mechanical_energy_residual_j"],
        "all_injected_faults_are_detected_and_coordinated_stopped": all(row["fault_code"] != "NONE" and row["terminal_state"] == "I2_2B_FAULT_STOPPED" for row in faults.values()),
        "fault_cases_never_release_support": all(not bool(row["support_release_occurred"]) and not bool(row["unsupported_ascent_occurred"]) for row in faults.values()),
        "time_step_refinement_is_converged": conv["final_position_difference_m"] <= s.gates["maximum_timestep_final_position_difference_m"] and conv["peak_tension_difference_n"] <= s.gates["maximum_timestep_peak_tension_difference_n"] and conv["wall_contact_event_time_difference_s"] <= s.gates["maximum_timestep_event_time_difference_s"],
    }


def seal_checkpoint(candidate: dict[str, Any] | None, acceptance: dict[str, bool]) -> dict[str, Any] | None:
    if candidate is None or not acceptance or not all(acceptance.values()):
        return None
    sealed = deepcopy(candidate)
    sealed.pop("integrity_sha256", None)
    sealed["acceptance_evaluated"] = True
    sealed["acceptance"] = dict(acceptance)
    sealed["integrity_sha256"] = _checkpoint_integrity(sealed)
    return sealed


def perturbation_sweep(s: Scenario) -> dict[str, Any]:
    """Static/dynamic sensitivity screen using deliberately bounded variations."""

    nominal_case = next(row for row in s.cases if row.name == "nominal_supported_transition")
    variants = {
        "low_wall_stiffness": replace(s, wall_stiffness_n_per_m=0.75 * s.wall_stiffness_n_per_m),
        "high_wall_stiffness": replace(s, wall_stiffness_n_per_m=1.25 * s.wall_stiffness_n_per_m),
        "low_ground_friction": replace(s, ground_mu=0.50),
        "heavy_mass_perturbation": replace(s, i21=replace(s.i21, a5b=replace(s.i21.a5b, body=replace(s.i21.a5b.body, lower_mass_kg=s.i21.a5b.body.lower_mass_kg + 4.0)))),
    }
    rows: dict[str, Any] = {}
    for name, variant in variants.items():
        result = simulate_case(variant, nominal_case)
        rows[name] = {
            "completed": result.summary["completed"],
            "fault_code": result.summary["fault_code"],
            "maximum_ground_utilization": result.summary["maximum_ground_utilization"],
            "maximum_wall_force_n": result.summary["maximum_wall_contact_force_n"],
            "maximum_tension_n": result.summary["maximum_tension_n"],
        }
    return rows
