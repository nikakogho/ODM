"""Integration I2-1: continuous brake-held 3D state after A5B capture.

The model deliberately cannot release the braced fixture or command motion.  It
exists to prove that the A5B snapshot is a runnable equilibrium rather than a
static serialization trick.  This remains a reduced development model, not a
hardware or personnel-safety prediction.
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
from . import stage08a_multibody_3d as body3d
from .anchor_a5b_continuous_capture_3d import I2RuntimeState, ProjectileRuntime
from .stage05_control import _battery_state


Vec3 = body3d.Vec3
Quat = body3d.Quat


class IntegrationI2Error(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value, actual = float(item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise IntegrationI2Error(f"invalid measurement {key!r}") from exc
    if not math.isfinite(value) or actual != unit:
        raise IntegrationI2Error(f"{key!r} must be finite and use {unit!r}")
    return value


def _v(data: dict[str, Any], key: str, unit: str) -> Vec3:
    try:
        item = data[key]
        value, actual = tuple(float(v) for v in item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise IntegrationI2Error(f"invalid vector {key!r}") from exc
    if actual != unit or len(value) != 3 or not all(math.isfinite(v) for v in value):
        raise IntegrationI2Error(f"{key!r} must be a finite three-vector using {unit!r}")
    return value  # type: ignore[return-value]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _norm_quat_difference(a: Quat, b: Quat) -> float:
    direct = math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(4)))
    opposite = math.sqrt(sum((a[i] + b[i]) ** 2 for i in range(4)))
    return min(direct, opposite)


def _derate(temperature: float, start: float, stop: float) -> float:
    if temperature <= start:
        return 1.0
    return max(0.0, min(1.0, (stop - temperature) / (stop - start)))


def capstan_internal_torque_ledger(
    *,
    high_tension_n: float,
    tail_tension_n: float,
    radius_m: float,
    drive_torque_n_m: float,
    brake_torque_n_m: float,
    relative_speed_rad_per_s: float,
) -> dict[str, float]:
    """Return the internal rotor/housing pair without an external line double count.

    Positive scalar torque and speed use the retrieval coordinate.  The brake
    value follows the Stage 5 convention: it is subtracted in the rotor
    equation.  Every rotor component has an exactly opposite housing reaction.
    """

    if min(high_tension_n, tail_tension_n, radius_m) < 0.0:
        raise IntegrationI2Error("capstan ledger inputs must be nonnegative")
    if tail_tension_n > high_tension_n:
        raise IntegrationI2Error(
            "high-side capstan tension must be greater than or equal to tail tension"
        )
    load = (high_tension_n - tail_tension_n) * radius_m
    rotor_drive = drive_torque_n_m
    rotor_line = -load
    rotor_brake = -brake_torque_n_m
    rotor_sum = rotor_drive + rotor_line + rotor_brake
    housing_drive = -rotor_drive
    housing_line = -rotor_line
    housing_brake = -rotor_brake
    housing_sum = housing_drive + housing_line + housing_brake
    return {
        "load_torque_n_m": load,
        "rotor_sum_n_m": rotor_sum,
        "housing_sum_n_m": housing_sum,
        "pair_residual_n_m": rotor_sum + housing_sum,
        "generalized_pair_power_w": rotor_sum * relative_speed_rad_per_s,
        "component_pair_power_residual_w": (
            (rotor_drive + housing_drive) * relative_speed_rad_per_s
            + (rotor_line + housing_line) * relative_speed_rad_per_s
            + (rotor_brake + housing_brake) * relative_speed_rad_per_s
        ),
    }


def _update_hold_axis(
    s: Scenario,
    axis: Any,
    high_line_tension_n: float,
    bus_voltage_v: float,
    dt: float,
) -> dict[str, float | bool]:
    """Advance the brake-held generalized axis with explicit high/low tension.

    Stage 5 used high-line tension times radius as a conservative drivetrain
    screen.  I2 freezes the actual capstan topology: the rotor load is
    ``(T_high - T_tail) * R``.  The full high-line resultant remains applied
    once, and only once, at the reduced fairlead.
    """

    drive = s.a5b.drive
    motor_speed = axis.omega_rad_per_s * drive.total_ratio
    motor_rpm = motor_speed * 60.0 / (2.0 * math.pi)
    motor_derate = _derate(
        axis.motor_temperature_deg_c,
        drive.motor_derate_start_deg_c,
        drive.motor_shutdown_deg_c,
    )
    esc_derate = _derate(
        axis.esc_temperature_deg_c,
        drive.esc_derate_start_deg_c,
        drive.esc_shutdown_deg_c,
    )
    thermal_limit = drive.motor_phase_current_limit_a * min(motor_derate, esc_derate)
    voltage_limit = max(
        0.0,
        (
            bus_voltage_v * drive.esc_modulation
            - abs(drive.motor_ke_v_s_per_rad * motor_speed)
        ) / drive.motor_resistance_ohm,
    )
    current_limit = min(thermal_limit, voltage_limit)
    phase_target = max(
        -drive.motor_brake_current_limit_a,
        min(current_limit, axis.phase_command_a),
    )
    axis.phase_current_a += (
        (phase_target - axis.phase_current_a) / drive.current_loop_tau_s * dt
    )
    effective_current = (
        math.copysign(
            max(abs(axis.phase_current_a) - drive.motor_no_load_current_a, 0.0),
            axis.phase_current_a,
        )
        if abs(axis.phase_current_a) > 1e-12 else 0.0
    )
    motor_torque = drive.motor_kt_n_m_per_a * effective_current
    if motor_torque >= 0.0:
        drive_torque = motor_torque * drive.total_ratio * drive.gearbox_motoring_efficiency
        gearbox_loss = max(
            0.0,
            motor_torque * motor_speed - drive_torque * axis.omega_rad_per_s,
        )
    else:
        drive_torque = motor_torque * drive.total_ratio / drive.gearbox_backdrive_efficiency
        gearbox_loss = max(
            0.0,
            abs(drive_torque * axis.omega_rad_per_s) - abs(motor_torque * motor_speed),
        )
    axis.overload_time_s = (
        axis.overload_time_s + dt
        if abs(motor_torque) > drive.limiter_input_setting_n_m else 0.0
    )
    if axis.overload_time_s >= drive.limiter_trip_delay_s and not axis.limiter_tripped:
        axis.limiter_tripped = True
        axis.fault_code = "TORQUE_LIMITER_TRIP"
        drive_torque = 0.0
    if not axis.clutch_locked or axis.limiter_tripped:
        drive_torque = 0.0
    topology = capstan_internal_torque_ledger(
        high_tension_n=high_line_tension_n,
        tail_tension_n=drive.tail_tension_n,
        radius_m=drive.capstan_radius_m,
        drive_torque_n_m=drive_torque,
        brake_torque_n_m=0.0,
        relative_speed_rad_per_s=axis.omega_rad_per_s,
    )
    load_torque = topology["load_torque_n_m"]
    brake_capacity = drive.brake_output_torque_n_m
    pre_brake = drive_torque - load_torque
    static = abs(axis.omega_rad_per_s) < 1e-5 and abs(pre_brake) <= brake_capacity
    if static:
        brake_torque, next_omega = pre_brake, 0.0
    else:
        reference = axis.omega_rad_per_s if abs(axis.omega_rad_per_s) >= 1e-5 else pre_brake
        brake_torque = math.copysign(brake_capacity, reference)
        next_omega = axis.omega_rad_per_s + (
            pre_brake - brake_torque
        ) / drive.output_inertia_kg_m2 * dt
        if axis.omega_rad_per_s * next_omega < 0.0 and abs(pre_brake) <= brake_capacity:
            next_omega = 0.0
    axis.omega_rad_per_s = next_omega
    motor_mechanical_power = motor_torque * motor_speed
    motor_loss = drive.motor_resistance_ohm * axis.phase_current_a * axis.phase_current_a
    motor_terminal_power = motor_mechanical_power + motor_loss
    dc_power = (
        motor_terminal_power / drive.esc_efficiency + drive.esc_idle_power_w
        if motor_terminal_power >= 0.0
        else motor_terminal_power * drive.esc_efficiency + drive.esc_idle_power_w
    )
    esc_loss = max(abs(dc_power - motor_terminal_power), drive.esc_idle_power_w)
    motor_cooling_w = (
        (axis.motor_temperature_deg_c - drive.ambient_deg_c)
        / drive.motor_thermal_resistance_k_per_w
    )
    esc_cooling_w = (
        (axis.esc_temperature_deg_c - drive.ambient_deg_c)
        / drive.esc_thermal_resistance_k_per_w
    )
    axis.motor_temperature_deg_c += (
        motor_loss - motor_cooling_w
    ) / drive.motor_thermal_capacitance_j_per_k * dt
    axis.esc_temperature_deg_c += (
        esc_loss - esc_cooling_w
    ) / drive.esc_thermal_capacitance_j_per_k * dt
    axis.brake_energy_j += abs(brake_torque * axis.omega_rad_per_s) * dt
    axis.gearbox_loss_j += gearbox_loss * dt
    axis.motor_loss_j += motor_loss * dt
    axis.esc_loss_j += esc_loss * dt
    return {
        "motor_rpm": motor_rpm,
        "drive_torque": drive_torque,
        "brake_torque": brake_torque,
        "load_torque": load_torque,
        "dc_power": dc_power,
        "motor_mechanical_power": motor_mechanical_power,
        "motor_loss": motor_loss,
        "esc_loss": esc_loss,
        "gearbox_loss": gearbox_loss,
        "motor_cooling_w": motor_cooling_w,
        "esc_cooling_w": esc_cooling_w,
        "static_brake": static,
    }


@dataclass(frozen=True)
class Case:
    name: str
    initial_support_feedback: bool = True
    fault: str = "none"
    fault_time_s: float | None = None


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    a5b_scenario_path: Path
    snapshot_path: Path
    a5b: a5b.Scenario
    input_snapshot: dict[str, Any]
    duration_s: float
    physics_dt_s: float
    output_interval_s: float
    motion_command_m_per_s: float
    left_mount_point_upper_local_m: Vec3
    right_mount_point_upper_local_m: Vec3
    left_shaft_axis_upper_local: Vec3
    right_shaft_axis_upper_local: Vec3
    left_retrieval_radial_upper_local: Vec3
    right_retrieval_radial_upper_local: Vec3
    line_resultant_at_fairlead: bool
    gates: dict[str, float]
    cases: tuple[Case, ...]


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[dict[str, Any], ...]
    events: tuple[dict[str, Any], ...]
    summary: dict[str, Any]
    checkpoint: dict[str, Any] | None


@dataclass(frozen=True)
class StageEvaluation:
    derivative: tuple[float, ...]
    external_force_n: Vec3
    external_moment_n_m: Vec3
    external_non_gravity_power_w: float
    internal_damping_power_w: float
    constraint_power_w: float
    lines: dict[str, dict[str, Any]]
    contacts: dict[str, dict[str, Any]]
    support_force_n: Vec3
    support_torque_n_m: Vec3
    support_horizontal_utilization: float
    support_moment_utilization: float
    support_saturated: bool
    maximum_internal_torque_pair_residual_n_m: float
    maximum_rotor_equilibrium_residual_n_m: float
    stationarity: dict[str, Any]
    body_kernel: body3d.BodyKernelResult


def load_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("hardware_predictive") is not False:
        raise IntegrationI2Error("I2-1 requires schema 1 and hardware_predictive=false")
    root = source.parent.parent
    dependencies = data["dependencies"]
    a5b_scenario_path = (root / dependencies["anchor_a5b_scenario"]).resolve()
    snapshot_path = (root / dependencies["anchor_a5b_snapshot"]).resolve()
    parent = a5b.load_scenario(a5b_scenario_path)
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    a5b.validate_i2_snapshot(parent, snapshot)
    runtime = data["runtime"]
    mount = data["drivetrain_mount"]
    left_axis = body3d.unit(_v(mount, "left_capstan_shaft_axis_upper_local", "ratio"))
    right_axis = body3d.unit(_v(mount, "right_capstan_shaft_axis_upper_local", "ratio"))
    left_radial = body3d.unit(_v(mount, "left_positive_retrieval_radial_upper_local", "ratio"))
    right_radial = body3d.unit(_v(mount, "right_positive_retrieval_radial_upper_local", "ratio"))
    if not bool(mount.get("line_resultant_already_applied_at_reduced_fairlead")):
        raise IntegrationI2Error("I2-1 requires one explicit line-resultant system boundary")
    cases = tuple(Case(name=name, **row) for name, row in data["cases"].items())
    allowed_faults = {
        "none", "support_feedback_loss", "right_brake_feedback_loss", "motion_command_attempt",
        "right_keeper_feedback_loss",
    }
    for case in cases:
        if case.fault not in allowed_faults:
            raise IntegrationI2Error(f"unsupported I2-1 fault {case.fault!r}")
        if case.fault == "none" and case.fault_time_s is not None:
            raise IntegrationI2Error("fault time supplied without a fault")
        if case.fault != "none" and (
            case.fault_time_s is None or case.fault_time_s < 0.0
        ):
            raise IntegrationI2Error("live I2-1 faults require a nonnegative time")
    scenario = Scenario(
        scenario_id=str(data["scenario_id"]),
        source_path=source,
        a5b_scenario_path=a5b_scenario_path,
        snapshot_path=snapshot_path,
        a5b=parent,
        input_snapshot=snapshot,
        duration_s=_m(runtime, "hold_duration", "s"),
        physics_dt_s=_m(runtime, "physics_time_step", "s"),
        output_interval_s=_m(runtime, "output_interval", "s"),
        motion_command_m_per_s=_m(runtime, "motion_command", "m_per_s"),
        left_mount_point_upper_local_m=_v(mount, "left_capstan_mount_point_upper_local", "m"),
        right_mount_point_upper_local_m=_v(mount, "right_capstan_mount_point_upper_local", "m"),
        left_shaft_axis_upper_local=left_axis,
        right_shaft_axis_upper_local=right_axis,
        left_retrieval_radial_upper_local=left_radial,
        right_retrieval_radial_upper_local=right_radial,
        line_resultant_at_fairlead=True,
        gates={key: float(value) for key, value in data["development_gates"].items()},
        cases=cases,
    )
    if scenario.motion_command_m_per_s != 0.0:
        raise IntegrationI2Error("I2-1 scenario may not request motion")
    for period in (scenario.duration_s, scenario.output_interval_s):
        ratio = period / scenario.physics_dt_s
        if ratio < 1.0 or abs(ratio - round(ratio)) > 1e-10:
            raise IntegrationI2Error("physics step must divide duration and output interval")
    mirror = lambda v: (-v[0], v[1], v[2])
    axial_mirror = lambda v: (v[0], -v[1], -v[2])
    if body3d.norm(body3d.sub(scenario.right_mount_point_upper_local_m, mirror(scenario.left_mount_point_upper_local_m))) > 1e-12:
        raise IntegrationI2Error("capstan mount points do not form a sagittal mirror")
    if body3d.norm(body3d.sub(right_axis, axial_mirror(left_axis))) > 1e-12:
        raise IntegrationI2Error("shaft axial vectors do not use det(M)M mirror semantics")
    if body3d.norm(body3d.sub(right_radial, mirror(left_radial))) > 1e-12:
        raise IntegrationI2Error("capstan radial vectors do not form a polar mirror")
    for axis, radial in ((left_axis, left_radial), (right_axis, right_radial)):
        if abs(body3d.dot(axis, radial)) > 1e-12:
            raise IntegrationI2Error("capstan shaft and radial vectors must be perpendicular")
    return scenario


def _a5b_case(s: Scenario) -> a5b.Case:
    case = next((row for row in s.a5b.cases if row.name == "nominal_supported_dual"), None)
    if case is None:
        raise IntegrationI2Error("nominal A5B case is missing")
    return case


def _axis_local(s: Scenario, side: str) -> Vec3:
    return s.left_shaft_axis_upper_local if side == "left" else s.right_shaft_axis_upper_local


def _radial_local(s: Scenario, side: str) -> Vec3:
    return (
        s.left_retrieval_radial_upper_local
        if side == "left" else s.right_retrieval_radial_upper_local
    )


def capstan_surface_velocity_local(
    axis: Vec3,
    radial: Vec3,
    relative_speed_rad_per_s: float,
    radius_m: float,
) -> Vec3:
    if radius_m < 0.0:
        raise IntegrationI2Error("capstan radius must be nonnegative")
    axis_u, radial_u = body3d.unit(axis), body3d.unit(radial)
    if abs(body3d.dot(axis_u, radial_u)) > 1e-10:
        raise IntegrationI2Error("capstan axis and radial direction must be perpendicular")
    return body3d.scale(
        body3d.cross(axis_u, radial_u),
        relative_speed_rad_per_s * radius_m,
    )


def drivetrain_algebraic_fixture(s: Scenario) -> dict[str, float]:
    qdot, radius = 2.75, s.a5b.capstan_radius_m
    left_v = capstan_surface_velocity_local(
        s.left_shaft_axis_upper_local,
        s.left_retrieval_radial_upper_local,
        qdot,
        radius,
    )
    right_v = capstan_surface_velocity_local(
        s.right_shaft_axis_upper_local,
        s.right_retrieval_radial_upper_local,
        qdot,
        radius,
    )
    mirror = lambda v: (-v[0], v[1], v[2])
    reversed_v = capstan_surface_velocity_local(
        body3d.scale(s.left_shaft_axis_upper_local, -1.0),
        s.left_retrieval_radial_upper_local,
        -qdot,
        radius,
    )
    high, tail, delta = 303.4, 40.0, 7.5
    base = capstan_internal_torque_ledger(
        high_tension_n=high, tail_tension_n=tail, radius_m=radius,
        drive_torque_n_m=1.2, brake_torque_n_m=-6.7,
        relative_speed_rad_per_s=qdot,
    )
    changed = capstan_internal_torque_ledger(
        high_tension_n=high, tail_tension_n=tail + delta, radius_m=radius,
        drive_torque_n_m=0.0, brake_torque_n_m=0.0,
        relative_speed_rad_per_s=0.0,
    )
    baseline_load = capstan_internal_torque_ledger(
        high_tension_n=high, tail_tension_n=tail, radius_m=radius,
        drive_torque_n_m=0.0, brake_torque_n_m=0.0,
        relative_speed_rad_per_s=0.0,
    )["load_torque_n_m"]
    locked = capstan_internal_torque_ledger(
        high_tension_n=high, tail_tension_n=tail, radius_m=radius,
        drive_torque_n_m=0.0, brake_torque_n_m=-baseline_load,
        relative_speed_rad_per_s=0.0,
    )
    zero_cases = (
        capstan_internal_torque_ledger(
            high_tension_n=0.0, tail_tension_n=0.0, radius_m=radius,
            drive_torque_n_m=0.0, brake_torque_n_m=0.0,
            relative_speed_rad_per_s=0.0,
        )["load_torque_n_m"],
        capstan_internal_torque_ledger(
            high_tension_n=high, tail_tension_n=tail, radius_m=0.0,
            drive_torque_n_m=0.0, brake_torque_n_m=0.0,
            relative_speed_rad_per_s=0.0,
        )["load_torque_n_m"],
        capstan_internal_torque_ledger(
            high_tension_n=tail, tail_tension_n=tail, radius_m=radius,
            drive_torque_n_m=0.0, brake_torque_n_m=0.0,
            relative_speed_rad_per_s=0.0,
        )["load_torque_n_m"],
    )
    reverse_order_rejected = 0.0
    try:
        capstan_internal_torque_ledger(
            high_tension_n=20.0, tail_tension_n=40.0, radius_m=radius,
            drive_torque_n_m=0.0, brake_torque_n_m=0.0,
            relative_speed_rad_per_s=0.0,
        )
        reverse_order_rejected = 1.0
    except IntegrationI2Error:
        pass
    arbitrary_q = body3d.quat_from_axis_angle(body3d.unit((1.0, 2.0, 3.0)), 0.7)
    torque_world = body3d.rotate(arbitrary_q, body3d.scale(s.left_shaft_axis_upper_local, 4.2))
    expected_world = body3d.scale(body3d.rotate(arbitrary_q, s.left_shaft_axis_upper_local), 4.2)
    return {
        "surface_mirror_error_m_per_s": body3d.norm(body3d.sub(right_v, mirror(left_v))),
        "axis_speed_sign_reversal_error_m_per_s": body3d.norm(body3d.sub(left_v, reversed_v)),
        "surface_speed_magnitude_error_m_per_s": abs(body3d.norm(left_v) - radius * abs(qdot)),
        "tail_tension_delta_error_n_m": abs(
            (changed["load_torque_n_m"] - baseline_load) + delta * radius
        ),
        "zero_load_case_max_n_m": max(abs(value) for value in zero_cases),
        "reverse_high_tail_order_rejection_error": reverse_order_rejected,
        "arbitrary_pair_residual_n_m": abs(base["pair_residual_n_m"]),
        "arbitrary_pair_power_residual_w": abs(base["component_pair_power_residual_w"]),
        "locked_rotor_residual_n_m": abs(locked["rotor_sum_n_m"]),
        "locked_housing_residual_n_m": abs(locked["housing_sum_n_m"]),
        "torque_vector_rotation_error_n_m": body3d.norm(body3d.sub(torque_world, expected_world)),
    }


def _pack_runtime(state: I2RuntimeState) -> tuple[float, ...]:
    values = list(state.body_state_26)
    for side in ("left", "right"):
        runtime = state.projectiles[side]
        values.extend((*runtime.p, *runtime.q, *runtime.v, *runtime.w))
    return tuple(values)


def _unpack_projectile(values: tuple[float, ...], side: str, base: ProjectileRuntime) -> ProjectileRuntime:
    offset = 26 + (0 if side == "left" else 13)
    return replace(
        base,
        p=tuple(values[offset:offset + 3]),
        q=body3d.quat_normalize(tuple(values[offset + 3:offset + 7])),
        v=tuple(values[offset + 7:offset + 10]),
        w=tuple(values[offset + 10:offset + 13]),
    )


def _shift_state(values: tuple[float, ...], derivative: tuple[float, ...], factor: float) -> tuple[float, ...]:
    shifted = list(values[i] + factor * derivative[i] for i in range(len(values)))
    body = body3d._normalize_state(tuple(shifted[:26]))
    shifted[:26] = body
    for offset in (26, 39):
        shifted[offset + 3:offset + 7] = body3d.quat_normalize(
            tuple(shifted[offset + 3:offset + 7])
        )
    return tuple(shifted)


def _projectile_derivative(
    s: Scenario,
    runtime: ProjectileRuntime,
    line: dict[str, Any],
    contact: dict[str, Any],
) -> tuple[float, ...]:
    acceleration, alpha, _mass, _external_force, _external_torque = a5b._projectile_acceleration(
        s.a5b, runtime, line, contact
    )
    return (*runtime.v, *body3d.quat_derivative_world(runtime.q, runtime.w), *acceleration, *alpha)


def _support_diagnostics(
    s: Scenario,
    body: tuple[float, ...],
) -> dict[str, Any]:
    kin = body3d._kinematics(s.a5b.body, body)
    dx = body3d.sub(kin["com"], s.a5b.initial_com_m)
    velocity = kin["com_v"]
    normal_raw = (
        s.a5b.body.total_mass_kg * s.a5b.gravity_m_per_s2
        - s.a5b.support_k_vertical_n_per_m * dx[1]
        - s.a5b.support_c_vertical_n_s_per_m * velocity[1]
    )
    horizontal_raw = (
        -s.a5b.support_k_horizontal_n_per_m * dx[0]
        - s.a5b.support_c_horizontal_n_s_per_m * velocity[0],
        0.0,
        -s.a5b.support_k_horizontal_n_per_m * dx[2]
        - s.a5b.support_c_horizontal_n_s_per_m * velocity[2],
    )
    capacity = max(0.0, s.a5b.support_mu * normal_raw)
    horizontal_magnitude = body3d.norm(horizontal_raw)
    reference_q = body3d.quat_from_axis_angle(
        (0.0, 1.0, 0.0), s.a5b.body_case.world_yaw_rad
    )
    rotation_error = body3d.quat_rotation_vector(
        body3d.quat_mul(kin["ql"], body3d.quat_conjugate(reference_q))
    )
    torque_raw = tuple(
        -s.a5b.support_rotational_k_n_m_per_rad[index] * rotation_error[index]
        - s.a5b.support_rotational_c_n_m_s_per_rad[index] * kin["wl"][index]
        for index in range(3)
    )
    torque_magnitude = body3d.norm(torque_raw)
    return {
        "normal_raw_n": normal_raw,
        "horizontal_raw_n": horizontal_raw,
        "torque_raw_n_m": torque_raw,
        "horizontal_utilization": (
            horizontal_magnitude / capacity if capacity > 0.0 else math.inf
        ),
        "moment_utilization": torque_magnitude / s.a5b.support_moment_capacity_n_m,
        "saturated": (
            normal_raw <= 0.0
            or horizontal_magnitude >= capacity
            or torque_magnitude >= s.a5b.support_moment_capacity_n_m
        ),
    }


def _evaluate(
    s: Scenario,
    state: I2RuntimeState,
    values: tuple[float, ...],
) -> StageEvaluation:
    body = tuple(values[:26])
    projectiles = {
        side: _unpack_projectile(values, side, state.projectiles[side])
        for side in ("left", "right")
    }
    lines = {
        side: a5b._line_state(s.a5b, side, body, projectiles[side])
        for side in ("left", "right")
    }
    contacts = {
        side: a5b._contact_state(s.a5b, projectiles[side])
        for side in ("left", "right")
    }
    support, support_torque = a5b._support_wrench(s.a5b, _a5b_case(s), body)
    support_diag = _support_diagnostics(s, body)
    kin = body3d._kinematics(s.a5b.body, body)
    mount_torques_n_m: dict[str, Vec3] = {}
    maximum_pair_residual = maximum_rotor_residual = 0.0
    for side in ("left", "right"):
        load = capstan_internal_torque_ledger(
            high_tension_n=lines[side]["tension"],
            tail_tension_n=s.a5b.drive.tail_tension_n,
            radius_m=s.a5b.capstan_radius_m,
            drive_torque_n_m=0.0,
            brake_torque_n_m=-(
                max(0.0, lines[side]["tension"] - min(lines[side]["tension"], s.a5b.drive.tail_tension_n))
                * s.a5b.capstan_radius_m
            ),
            relative_speed_rad_per_s=0.0,
        )
        maximum_pair_residual = max(maximum_pair_residual, abs(load["pair_residual_n_m"]))
        maximum_rotor_residual = max(maximum_rotor_residual, abs(load["rotor_sum_n_m"]))
        shaft_world = body3d.rotate(kin["qu"], _axis_local(s, side))
        mount_torques_n_m[side] = body3d.scale(shaft_world, load["housing_sum_n_m"])
    lower_force = body3d.add(lines["left"]["lower_force"], lines["right"]["lower_force"])
    upper_force = body3d.add(lines["left"]["upper_force"], lines["right"]["upper_force"])
    lower_torque = body3d.add(lines["left"]["lower_torque"], lines["right"]["lower_torque"])
    upper_torque = body3d.add(lines["left"]["upper_torque"], lines["right"]["upper_torque"])
    upper_torque = body3d.add(
        upper_torque,
        body3d.add(mount_torques_n_m["left"], mount_torques_n_m["right"]),
    )
    kernel = body3d.body_derivative(
        s.a5b.body,
        body,
        lower_force_n=body3d.add(lower_force, support),
        lower_torque_n_m=body3d.add(lower_torque, support_torque),
        upper_force_n=upper_force,
        upper_torque_n_m=upper_torque,
    )
    projectile_derivatives = {
        side: _projectile_derivative(s, projectiles[side], lines[side], contacts[side])
        for side in ("left", "right")
    }
    derivative = (*kernel.derivative, *projectile_derivatives["left"], *projectile_derivatives["right"])

    gravity = s.a5b.gravity_m_per_s2
    lower_gravity = (0.0, -s.a5b.body.lower_mass_kg * gravity, 0.0)
    upper_gravity = (0.0, -s.a5b.body.upper_mass_kg * gravity, 0.0)
    lower_drag = body3d.scale(kin["vl"], -s.a5b.body.air_drag_each_n_s_per_m)
    upper_drag = body3d.scale(kin["vu"], -s.a5b.body.air_drag_each_n_s_per_m)
    lower_external = body3d.add(support, body3d.add(lower_gravity, lower_drag))
    upper_external = body3d.add(upper_gravity, upper_drag)
    external_force = body3d.add(lower_external, upper_external)
    external_moment = body3d.add(
        body3d.cross(kin["pl"], lower_external),
        body3d.cross(kin["pu"], upper_external),
    )
    external_moment = body3d.add(external_moment, support_torque)
    external_power = (
        body3d.dot(support, kin["vl"])
        + body3d.dot(support_torque, kin["wl"])
        + body3d.dot(lower_drag, kin["vl"])
        + body3d.dot(upper_drag, kin["vu"])
    )
    cable_damping_power = 0.0
    for side in ("left", "right"):
        runtime = projectiles[side]
        acceleration, alpha, _mass, projectile_external_force, projectile_external_torque = (
            a5b._projectile_acceleration(s.a5b, runtime, lines[side], contacts[side])
        )
        del acceleration, alpha
        external_force = body3d.add(external_force, projectile_external_force)
        external_moment = body3d.add(
            external_moment,
            body3d.add(
                body3d.cross(runtime.p, projectile_external_force),
                projectile_external_torque,
            ),
        )
        projectile_gravity = (0.0, -s.a5b.projectile_mass_kg * gravity, 0.0)
        non_gravity_force = body3d.sub(projectile_external_force, projectile_gravity)
        external_power += (
            body3d.dot(non_gravity_force, runtime.v)
            + body3d.dot(projectile_external_torque, runtime.w)
        )
        if lines[side]["tension"] > 0.0:
            rate = lines[side]["radial"] - lines[side]["payout"]
            cable_damping_power += s.a5b.cable.reduced_axial_damping_n_s_per_m * rate * rate
    internal_damping_power = cable_damping_power + kernel.joint_damping_power_w
    body_derivative = kernel.derivative
    stationarity = {
        "body_speed_m_per_s": max(body3d.norm(kin["vl"]), body3d.norm(kin["vu"])),
        "body_angular_speed_rad_per_s": max(body3d.norm(kin["wl"]), body3d.norm(kin["wu"])),
        "body_acceleration_m_per_s2": max(
            body3d.norm(tuple(body_derivative[7:10])),
            body3d.norm(tuple(body_derivative[20:23])),
        ),
        "body_angular_acceleration_rad_per_s2": max(
            body3d.norm(tuple(body_derivative[10:13])),
            body3d.norm(tuple(body_derivative[23:26])),
        ),
        "joint_position_gap_m": kernel.joint_position_gap_m,
        "joint_velocity_gap_m_per_s": kernel.joint_velocity_gap_m_per_s,
        "sides": {},
    }
    for side in ("left", "right"):
        runtime = projectiles[side]
        derivative_row = projectile_derivatives[side]
        keeper_deflection = max(0.0, s.a5b.keeper_depth_m - contacts[side]["penetration"])
        stop_margin = s.a5b.retained_max_pivot_angle_rad - contacts[side]["alignment"]
        radial = body3d.norm(contacts[side]["tangent"])
        stationarity["sides"][side] = {
            "tension_n": lines[side]["tension"],
            "projectile_speed_m_per_s": body3d.norm(runtime.v),
            "projectile_angular_speed_rad_per_s": body3d.norm(runtime.w),
            "projectile_acceleration_m_per_s2": body3d.norm(tuple(derivative_row[7:10])),
            "projectile_angular_acceleration_rad_per_s2": body3d.norm(tuple(derivative_row[10:13])),
            "capture_point_speed_m_per_s": body3d.norm(contacts[side]["tangent_v"]),
            "receiver_radial_offset_m": radial,
            "receiver_stop_margin_rad": stop_margin,
            "keeper_bearing_deflection_m": keeper_deflection,
            "contact_force_n": contacts[side]["normal_force"],
            "keeper_force_n": contacts[side]["keeper_force"],
            "receiver_seated": bool(
                runtime.keeper_closed
                and contacts[side]["penetration"] > 0.0
                and radial <= s.a5b.retained_max_radial_offset_m
                and keeper_deflection >= s.a5b.retained_min_keeper_deflection_m
                and stop_margin >= s.a5b.retained_min_stop_margin_rad
            ),
        }
    return StageEvaluation(
        derivative=derivative,
        external_force_n=external_force,
        external_moment_n_m=external_moment,
        external_non_gravity_power_w=external_power,
        internal_damping_power_w=internal_damping_power,
        constraint_power_w=kernel.constraint_power_w,
        lines=lines,
        contacts=contacts,
        support_force_n=support,
        support_torque_n_m=support_torque,
        support_horizontal_utilization=float(support_diag["horizontal_utilization"]),
        support_moment_utilization=float(support_diag["moment_utilization"]),
        support_saturated=bool(support_diag["saturated"]),
        maximum_internal_torque_pair_residual_n_m=maximum_pair_residual,
        maximum_rotor_equilibrium_residual_n_m=maximum_rotor_residual,
        stationarity=stationarity,
        body_kernel=kernel,
    )


def _rk4_step(
    s: Scenario,
    state: I2RuntimeState,
    dt: float,
) -> tuple[tuple[float, ...], tuple[StageEvaluation, ...]]:
    y = _pack_runtime(state)
    d1 = _evaluate(s, state, y)
    y2 = _shift_state(y, d1.derivative, 0.5 * dt)
    d2 = _evaluate(s, state, y2)
    y3 = _shift_state(y, d2.derivative, 0.5 * dt)
    d3 = _evaluate(s, state, y3)
    y4 = _shift_state(y, d3.derivative, dt)
    d4 = _evaluate(s, state, y4)
    combined = tuple(
        (d1.derivative[i] + 2.0 * d2.derivative[i] + 2.0 * d3.derivative[i] + d4.derivative[i]) / 6.0
        for i in range(len(y))
    )
    return _shift_state(y, combined, dt), (d1, d2, d3, d4)


def _assign_combined_state(state: I2RuntimeState, values: tuple[float, ...]) -> None:
    state.body_state_26 = tuple(values[:26])
    for side in ("left", "right"):
        updated = _unpack_projectile(values, side, state.projectiles[side])
        runtime = state.projectiles[side]
        runtime.p, runtime.q, runtime.v, runtime.w = updated.p, updated.q, updated.v, updated.w


def _system_momenta(s: Scenario, state: I2RuntimeState) -> tuple[Vec3, Vec3]:
    linear, angular = body3d._momenta(s.a5b.body, state.body_state_26)
    for side in ("left", "right"):
        runtime = state.projectiles[side]
        momentum = body3d.scale(runtime.v, s.a5b.projectile_mass_kg)
        linear = body3d.add(linear, momentum)
        spin = body3d.mat_vec(
            body3d.diagonal_world(runtime.q, s.a5b.projectile_inertia_kg_m2),
            runtime.w,
        )
        angular = body3d.add(angular, body3d.add(body3d.cross(runtime.p, momentum), spin))
        # Stage 5's output-referred J is a generalized relative-axis inertia,
        # not enough information to reconstruct physical geared angular
        # momentum.  Because I2-1 requires omega=0, omitting a fictional rotor
        # avoids double-counting the equipment inertia already lumped into the
        # Stage 8 body.  Component inertias and gear ratios are mandatory before
        # the first nonzero-motion I2 stage.
    return linear, angular


def _mechanical_energy(s: Scenario, state: I2RuntimeState) -> float:
    kin = body3d._kinematics(s.a5b.body, state.body_state_26)
    body_energy = (
        0.5 * s.a5b.body.lower_mass_kg * body3d.dot(kin["vl"], kin["vl"])
        + 0.5 * s.a5b.body.upper_mass_kg * body3d.dot(kin["vu"], kin["vu"])
        + 0.5 * body3d.dot(
            kin["wl"],
            body3d.mat_vec(
                body3d.diagonal_world(kin["ql"], s.a5b.body.lower_inertia_local_kg_m2),
                kin["wl"],
            ),
        )
        + 0.5 * body3d.dot(
            kin["wu"],
            body3d.mat_vec(
                body3d.diagonal_world(kin["qu"], s.a5b.body.upper_inertia_local_kg_m2),
                kin["wu"],
            ),
        )
        + s.a5b.gravity_m_per_s2 * (
            s.a5b.body.lower_mass_kg * kin["pl"][1]
            + s.a5b.body.upper_mass_kg * kin["pu"][1]
        )
    )
    relative = body3d._relative_rotation(s.a5b.body, state.body_state_26)
    for index in range(3):
        body_energy += 0.5 * s.a5b.body.joint_stiffness_local_n_m_per_rad[index] * relative[index] ** 2
        if abs(relative[index]) > s.a5b.body.joint_limit_local_rad[index]:
            excess = abs(relative[index]) - s.a5b.body.joint_limit_local_rad[index]
            body_energy += 0.5 * s.a5b.body.joint_limit_stiffness_local_n_m_per_rad[index] * excess ** 2
    for side in ("left", "right"):
        runtime = state.projectiles[side]
        inertia = body3d.diagonal_world(runtime.q, s.a5b.projectile_inertia_kg_m2)
        body_energy += (
            0.5 * s.a5b.projectile_mass_kg * body3d.dot(runtime.v, runtime.v)
            + 0.5 * body3d.dot(runtime.w, body3d.mat_vec(inertia, runtime.w))
            + s.a5b.projectile_mass_kg * s.a5b.gravity_m_per_s2 * runtime.p[1]
        )
        line = a5b._line_state(s.a5b, side, state.body_state_26, runtime)
        extension = max(0.0, line["chord"] - runtime.paid_length_m)
        body_energy += 0.5 * s.a5b.cable.stiffness_n_per_m(runtime.paid_length_m) * extension ** 2
    return body_energy


def _weighted_vec(stages: tuple[StageEvaluation, ...], key: str) -> Vec3:
    weights = (1.0, 2.0, 2.0, 1.0)
    rows = [getattr(stage, key) for stage in stages]
    return tuple(sum(weights[i] * rows[i][j] for i in range(4)) / 6.0 for j in range(3))  # type: ignore[return-value]


def _weighted_scalar(stages: tuple[StageEvaluation, ...], key: str) -> float:
    weights = (1.0, 2.0, 2.0, 1.0)
    return sum(weights[i] * float(getattr(stages[i], key)) for i in range(4)) / 6.0


def _interlock_fault(case: Case, elapsed_s: float, state: I2RuntimeState) -> str:
    if not case.initial_support_feedback:
        return "SUPPORT_INTERLOCK_OPEN"
    if not state.holding_brake_applied:
        return "HOLDING_BRAKE_INTERLOCK_OPEN"
    if any(not state.axes[side].clutch_locked for side in ("left", "right")):
        return "CLUTCH_INTERLOCK_OPEN"
    if any(not state.projectiles[side].keeper_closed for side in ("left", "right")):
        return "RECEIVER_INTERLOCK_OPEN"
    if any(abs(state.axes[side].command_speed_m_per_s) > 1e-12 for side in ("left", "right")):
        return "MOTION_COMMAND_INTERLOCK_OPEN"
    if case.fault_time_s is None or elapsed_s + 1e-12 < case.fault_time_s:
        return "NONE"
    return {
        "support_feedback_loss": "SUPPORT_FEEDBACK_LOST",
        "right_brake_feedback_loss": "RIGHT_HOLDING_BRAKE_FEEDBACK_LOST",
        "motion_command_attempt": "MOTION_COMMAND_INTERLOCK_OPEN",
        "right_keeper_feedback_loss": "RIGHT_RECEIVER_KEEPER_FEEDBACK_LOST",
    }.get(case.fault, "NONE")


def initial_interlock_fault(s: Scenario, case: Case, state: I2RuntimeState) -> str:
    """Check every I2-1 invariant before any RHS evaluation or clock advance."""

    if not case.initial_support_feedback:
        return "SUPPORT_INTERLOCK_OPEN"
    if (
        not bool(s.input_snapshot["support"]["active"])
        or bool(s.input_snapshot["support"]["release_authorized"])
    ):
        return "SUPPORT_RELEASE_STATE_INVALID"
    if not state.holding_brake_applied:
        return "HOLDING_BRAKE_INTERLOCK_OPEN"
    metrics = _state_metrics(s, state)
    for side in ("left", "right"):
        axis = state.axes[side]
        runtime = state.projectiles[side]
        row = metrics["sides"][side]
        if not axis.clutch_locked:
            return f"{side.upper()}_CLUTCH_INTERLOCK_OPEN"
        if axis.fault_code != "NONE" or axis.limiter_tripped:
            return f"{side.upper()}_AXIS_FAULT_ACTIVE"
        if any(
            abs(value) > 1e-12
            for value in (
                axis.omega_rad_per_s,
                axis.command_speed_m_per_s,
                axis.phase_command_a,
                axis.integral_a,
            )
        ):
            return f"{side.upper()}_ZERO_MOTION_STATE_INVALID"
        if not runtime.keeper_closed or not bool(row["receiver_seated"]):
            return f"{side.upper()}_RECEIVER_INTERLOCK_OPEN"
        tension = float(row["tension_n"])
        if not 0.95 * s.a5b.proof_target_n <= tension <= 1.05 * s.a5b.proof_target_n:
            return f"{side.upper()}_TENSION_OUTSIDE_PROOF_WINDOW"
        required_brake = max(0.0, tension - s.a5b.drive.tail_tension_n) * s.a5b.capstan_radius_m
        if s.a5b.drive.brake_output_torque_n_m < 1.5 * required_brake:
            return f"{side.upper()}_HOLDING_BRAKE_CAPACITY_INSUFFICIENT"
        if abs(runtime.paid_length_m - runtime.output_angle_rad * s.a5b.capstan_radius_m) > 1e-9:
            return f"{side.upper()}_ROTOR_CABLE_TRANSPORT_MISMATCH"
        if runtime.paid_length_at_clutch_m is None or abs(
            runtime.paid_length_m
            - (runtime.paid_length_at_clutch_m - axis.retrieved_m)
        ) > 1e-9:
            return f"{side.upper()}_CLUTCH_TRANSPORT_MISMATCH"
        total = float(s.input_snapshot["sides"][side]["cable"]["total_unstretched_length_m"])
        stored = float(s.input_snapshot["sides"][side]["cable"]["stored_unstretched_length_m"])
        if abs(total - runtime.paid_length_m - stored) > 1e-9:
            return f"{side.upper()}_TOTAL_CABLE_LENGTH_MISMATCH"
    return "NONE"


def _cable_invariant_residuals(s: Scenario, state: I2RuntimeState) -> dict[str, float]:
    maximum_total = maximum_clutch = maximum_rotor = 0.0
    maximum_force = maximum_moment = maximum_constitutive = 0.0
    for side in ("left", "right"):
        runtime = state.projectiles[side]
        axis = state.axes[side]
        line = a5b._line_state(s.a5b, side, state.body_state_26, runtime)
        total = s.a5b.total_cable_length_m
        stored = total - runtime.paid_length_m
        maximum_total = max(maximum_total, abs(total - runtime.paid_length_m - stored))
        if runtime.paid_length_at_clutch_m is not None:
            maximum_clutch = max(
                maximum_clutch,
                abs(runtime.paid_length_m - (runtime.paid_length_at_clutch_m - axis.retrieved_m)),
            )
        maximum_rotor = max(
            maximum_rotor,
            abs(runtime.paid_length_m - runtime.output_angle_rad * s.a5b.capstan_radius_m),
        )
        maximum_force = max(
            maximum_force,
            body3d.norm(body3d.add(
                body3d.add(line["lower_force"], line["upper_force"]),
                line["force_projectile"],
            )),
        )
        maximum_moment = max(
            maximum_moment,
            body3d.norm(body3d.add(
                body3d.cross(line["fairlead"], body3d.scale(line["force_projectile"], -1.0)),
                body3d.cross(line["attachment"], line["force_projectile"]),
            )),
        )
        extension = max(0.0, line["chord"] - runtime.paid_length_m)
        trial = 0.0
        if extension > 0.0:
            trial = max(
                0.0,
                s.a5b.cable.stiffness_n_per_m(runtime.paid_length_m) * extension
                + s.a5b.cable.reduced_axial_damping_n_s_per_m
                * (line["radial"] - line["payout"]),
            )
        maximum_constitutive = max(maximum_constitutive, abs(line["tension"] - trial))
    return {
        "total_length_m": maximum_total,
        "clutch_transport_m": maximum_clutch,
        "rotor_transport_m": maximum_rotor,
        "endpoint_force_n": maximum_force,
        "endpoint_moment_n_m": maximum_moment,
        "constitutive_tension_n": maximum_constitutive,
    }


def _state_metrics(s: Scenario, state: I2RuntimeState) -> dict[str, Any]:
    kin = body3d._kinematics(s.a5b.body, state.body_state_26)
    lines = {
        side: a5b._line_state(s.a5b, side, state.body_state_26, state.projectiles[side])
        for side in ("left", "right")
    }
    contacts = {
        side: a5b._contact_state(s.a5b, state.projectiles[side])
        for side in ("left", "right")
    }
    support, support_torque = a5b._support_wrench(s.a5b, _a5b_case(s), state.body_state_26)
    settling = a5b._settling_metrics(
        s.a5b, _a5b_case(s), state.body_state_26, state.projectiles
    )
    support_diag = _support_diagnostics(s, state.body_state_26)
    return {
        "com_m": list(kin["com"]),
        "com_velocity_m_per_s": list(kin["com_v"]),
        "maximum_body_speed_m_per_s": max(body3d.norm(kin["vl"]), body3d.norm(kin["vu"])),
        "maximum_body_angular_speed_rad_per_s": max(body3d.norm(kin["wl"]), body3d.norm(kin["wu"])),
        "maximum_body_acceleration_m_per_s2": settling["body"]["maximum_segment_acceleration_m_per_s2"],
        "maximum_body_angular_acceleration_rad_per_s2": settling["body"]["maximum_segment_angular_acceleration_rad_per_s2"],
        "joint_position_gap_m": body3d.norm(body3d.sub(kin["pjl"], kin["pju"])),
        "joint_velocity_gap_m_per_s": body3d.norm(body3d.sub(kin["vjl"], kin["vju"])),
        "support_force_n": list(support),
        "support_torque_n_m": list(support_torque),
        "support_horizontal_utilization": support_diag["horizontal_utilization"],
        "support_moment_utilization": support_diag["moment_utilization"],
        "support_saturated": support_diag["saturated"],
        "sides": {
            side: {
                "tension_n": lines[side]["tension"],
                "chord_m": lines[side]["chord"],
                "paid_length_m": state.projectiles[side].paid_length_m,
                "payout_speed_m_per_s": lines[side]["payout"],
                "projectile_position_m": list(state.projectiles[side].p),
                "projectile_q": list(state.projectiles[side].q),
                "projectile_speed_m_per_s": body3d.norm(state.projectiles[side].v),
                "projectile_angular_speed_rad_per_s": body3d.norm(state.projectiles[side].w),
                "projectile_acceleration_m_per_s2": settling["projectiles"][side]["acceleration_m_per_s2"],
                "projectile_angular_acceleration_rad_per_s2": settling["projectiles"][side]["angular_acceleration_rad_per_s2"],
                "capture_point_speed_m_per_s": settling["projectiles"][side]["retained_contact_speed_m_per_s"],
                "receiver_seated": bool(
                    state.projectiles[side].keeper_closed
                    and contacts[side]["penetration"] > 0.0
                    and body3d.norm(contacts[side]["tangent"]) <= s.a5b.retained_max_radial_offset_m
                    and s.a5b.retained_max_pivot_angle_rad - contacts[side]["alignment"]
                    >= s.a5b.retained_min_stop_margin_rad
                ),
                "receiver_radial_offset_m": body3d.norm(contacts[side]["tangent"]),
                "receiver_axis_misalignment_rad": contacts[side]["alignment"],
                "receiver_stop_margin_rad": s.a5b.retained_max_pivot_angle_rad - contacts[side]["alignment"],
                "keeper_bearing_deflection_m": max(0.0, s.a5b.keeper_depth_m - contacts[side]["penetration"]),
                "contact_force_n": contacts[side]["normal_force"],
                "keeper_force_n": contacts[side]["keeper_force"],
                "axis_speed_rad_per_s": state.axes[side].omega_rad_per_s,
                "axis_command_speed_m_per_s": state.axes[side].command_speed_m_per_s,
                "axis_phase_current_a": state.axes[side].phase_current_a,
            }
            for side in ("left", "right")
        },
    }


def _make_checkpoint(
    s: Scenario,
    state: I2RuntimeState,
    summary: dict[str, Any],
) -> dict[str, Any]:
    def json_safe(value: Any) -> Any:
        if isinstance(value, float) and not math.isfinite(value):
            return None
        if isinstance(value, dict):
            return {key: json_safe(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return [json_safe(item) for item in value]
        return value

    checkpoint: dict[str, Any] = {
        "schema_version": 1,
        "status": "I2_1_BRACED_HOLD_CANDIDATE",
        "acceptance_evaluated": False,
        "hardware_predictive": False,
        "motion_authorized": False,
        "support_release_authorized": False,
        "time_s": state.time_s,
        "elapsed_i2_s": summary["elapsed_time_s"],
        "provenance": {
            "scenario_id": s.scenario_id,
            "scenario_sha256": _sha(s.source_path),
            "model_sha256": _sha(Path(__file__).resolve()),
            "input_a5b_snapshot_sha256": _sha(s.snapshot_path),
            "input_a5b_snapshot_integrity_sha256": s.input_snapshot["integrity_sha256"],
        },
        "support": {
            "active": True,
            "physical_interpretation": "provisional_braced_test_fixture_not_unrestrained_human_feet",
        },
        "commands": {"left_m_per_s": 0.0, "right_m_per_s": 0.0},
        "drivetrain_mount_assumptions": {
            "confidence": "D",
            "left_mount_point_upper_local_m": list(s.left_mount_point_upper_local_m),
            "right_mount_point_upper_local_m": list(s.right_mount_point_upper_local_m),
            "left_shaft_axis_upper_local": list(s.left_shaft_axis_upper_local),
            "right_shaft_axis_upper_local": list(s.right_shaft_axis_upper_local),
            "left_positive_retrieval_radial_upper_local": list(s.left_retrieval_radial_upper_local),
            "right_positive_retrieval_radial_upper_local": list(s.right_retrieval_radial_upper_local),
            "canonical_stationary_run_exercises_placement": False,
        },
        "model_boundaries": {
            "physical_momentum_system": "stage8_body_and_housings_plus_two_projectiles",
            "drivetrain_physical_angular_momentum_modeled": False,
            "distributed_cable_mass_modeled": False,
            "moving_paid_length_energy_validated": False,
        },
        "runtime": {
            "case_name": state.case_name,
            "body_state_26": list(state.body_state_26),
            "projectiles": {
                side: json_safe(asdict(state.projectiles[side]))
                for side in ("left", "right")
            },
            "drive_axes": {side: asdict(state.axes[side]) for side in ("left", "right")},
            "battery": {
                "soc": state.battery_soc,
                "temperature_deg_c": state.battery_temperature_deg_c,
                "bus_voltage_v": state.bus_voltage_v,
            },
            "supervisor_state": "I2_BRACED_HOLD_COMPLETE",
            "holding_brake_applied": state.holding_brake_applied,
        },
        "derived_state": _state_metrics(s, state),
        "continuity_and_ledgers": {
            key: value for key, value in summary.items()
            if key.startswith("maximum_") or key.startswith("final_")
        },
    }
    encoded = json.dumps(checkpoint, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    checkpoint["integrity_sha256"] = hashlib.sha256(encoded).hexdigest()
    return checkpoint


def seal_checkpoint(
    candidate: dict[str, Any] | None,
    acceptance: dict[str, bool],
) -> dict[str, Any] | None:
    """Seal a candidate checkpoint only after every external gate has passed."""

    if candidate is None or not acceptance or not all(acceptance.values()):
        return None
    if candidate.get("status") != "I2_1_BRACED_HOLD_CANDIDATE":
        raise IntegrationI2Error("only an unsealed I2-1 candidate can be sealed")
    sealed = deepcopy(candidate)
    sealed.pop("integrity_sha256", None)
    sealed["status"] = "I2_1_BRACED_HOLD_PASSED"
    sealed["acceptance_evaluated"] = True
    sealed["acceptance"] = dict(acceptance)
    encoded = json.dumps(
        sealed, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    sealed["integrity_sha256"] = hashlib.sha256(encoded).hexdigest()
    return sealed


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    dt = s.physics_dt_s if dt_s is None else dt_s
    if dt <= 0.0 or any(
        abs(period / dt - round(period / dt)) > 1e-9
        for period in (s.duration_s, s.output_interval_s)
    ):
        raise IntegrationI2Error("I2-1 time step must divide duration and output interval")
    state = a5b.load_i2_runtime_state(s.a5b, deepcopy(s.input_snapshot))
    exact_roundtrip = not a5b.snapshot_differences(
        s.input_snapshot,
        a5b.export_i2_zero_duration(s.a5b, deepcopy(state)),
    )
    initial_state = deepcopy(state)
    initial_metrics = _state_metrics(s, state)
    initial_linear, initial_angular = _system_momenta(s, state)
    initial_energy = _mechanical_energy(s, state)
    linear_impulse = (0.0, 0.0, 0.0)
    angular_impulse = (0.0, 0.0, 0.0)
    external_work = internal_damping_loss = constraint_work = 0.0
    actuator_work = brake_loss = 0.0
    max_step_force_residual = max_step_moment_residual = 0.0
    max_electrical_residual = max_mount_closure = 0.0
    max_axis_acceleration = max_generalized_axis_power = 0.0
    max_internal_pair_residual = 0.0
    max_support_horizontal_utilization = max_support_moment_utilization = 0.0
    support_saturated_ever = False
    max_body_angular_speed = max_body_acceleration = max_body_angular_acceleration = 0.0
    max_projectile_angular_speed = max_projectile_acceleration = 0.0
    max_projectile_angular_acceleration = max_capture_point_speed = 0.0
    max_raw_tension_rate = max_contact_force = max_keeper_force = 0.0
    min_keeper_deflection = math.inf
    rhs_evaluations = 0
    max_axis_displacement = max_motor_mechanical_power = max_gearbox_heat_rate = 0.0
    minimum_brake_capacity_factor = math.inf
    battery_chemical_energy = battery_bus_energy = battery_ohmic_loss = 0.0
    axis_dc_energy = battery_cooling_energy = 0.0
    motor_loss_energy = {side: 0.0 for side in ("left", "right")}
    esc_loss_energy = {side: 0.0 for side in ("left", "right")}
    motor_cooling_energy = {side: 0.0 for side in ("left", "right")}
    esc_cooling_energy = {side: 0.0 for side in ("left", "right")}
    initial_motor_temperatures = {
        side: state.axes[side].motor_temperature_deg_c for side in ("left", "right")
    }
    initial_esc_temperatures = {
        side: state.axes[side].esc_temperature_deg_c for side in ("left", "right")
    }
    initial_battery_temperature = state.battery_temperature_deg_c
    max_cable_residuals = _cable_invariant_residuals(s, state)
    events: list[dict[str, Any]] = [
        {"event": "a5b_snapshot_imported_field_exact", "time_s": state.time_s},
        {"event": "braced_support_and_both_holding_brakes_verified", "time_s": state.time_s},
    ]
    samples: list[dict[str, Any]] = []
    output_stride = round(s.output_interval_s / dt)
    steps = round(s.duration_s / dt)
    terminal = "I2_1_BRACED_HOLD_COMPLETE"
    fault = "NONE"
    tension_min = {side: math.inf for side in ("left", "right")}
    tension_max = {side: -math.inf for side in ("left", "right")}
    max_com_excursion = max_projectile_excursion = max_projectile_attitude = 0.0
    max_paid_change = max_axis_speed = max_body_speed = max_projectile_speed = 0.0
    max_joint_position = max_joint_velocity = max_receiver_radial = 0.0
    min_receiver_margin = math.inf
    all_seated = True

    def record(elapsed_s: float) -> None:
        nonlocal max_com_excursion, max_projectile_excursion, max_projectile_attitude
        nonlocal max_paid_change, max_axis_speed, max_body_speed, max_projectile_speed
        nonlocal max_joint_position, max_joint_velocity, max_receiver_radial, min_receiver_margin, all_seated
        nonlocal max_support_horizontal_utilization, max_support_moment_utilization, support_saturated_ever
        nonlocal max_body_angular_speed, max_body_acceleration, max_body_angular_acceleration
        nonlocal max_projectile_angular_speed, max_projectile_acceleration
        nonlocal max_projectile_angular_acceleration, max_capture_point_speed
        nonlocal max_contact_force, max_keeper_force, min_keeper_deflection
        nonlocal max_axis_displacement
        metrics = _state_metrics(s, state)
        com_excursion = body3d.norm(body3d.sub(tuple(metrics["com_m"]), tuple(initial_metrics["com_m"])))
        max_com_excursion = max(max_com_excursion, com_excursion)
        max_body_speed = max(max_body_speed, float(metrics["maximum_body_speed_m_per_s"]))
        max_body_angular_speed = max(max_body_angular_speed, float(metrics["maximum_body_angular_speed_rad_per_s"]))
        max_body_acceleration = max(max_body_acceleration, float(metrics["maximum_body_acceleration_m_per_s2"]))
        max_body_angular_acceleration = max(max_body_angular_acceleration, float(metrics["maximum_body_angular_acceleration_rad_per_s2"]))
        max_support_horizontal_utilization = max(max_support_horizontal_utilization, float(metrics["support_horizontal_utilization"]))
        max_support_moment_utilization = max(max_support_moment_utilization, float(metrics["support_moment_utilization"]))
        support_saturated_ever = support_saturated_ever or bool(metrics["support_saturated"])
        max_joint_position = max(max_joint_position, float(metrics["joint_position_gap_m"]))
        max_joint_velocity = max(max_joint_velocity, float(metrics["joint_velocity_gap_m_per_s"]))
        for side in ("left", "right"):
            row = metrics["sides"][side]
            initial = initial_metrics["sides"][side]
            tension_min[side] = min(tension_min[side], float(row["tension_n"]))
            tension_max[side] = max(tension_max[side], float(row["tension_n"]))
            max_projectile_excursion = max(
                max_projectile_excursion,
                body3d.norm(body3d.sub(tuple(row["projectile_position_m"]), tuple(initial["projectile_position_m"]))),
            )
            max_projectile_attitude = max(
                max_projectile_attitude,
                _norm_quat_difference(tuple(row["projectile_q"]), tuple(initial["projectile_q"])),
            )
            max_paid_change = max(max_paid_change, abs(float(row["paid_length_m"]) - float(initial["paid_length_m"])))
            max_axis_displacement = max(
                max_axis_displacement,
                abs(state.projectiles[side].output_angle_rad - initial_state.projectiles[side].output_angle_rad),
            )
            max_axis_speed = max(max_axis_speed, abs(float(row["axis_speed_rad_per_s"])))
            max_projectile_speed = max(max_projectile_speed, float(row["projectile_speed_m_per_s"]))
            max_projectile_angular_speed = max(max_projectile_angular_speed, float(row["projectile_angular_speed_rad_per_s"]))
            max_projectile_acceleration = max(max_projectile_acceleration, float(row["projectile_acceleration_m_per_s2"]))
            max_projectile_angular_acceleration = max(max_projectile_angular_acceleration, float(row["projectile_angular_acceleration_rad_per_s2"]))
            max_capture_point_speed = max(max_capture_point_speed, float(row["capture_point_speed_m_per_s"]))
            max_contact_force = max(max_contact_force, float(row["contact_force_n"]))
            max_keeper_force = max(max_keeper_force, float(row["keeper_force_n"]))
            min_keeper_deflection = min(min_keeper_deflection, float(row["keeper_bearing_deflection_m"]))
            max_receiver_radial = max(max_receiver_radial, float(row["receiver_radial_offset_m"]))
            min_receiver_margin = min(min_receiver_margin, float(row["receiver_stop_margin_rad"]))
            all_seated = all_seated and bool(row["receiver_seated"])
        linear, angular = _system_momenta(s, state)
        energy = _mechanical_energy(s, state)
        linear_residual = body3d.sub(body3d.sub(linear, initial_linear), linear_impulse)
        angular_residual = body3d.sub(body3d.sub(angular, initial_angular), angular_impulse)
        energy_residual = (
            initial_energy + external_work + actuator_work + constraint_work
            - internal_damping_loss - brake_loss - energy
        )
        samples.append({
            "elapsed_i2_s": elapsed_s,
            "absolute_time_s": state.time_s,
            "supervisor_state": terminal if fault != "NONE" else "I2_BRACED_HOLD",
            "fault_code": fault,
            "com_m": metrics["com_m"],
            "left_tension_n": metrics["sides"]["left"]["tension_n"],
            "right_tension_n": metrics["sides"]["right"]["tension_n"],
            "left_projectile_m": metrics["sides"]["left"]["projectile_position_m"],
            "right_projectile_m": metrics["sides"]["right"]["projectile_position_m"],
            "left_axis_speed_rad_per_s": metrics["sides"]["left"]["axis_speed_rad_per_s"],
            "right_axis_speed_rad_per_s": metrics["sides"]["right"]["axis_speed_rad_per_s"],
            "support_force_n": metrics["support_force_n"],
            "physical_body_projectile_linear_momentum_residual_n_s": body3d.norm(linear_residual),
            "physical_body_projectile_angular_momentum_residual_n_m_s": body3d.norm(angular_residual),
            "mechanical_energy_residual_j": energy_residual,
            "battery_soc": state.battery_soc,
            "bus_voltage_v": state.bus_voltage_v,
        })

    fault = initial_interlock_fault(s, case, state)
    if fault != "NONE":
        terminal = "FAULT_BLOCKED_I2_1"
        events.append({"event": fault.lower(), "time_s": state.time_s})
    record(0.0)
    for index in range(steps):
        elapsed = index * dt
        if fault != "NONE":
            break
        fault = _interlock_fault(case, elapsed, state)
        if fault != "NONE":
            terminal = "FAULT_BLOCKED_I2_1"
            events.append({"event": fault.lower(), "time_s": state.time_s})
            break
        state.supervisor_state = "I2_BRACED_HOLD"
        for side in ("left", "right"):
            state.axes[side].command_speed_m_per_s = 0.0
            state.axes[side].phase_command_a = 0.0
            state.axes[side].integral_a = 0.0

        pre_linear, pre_angular = _system_momenta(s, state)
        pre_energy = _mechanical_energy(s, state)
        pre_lines = {
            side: a5b._line_state(s.a5b, side, state.body_state_26, state.projectiles[side])
            for side in ("left", "right")
        }
        dc_power = 0.0
        axis_work = axis_brake_loss = 0.0
        for side in ("left", "right"):
            axis = state.axes[side]
            old_omega = axis.omega_rad_per_s
            diag = _update_hold_axis(
                s, axis, pre_lines[side]["tension"], state.bus_voltage_v, dt
            )
            new_omega = axis.omega_rad_per_s
            alpha = (new_omega - old_omega) / dt
            average_omega = 0.5 * (old_omega + new_omega)
            topology = capstan_internal_torque_ledger(
                high_tension_n=pre_lines[side]["tension"],
                tail_tension_n=s.a5b.drive.tail_tension_n,
                radius_m=s.a5b.capstan_radius_m,
                drive_torque_n_m=float(diag["drive_torque"]),
                brake_torque_n_m=float(diag["brake_torque"]),
                relative_speed_rad_per_s=average_omega,
            )
            closure = float(topology["rotor_sum_n_m"]) - s.a5b.drive.output_inertia_kg_m2 * alpha
            max_mount_closure = max(max_mount_closure, abs(closure))
            max_internal_pair_residual = max(
                max_internal_pair_residual, abs(float(topology["pair_residual_n_m"]))
            )
            max_axis_acceleration = max(max_axis_acceleration, abs(alpha))
            required_brake = abs(float(diag["load_torque"]) - float(diag["drive_torque"]))
            minimum_brake_capacity_factor = min(
                minimum_brake_capacity_factor,
                s.a5b.drive.brake_output_torque_n_m / max(required_brake, 1e-15),
            )
            max_generalized_axis_power = max(
                max_generalized_axis_power,
                abs(float(topology["rotor_sum_n_m"]) * average_omega),
            )
            state.projectiles[side].paid_length_m -= average_omega * s.a5b.capstan_radius_m * dt
            state.projectiles[side].output_angle_rad -= average_omega * dt
            state.projectiles[side].output_omega_rad_per_s = -new_omega
            axis.retrieved_m += average_omega * s.a5b.capstan_radius_m * dt
            axis_work += float(diag["drive_torque"]) * average_omega * dt
            axis_brake_loss += max(0.0, float(diag["brake_torque"]) * average_omega) * dt
            dc_power += float(diag["dc_power"])
            axis_dc_energy += float(diag["dc_power"]) * dt
            max_motor_mechanical_power = max(
                max_motor_mechanical_power, abs(float(diag["motor_mechanical_power"]))
            )
            max_gearbox_heat_rate = max(max_gearbox_heat_rate, float(diag["gearbox_loss"]))
            motor_loss_energy[side] += float(diag["motor_loss"]) * dt
            esc_loss_energy[side] += float(diag["esc_loss"]) * dt
            motor_cooling_energy[side] += float(diag["motor_cooling_w"]) * dt
            esc_cooling_energy[side] += float(diag["esc_cooling_w"]) * dt

        values, stages = _rk4_step(s, state, dt)
        rhs_evaluations += 4
        max_internal_pair_residual = max(
            max_internal_pair_residual,
            max(stage.maximum_internal_torque_pair_residual_n_m for stage in stages),
        )
        max_mount_closure = max(
            max_mount_closure,
            max(stage.maximum_rotor_equilibrium_residual_n_m for stage in stages),
        )
        max_support_horizontal_utilization = max(
            max_support_horizontal_utilization,
            max(stage.support_horizontal_utilization for stage in stages),
        )
        max_support_moment_utilization = max(
            max_support_moment_utilization,
            max(stage.support_moment_utilization for stage in stages),
        )
        support_saturated_ever = support_saturated_ever or any(stage.support_saturated for stage in stages)
        for stage in stages:
            stationarity = stage.stationarity
            max_body_speed = max(max_body_speed, float(stationarity["body_speed_m_per_s"]))
            max_body_angular_speed = max(max_body_angular_speed, float(stationarity["body_angular_speed_rad_per_s"]))
            max_body_acceleration = max(max_body_acceleration, float(stationarity["body_acceleration_m_per_s2"]))
            max_body_angular_acceleration = max(max_body_angular_acceleration, float(stationarity["body_angular_acceleration_rad_per_s2"]))
            max_joint_position = max(max_joint_position, float(stationarity["joint_position_gap_m"]))
            max_joint_velocity = max(max_joint_velocity, float(stationarity["joint_velocity_gap_m_per_s"]))
            for side in ("left", "right"):
                row = stationarity["sides"][side]
                tension_min[side] = min(tension_min[side], float(row["tension_n"]))
                tension_max[side] = max(tension_max[side], float(row["tension_n"]))
                max_projectile_speed = max(max_projectile_speed, float(row["projectile_speed_m_per_s"]))
                max_projectile_angular_speed = max(max_projectile_angular_speed, float(row["projectile_angular_speed_rad_per_s"]))
                max_projectile_acceleration = max(max_projectile_acceleration, float(row["projectile_acceleration_m_per_s2"]))
                max_projectile_angular_acceleration = max(max_projectile_angular_acceleration, float(row["projectile_angular_acceleration_rad_per_s2"]))
                max_capture_point_speed = max(max_capture_point_speed, float(row["capture_point_speed_m_per_s"]))
                max_receiver_radial = max(max_receiver_radial, float(row["receiver_radial_offset_m"]))
                min_receiver_margin = min(min_receiver_margin, float(row["receiver_stop_margin_rad"]))
                min_keeper_deflection = min(min_keeper_deflection, float(row["keeper_bearing_deflection_m"]))
                max_contact_force = max(max_contact_force, float(row["contact_force_n"]))
                max_keeper_force = max(max_keeper_force, float(row["keeper_force_n"]))
                all_seated = all_seated and bool(row["receiver_seated"])
        stage_force = _weighted_vec(stages, "external_force_n")
        stage_moment = _weighted_vec(stages, "external_moment_n_m")
        step_linear_impulse = body3d.scale(stage_force, dt)
        step_angular_impulse = body3d.scale(stage_moment, dt)
        external_step_work = _weighted_scalar(stages, "external_non_gravity_power_w") * dt
        damping_step = _weighted_scalar(stages, "internal_damping_power_w") * dt
        constraint_step = _weighted_scalar(stages, "constraint_power_w") * dt
        _assign_combined_state(state, values)
        cable_residuals = _cable_invariant_residuals(s, state)
        for key, value in cable_residuals.items():
            max_cable_residuals[key] = max(max_cable_residuals[key], value)
        for side in ("left", "right"):
            new_tension = a5b._line_state(
                s.a5b, side, state.body_state_26, state.projectiles[side]
            )["tension"]
            max_raw_tension_rate = max(
                max_raw_tension_rate,
                abs(new_tension - state.projectiles[side].last_tension_n) / dt,
            )
            state.projectiles[side].last_tension_n = new_tension
        state.time_s += dt
        state.controller_elapsed_s = 0.0
        state.proof_hold_s += dt
        battery_ocv = s.a5b.drive.ocv_v(state.battery_soc)
        battery_current, bus_voltage, _regen_limit, limited = _battery_state(
            s.a5b.drive, state.battery_soc, dc_power
        )
        if limited:
            fault = "BATTERY_POWER_LIMIT_IN_HOLD"
            terminal = "FAULT_BLOCKED_I2_1"
        state.bus_voltage_v = bus_voltage
        state.battery_soc = min(1.0, max(
            0.0,
            state.battery_soc - battery_current * dt / (s.a5b.drive.battery_pack_capacity_a_h * 3600.0),
        ))
        battery_loss = s.a5b.drive.battery_resistance_ohm * battery_current * battery_current
        battery_cooling_w = (
            (state.battery_temperature_deg_c - s.a5b.drive.ambient_deg_c)
            / s.a5b.drive.battery_thermal_resistance_k_per_w
        )
        battery_chemical_energy += battery_ocv * battery_current * dt
        battery_bus_energy += bus_voltage * battery_current * dt
        battery_ohmic_loss += battery_loss * dt
        battery_cooling_energy += battery_cooling_w * dt
        state.battery_temperature_deg_c += (
            battery_loss - battery_cooling_w
        ) / s.a5b.drive.battery_thermal_capacitance_j_per_k * dt
        electrical_residual = (
            battery_ocv * battery_current
            - dc_power
            - s.a5b.drive.battery_resistance_ohm * battery_current * battery_current
        )
        max_electrical_residual = max(max_electrical_residual, abs(electrical_residual))

        post_linear, post_angular = _system_momenta(s, state)
        post_energy = _mechanical_energy(s, state)
        step_p_residual = body3d.sub(body3d.sub(post_linear, pre_linear), step_linear_impulse)
        step_h_residual = body3d.sub(body3d.sub(post_angular, pre_angular), step_angular_impulse)
        max_step_force_residual = max(max_step_force_residual, body3d.norm(step_p_residual) / dt)
        max_step_moment_residual = max(max_step_moment_residual, body3d.norm(step_h_residual) / dt)
        step_energy_residual = (
            pre_energy + external_step_work + axis_work + constraint_step
            - damping_step - axis_brake_loss - post_energy
        )
        del step_energy_residual  # the cumulative form below is the acceptance ledger
        linear_impulse = body3d.add(linear_impulse, step_linear_impulse)
        angular_impulse = body3d.add(angular_impulse, step_angular_impulse)
        external_work += external_step_work
        internal_damping_loss += damping_step
        constraint_work += constraint_step
        actuator_work += axis_work
        brake_loss += axis_brake_loss
        if fault != "NONE":
            events.append({"event": fault.lower(), "time_s": state.time_s})
            break
        if (index + 1) % output_stride == 0 or index + 1 == steps:
            record((index + 1) * dt)

    elapsed_time = state.time_s - initial_state.time_s
    if not samples or abs(samples[-1]["absolute_time_s"] - state.time_s) > 1e-12:
        record(elapsed_time)
    final_metrics = _state_metrics(s, state)
    final_linear, final_angular = _system_momenta(s, state)
    final_energy = _mechanical_energy(s, state)
    linear_residual = body3d.sub(body3d.sub(final_linear, initial_linear), linear_impulse)
    angular_residual = body3d.sub(body3d.sub(final_angular, initial_angular), angular_impulse)
    energy_residual = (
        initial_energy + external_work + actuator_work + constraint_work
        - internal_damping_loss - brake_loss - final_energy
    )
    battery_energy_residual = battery_chemical_energy - battery_bus_energy - battery_ohmic_loss
    bus_axis_energy_residual = battery_bus_energy - axis_dc_energy
    thermal_residuals: dict[str, float] = {}
    for side in ("left", "right"):
        thermal_residuals[f"{side}_motor_j"] = (
            s.a5b.drive.motor_thermal_capacitance_j_per_k
            * (state.axes[side].motor_temperature_deg_c - initial_motor_temperatures[side])
            - motor_loss_energy[side] + motor_cooling_energy[side]
        )
        thermal_residuals[f"{side}_esc_j"] = (
            s.a5b.drive.esc_thermal_capacitance_j_per_k
            * (state.axes[side].esc_temperature_deg_c - initial_esc_temperatures[side])
            - esc_loss_energy[side] + esc_cooling_energy[side]
        )
    thermal_residuals["battery_j"] = (
        s.a5b.drive.battery_thermal_capacitance_j_per_k
        * (state.battery_temperature_deg_c - initial_battery_temperature)
        - battery_ohmic_loss + battery_cooling_energy
    )
    summary: dict[str, Any] = {
        "case": case.name,
        "terminal_state": terminal,
        "fault_code": fault,
        "elapsed_time_s": elapsed_time,
        "rhs_evaluations": rhs_evaluations,
        "input_snapshot_field_exact": exact_roundtrip,
        "support_active_throughout": case.initial_support_feedback and fault not in {
            "SUPPORT_INTERLOCK_OPEN", "SUPPORT_FEEDBACK_LOST"
        },
        "holding_brakes_active_throughout": fault not in {
            "HOLDING_BRAKE_INTERLOCK_OPEN", "RIGHT_HOLDING_BRAKE_FEEDBACK_LOST"
        },
        "motion_command_was_zero": fault != "MOTION_COMMAND_INTERLOCK_OPEN",
        "all_receivers_seated_throughout": all_seated,
        "maximum_body_com_excursion_m": max_com_excursion,
        "maximum_projectile_position_excursion_m": max_projectile_excursion,
        "maximum_projectile_attitude_excursion_rad": max_projectile_attitude,
        "maximum_tension_span_n": max(tension_max[side] - tension_min[side] for side in ("left", "right")),
        "maximum_paid_length_change_m": max_paid_change,
        "maximum_axis_speed_rad_per_s": max_axis_speed,
        "maximum_axis_displacement_rad": max_axis_displacement,
        "maximum_axis_acceleration_rad_per_s2": max_axis_acceleration,
        "maximum_generalized_axis_power_w": max_generalized_axis_power,
        "maximum_motor_mechanical_power_w": max_motor_mechanical_power,
        "maximum_gearbox_exported_heat_rate_w": max_gearbox_heat_rate,
        "cumulative_brake_work_j": brake_loss,
        "minimum_holding_brake_capacity_factor": minimum_brake_capacity_factor,
        "maximum_body_speed_m_per_s": max_body_speed,
        "maximum_body_angular_speed_rad_per_s": max_body_angular_speed,
        "maximum_body_acceleration_m_per_s2": max_body_acceleration,
        "maximum_body_angular_acceleration_rad_per_s2": max_body_angular_acceleration,
        "maximum_projectile_speed_m_per_s": max_projectile_speed,
        "maximum_projectile_angular_speed_rad_per_s": max_projectile_angular_speed,
        "maximum_projectile_acceleration_m_per_s2": max_projectile_acceleration,
        "maximum_projectile_angular_acceleration_rad_per_s2": max_projectile_angular_acceleration,
        "maximum_capture_point_speed_m_per_s": max_capture_point_speed,
        "maximum_raw_tension_rate_n_per_s": max_raw_tension_rate,
        "maximum_contact_force_n": max_contact_force,
        "maximum_keeper_force_n": max_keeper_force,
        "minimum_keeper_bearing_deflection_m": min_keeper_deflection,
        "maximum_joint_position_gap_m": max_joint_position,
        "maximum_joint_velocity_gap_m_per_s": max_joint_velocity,
        "maximum_receiver_radial_offset_m": max_receiver_radial,
        "minimum_receiver_stop_margin_rad": min_receiver_margin,
        "maximum_support_horizontal_utilization": max_support_horizontal_utilization,
        "maximum_support_moment_utilization": max_support_moment_utilization,
        "support_saturated_ever": support_saturated_ever,
        "maximum_step_force_residual_n": max_step_force_residual,
        "maximum_step_moment_residual_n_m": max_step_moment_residual,
        "final_physical_body_projectile_linear_momentum_residual_n_s": body3d.norm(linear_residual),
        "final_physical_body_projectile_angular_momentum_residual_n_m_s": body3d.norm(angular_residual),
        "final_mechanical_energy_residual_j": energy_residual,
        "maximum_sampled_physical_body_projectile_linear_momentum_residual_n_s": max(
            float(row["physical_body_projectile_linear_momentum_residual_n_s"]) for row in samples
        ),
        "maximum_sampled_physical_body_projectile_angular_momentum_residual_n_m_s": max(
            float(row["physical_body_projectile_angular_momentum_residual_n_m_s"]) for row in samples
        ),
        "maximum_sampled_mechanical_energy_residual_j": max(abs(float(row["mechanical_energy_residual_j"])) for row in samples),
        "maximum_electrical_power_residual_w": max_electrical_residual,
        "battery_energy_residual_j": battery_energy_residual,
        "bus_axis_energy_residual_j": bus_axis_energy_residual,
        "maximum_thermal_energy_residual_j": max(abs(value) for value in thermal_residuals.values()),
        "thermal_energy_residuals_j": thermal_residuals,
        "maximum_rotor_housing_internal_torque_residual_n_m": max_mount_closure,
        "maximum_internal_torque_pair_residual_n_m": max_internal_pair_residual,
        "maximum_cable_total_length_residual_m": max_cable_residuals["total_length_m"],
        "maximum_cable_clutch_transport_residual_m": max_cable_residuals["clutch_transport_m"],
        "maximum_cable_rotor_transport_residual_m": max_cable_residuals["rotor_transport_m"],
        "maximum_internal_line_force_residual_n": max_cable_residuals["endpoint_force_n"],
        "maximum_internal_line_moment_residual_n_m": max_cable_residuals["endpoint_moment_n_m"],
        "maximum_cable_constitutive_tension_residual_n": max_cable_residuals["constitutive_tension_n"],
        "final_left_tension_n": final_metrics["sides"]["left"]["tension_n"],
        "final_right_tension_n": final_metrics["sides"]["right"]["tension_n"],
        "final_body_com_m": final_metrics["com_m"],
        "final_left_projectile_position_m": final_metrics["sides"]["left"]["projectile_position_m"],
        "final_right_projectile_position_m": final_metrics["sides"]["right"]["projectile_position_m"],
        "final_left_projectile_q": final_metrics["sides"]["left"]["projectile_q"],
        "final_right_projectile_q": final_metrics["sides"]["right"]["projectile_q"],
        "final_battery_soc": state.battery_soc,
        "final_battery_temperature_deg_c": state.battery_temperature_deg_c,
        "final_left_motor_temperature_deg_c": state.axes["left"].motor_temperature_deg_c,
        "final_right_motor_temperature_deg_c": state.axes["right"].motor_temperature_deg_c,
        "final_left_esc_temperature_deg_c": state.axes["left"].esc_temperature_deg_c,
        "final_right_esc_temperature_deg_c": state.axes["right"].esc_temperature_deg_c,
        "final_bus_voltage_v": state.bus_voltage_v,
        "motion_authorized": False,
        "support_release_authorized": False,
        "structural_proof_passed": False,
        "drivetrain_physical_angular_momentum_modeled": False,
        "distributed_cable_mass_modeled": False,
        "moving_paid_length_energy_validated": False,
        "unsupported_motion_or_lift_authorized": False,
    }
    if terminal == "I2_1_BRACED_HOLD_COMPLETE":
        state.supervisor_state = "I2_BRACED_HOLD_COMPLETE"
        events.append({"event": "i2_1_braced_hold_complete", "time_s": state.time_s})
        checkpoint = _make_checkpoint(s, state, summary)
    else:
        checkpoint = None
    return Result(case, tuple(samples), tuple(events), summary, checkpoint)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def nominal_run_gate_checks(s: Scenario, result: Result) -> dict[str, bool]:
    """Evaluate nonrecursive physical gates for one nominal-resolution run."""

    row = result.summary
    gates = s.gates
    drivetrain_fixture = drivetrain_algebraic_fixture(s)
    return {
        "a5b_snapshot_import_is_field_exact": bool(row["input_snapshot_field_exact"]),
        "nominal_completes_full_braced_zero_command_hold": (
            row["terminal_state"] == "I2_1_BRACED_HOLD_COMPLETE"
            and row["fault_code"] == "NONE"
            and abs(float(row["elapsed_time_s"]) - s.duration_s) < 1e-10
        ),
        "support_brakes_zero_commands_and_receivers_remain_interlocked": (
            bool(row["support_active_throughout"])
            and bool(row["holding_brakes_active_throughout"])
            and bool(row["motion_command_was_zero"])
            and bool(row["all_receivers_seated_throughout"])
        ),
        "body_projectiles_tension_and_transport_remain_stationary": (
            float(row["maximum_body_com_excursion_m"]) <= gates["maximum_body_com_excursion_m"]
            and float(row["maximum_projectile_position_excursion_m"]) <= gates["maximum_projectile_position_excursion_m"]
            and float(row["maximum_projectile_attitude_excursion_rad"]) <= gates["maximum_projectile_attitude_excursion_rad"]
            and float(row["maximum_tension_span_n"]) <= gates["maximum_tension_span_n"]
            and float(row["maximum_paid_length_change_m"]) <= gates["maximum_paid_length_change_m"]
            and float(row["maximum_axis_speed_rad_per_s"]) <= gates["maximum_axis_speed_rad_per_s"]
            and float(row["maximum_axis_displacement_rad"]) <= gates["maximum_axis_displacement_rad"]
            and float(row["maximum_axis_acceleration_rad_per_s2"]) <= gates["maximum_axis_acceleration_rad_per_s2"]
            and float(row["maximum_generalized_axis_power_w"]) <= gates["maximum_generalized_axis_power_w"]
            and float(row["maximum_motor_mechanical_power_w"]) <= gates["maximum_motor_mechanical_power_w"]
            and float(row["cumulative_brake_work_j"]) <= gates["maximum_static_brake_work_j"]
            and float(row["minimum_holding_brake_capacity_factor"]) >= gates["minimum_holding_brake_capacity_factor"]
            and float(row["maximum_body_speed_m_per_s"]) <= gates["maximum_body_speed_m_per_s"]
            and float(row["maximum_projectile_speed_m_per_s"]) <= gates["maximum_projectile_speed_m_per_s"]
        ),
        "a5b_stationarity_and_receiver_load_gates_hold_for_full_continuation": (
            float(row["maximum_body_angular_speed_rad_per_s"]) <= s.a5b.proof_max_body_angular_speed_rad_per_s
            and float(row["maximum_body_acceleration_m_per_s2"]) <= s.a5b.proof_max_body_acceleration_m_per_s2
            and float(row["maximum_body_angular_acceleration_rad_per_s2"]) <= s.a5b.proof_max_body_angular_acceleration_rad_per_s2
            and float(row["maximum_projectile_angular_speed_rad_per_s"]) <= s.a5b.proof_max_projectile_angular_speed_rad_per_s
            and float(row["maximum_projectile_acceleration_m_per_s2"]) <= s.a5b.proof_max_projectile_acceleration_m_per_s2
            and float(row["maximum_projectile_angular_acceleration_rad_per_s2"]) <= s.a5b.proof_max_projectile_angular_acceleration_rad_per_s2
            and float(row["maximum_capture_point_speed_m_per_s"]) <= s.a5b.proof_max_contact_speed_m_per_s
            and float(row["maximum_raw_tension_rate_n_per_s"]) <= s.a5b.proof_max_tension_rate_n_per_s
            and float(row["maximum_contact_force_n"]) <= s.a5b.impact_capacity_n
            and float(row["maximum_keeper_force_n"]) <= s.a5b.keeper_capacity_n
            and float(row["minimum_keeper_bearing_deflection_m"]) >= s.a5b.retained_min_keeper_deflection_m
            and 0.95 * s.a5b.proof_target_n <= float(row["final_left_tension_n"]) <= 1.05 * s.a5b.proof_target_n
            and 0.95 * s.a5b.proof_target_n <= float(row["final_right_tension_n"]) <= 1.05 * s.a5b.proof_target_n
        ),
        "body_constraint_and_receiver_geometry_remain_valid": (
            float(row["maximum_joint_position_gap_m"]) <= gates["maximum_joint_position_gap_m"]
            and float(row["maximum_joint_velocity_gap_m_per_s"]) <= gates["maximum_joint_velocity_gap_m_per_s"]
            and float(row["maximum_receiver_radial_offset_m"]) <= gates["maximum_receiver_radial_offset_m"]
            and float(row["minimum_receiver_stop_margin_rad"]) >= gates["minimum_receiver_stop_margin_rad"]
        ),
        "braced_fixture_demand_stays_unsaturated_with_margin": (
            not bool(row["support_saturated_ever"])
            and float(row["maximum_support_horizontal_utilization"]) <= gates["maximum_support_horizontal_utilization"]
            and float(row["maximum_support_moment_utilization"]) <= gates["maximum_support_moment_utilization"]
        ),
        "rotor_housing_reactions_close_without_double_counting_static_line_torque": (
            s.line_resultant_at_fairlead
            and float(row["maximum_rotor_housing_internal_torque_residual_n_m"])
            <= gates["maximum_rotor_housing_internal_torque_residual_n_m"]
            and float(row["maximum_internal_torque_pair_residual_n_m"])
            <= gates["maximum_internal_torque_pair_residual_n_m"]
        ),
        "nonzero_drivetrain_geometry_and_torque_algebra_fixtures_pass": all(
            value <= 1e-10 for value in drivetrain_fixture.values()
        ),
        "cable_topology_transport_constitutive_force_and_moment_invariants_close": (
            float(row["maximum_cable_total_length_residual_m"]) <= gates["maximum_cable_length_closure_residual_m"]
            and float(row["maximum_cable_clutch_transport_residual_m"]) <= gates["maximum_cable_length_closure_residual_m"]
            and float(row["maximum_cable_rotor_transport_residual_m"]) <= gates["maximum_cable_length_closure_residual_m"]
            and float(row["maximum_internal_line_force_residual_n"]) <= gates["maximum_internal_line_force_residual_n"]
            and float(row["maximum_internal_line_moment_residual_n_m"]) <= gates["maximum_internal_line_moment_residual_n_m"]
            and float(row["maximum_cable_constitutive_tension_residual_n"]) <= gates["maximum_cable_constitutive_tension_residual_n"]
        ),
        "force_moment_momentum_and_energy_ledgers_close": (
            float(row["maximum_step_force_residual_n"]) <= gates["maximum_step_force_residual_n"]
            and float(row["maximum_step_moment_residual_n_m"]) <= gates["maximum_step_moment_residual_n_m"]
            and float(row["maximum_sampled_physical_body_projectile_linear_momentum_residual_n_s"])
            <= gates["maximum_linear_momentum_residual_n_s"]
            and float(row["maximum_sampled_physical_body_projectile_angular_momentum_residual_n_m_s"])
            <= gates["maximum_angular_momentum_residual_n_m_s"]
            and float(row["maximum_sampled_mechanical_energy_residual_j"])
            <= gates["maximum_mechanical_energy_residual_j"]
        ),
        "electrical_bus_balance_closes_during_idle_hold": (
            float(row["maximum_electrical_power_residual_w"]) <= gates["maximum_electrical_power_residual_w"]
            and abs(float(row["battery_energy_residual_j"])) <= gates["maximum_integrated_electrical_residual_j"]
            and abs(float(row["bus_axis_energy_residual_j"])) <= gates["maximum_integrated_electrical_residual_j"]
            and float(row["maximum_thermal_energy_residual_j"]) <= gates["maximum_thermal_energy_residual_j"]
        ),
        "candidate_keeps_motion_and_support_release_unauthorized": (
            result.checkpoint is not None
            and result.checkpoint.get("status") == "I2_1_BRACED_HOLD_CANDIDATE"
            and not bool(result.checkpoint["motion_authorized"])
            and not bool(result.checkpoint["support_release_authorized"])
            and not bool(row["drivetrain_physical_angular_momentum_modeled"])
            and not bool(row["distributed_cable_mass_modeled"])
            and not bool(row["moving_paid_length_energy_validated"])
            and not bool(row["unsupported_motion_or_lift_authorized"])
        ),
    }


def convergence_check(s: Scenario, nominal: Result | None = None) -> dict[str, Any]:
    case = next(row for row in s.cases if row.name == "nominal_braced_zero_command_hold")
    coarse = simulate_case(s, case) if nominal is None else nominal
    fine = simulate_case(s, case, dt_s=0.5 * s.physics_dt_s)
    position_difference = max(
        body3d.norm(body3d.sub(
            tuple(coarse.summary[f"final_{side}_projectile_position_m"]),
            tuple(fine.summary[f"final_{side}_projectile_position_m"]),
        ))
        for side in ("left", "right")
    )
    attitude_difference = max(
        _norm_quat_difference(
            tuple(coarse.summary[f"final_{side}_projectile_q"]),
            tuple(fine.summary[f"final_{side}_projectile_q"]),
        )
        for side in ("left", "right")
    )
    temperature_difference = max(
        abs(float(coarse.summary[key]) - float(fine.summary[key]))
        for key in (
            "final_battery_temperature_deg_c",
            "final_left_motor_temperature_deg_c", "final_right_motor_temperature_deg_c",
            "final_left_esc_temperature_deg_c", "final_right_esc_temperature_deg_c",
        )
    )
    coarse_linear = float(coarse.summary["final_physical_body_projectile_linear_momentum_residual_n_s"])
    fine_linear = float(fine.summary["final_physical_body_projectile_linear_momentum_residual_n_s"])
    coarse_angular = float(coarse.summary["final_physical_body_projectile_angular_momentum_residual_n_m_s"])
    fine_angular = float(fine.summary["final_physical_body_projectile_angular_momentum_residual_n_m_s"])
    coarse_energy = abs(float(coarse.summary["final_mechanical_energy_residual_j"]))
    fine_energy = abs(float(fine.summary["final_mechanical_energy_residual_j"]))
    fine_gate_checks = nominal_run_gate_checks(s, fine)
    return {
        "fine_terminal_is_complete": fine.summary["terminal_state"] == "I2_1_BRACED_HOLD_COMPLETE",
        "fine_all_nominal_physics_gates_pass": all(fine_gate_checks.values()),
        "fine_nominal_gate_checks": fine_gate_checks,
        "final_com_difference_m": body3d.norm(body3d.sub(
            tuple(coarse.summary["final_body_com_m"]), tuple(fine.summary["final_body_com_m"])
        )),
        "final_tension_difference_n": max(
            abs(float(coarse.summary[f"final_{side}_tension_n"]) - float(fine.summary[f"final_{side}_tension_n"]))
            for side in ("left", "right")
        ),
        "final_projectile_position_difference_m": position_difference,
        "final_projectile_attitude_difference_rad": attitude_difference,
        "final_soc_difference": abs(
            float(coarse.summary["final_battery_soc"]) - float(fine.summary["final_battery_soc"])
        ),
        "final_temperature_difference_deg_c": temperature_difference,
        "linear_momentum_residual_difference_n_s": abs(
            float(coarse.summary["final_physical_body_projectile_linear_momentum_residual_n_s"])
            - float(fine.summary["final_physical_body_projectile_linear_momentum_residual_n_s"])
        ),
        "angular_momentum_residual_difference_n_m_s": abs(
            coarse_angular - fine_angular
        ),
        "energy_residual_difference_j": abs(
            float(coarse.summary["final_mechanical_energy_residual_j"])
            - float(fine.summary["final_mechanical_energy_residual_j"])
        ),
        "residuals_refine_or_are_below_numerical_floor": (
            (max(coarse_linear, fine_linear) <= 1e-10 or fine_linear <= 0.35 * coarse_linear)
            and (max(coarse_angular, fine_angular) <= 1e-10 or fine_angular <= 0.35 * coarse_angular)
            and (max(coarse_energy, fine_energy) <= 1e-7 or fine_energy <= 0.35 * coarse_energy)
        ),
        "fine_residuals": {
            key: value for key, value in fine.summary.items()
            if key.startswith("maximum_") or key.startswith("final_")
            or key in {"battery_energy_residual_j", "bus_axis_energy_residual_j", "support_saturated_ever"}
        },
    }


def evaluate_acceptance(
    s: Scenario,
    results: dict[str, Result],
    convergence: dict[str, Any] | None = None,
) -> dict[str, bool]:
    nominal = results["nominal_braced_zero_command_hold"].summary
    convergence = convergence_check(s, results["nominal_braced_zero_command_hold"]) if convergence is None else convergence
    gates = s.gates
    drivetrain_fixture = drivetrain_algebraic_fixture(s)
    faults = {name: result for name, result in results.items() if name != "nominal_braced_zero_command_hold"}
    acceptance = {
        "a5b_snapshot_import_is_field_exact": bool(nominal["input_snapshot_field_exact"]),
        "nominal_completes_full_braced_zero_command_hold": (
            nominal["terminal_state"] == "I2_1_BRACED_HOLD_COMPLETE"
            and nominal["fault_code"] == "NONE"
            and abs(float(nominal["elapsed_time_s"]) - s.duration_s) < 1e-10
        ),
        "support_brakes_zero_commands_and_receivers_remain_interlocked": (
            bool(nominal["support_active_throughout"])
            and bool(nominal["holding_brakes_active_throughout"])
            and bool(nominal["motion_command_was_zero"])
            and bool(nominal["all_receivers_seated_throughout"])
        ),
        "body_projectiles_tension_and_transport_remain_stationary": (
            float(nominal["maximum_body_com_excursion_m"]) <= gates["maximum_body_com_excursion_m"]
            and float(nominal["maximum_projectile_position_excursion_m"]) <= gates["maximum_projectile_position_excursion_m"]
            and float(nominal["maximum_projectile_attitude_excursion_rad"]) <= gates["maximum_projectile_attitude_excursion_rad"]
            and float(nominal["maximum_tension_span_n"]) <= gates["maximum_tension_span_n"]
            and float(nominal["maximum_paid_length_change_m"]) <= gates["maximum_paid_length_change_m"]
            and float(nominal["maximum_axis_speed_rad_per_s"]) <= gates["maximum_axis_speed_rad_per_s"]
            and float(nominal["maximum_axis_displacement_rad"]) <= gates["maximum_axis_displacement_rad"]
            and float(nominal["maximum_axis_acceleration_rad_per_s2"]) <= gates["maximum_axis_acceleration_rad_per_s2"]
            and float(nominal["maximum_generalized_axis_power_w"]) <= gates["maximum_generalized_axis_power_w"]
            and float(nominal["maximum_motor_mechanical_power_w"]) <= gates["maximum_motor_mechanical_power_w"]
            and float(nominal["cumulative_brake_work_j"]) <= gates["maximum_static_brake_work_j"]
            and float(nominal["minimum_holding_brake_capacity_factor"]) >= gates["minimum_holding_brake_capacity_factor"]
            and float(nominal["maximum_body_speed_m_per_s"]) <= gates["maximum_body_speed_m_per_s"]
            and float(nominal["maximum_projectile_speed_m_per_s"]) <= gates["maximum_projectile_speed_m_per_s"]
        ),
        "a5b_stationarity_and_receiver_load_gates_hold_for_full_continuation": (
            float(nominal["maximum_body_angular_speed_rad_per_s"]) <= s.a5b.proof_max_body_angular_speed_rad_per_s
            and float(nominal["maximum_body_acceleration_m_per_s2"]) <= s.a5b.proof_max_body_acceleration_m_per_s2
            and float(nominal["maximum_body_angular_acceleration_rad_per_s2"]) <= s.a5b.proof_max_body_angular_acceleration_rad_per_s2
            and float(nominal["maximum_projectile_angular_speed_rad_per_s"]) <= s.a5b.proof_max_projectile_angular_speed_rad_per_s
            and float(nominal["maximum_projectile_acceleration_m_per_s2"]) <= s.a5b.proof_max_projectile_acceleration_m_per_s2
            and float(nominal["maximum_projectile_angular_acceleration_rad_per_s2"]) <= s.a5b.proof_max_projectile_angular_acceleration_rad_per_s2
            and float(nominal["maximum_capture_point_speed_m_per_s"]) <= s.a5b.proof_max_contact_speed_m_per_s
            and float(nominal["maximum_raw_tension_rate_n_per_s"]) <= s.a5b.proof_max_tension_rate_n_per_s
            and float(nominal["maximum_contact_force_n"]) <= s.a5b.impact_capacity_n
            and float(nominal["maximum_keeper_force_n"]) <= s.a5b.keeper_capacity_n
            and float(nominal["minimum_keeper_bearing_deflection_m"]) >= s.a5b.retained_min_keeper_deflection_m
            and 0.95 * s.a5b.proof_target_n <= float(nominal["final_left_tension_n"]) <= 1.05 * s.a5b.proof_target_n
            and 0.95 * s.a5b.proof_target_n <= float(nominal["final_right_tension_n"]) <= 1.05 * s.a5b.proof_target_n
        ),
        "body_constraint_and_receiver_geometry_remain_valid": (
            float(nominal["maximum_joint_position_gap_m"]) <= gates["maximum_joint_position_gap_m"]
            and float(nominal["maximum_joint_velocity_gap_m_per_s"]) <= gates["maximum_joint_velocity_gap_m_per_s"]
            and float(nominal["maximum_receiver_radial_offset_m"]) <= gates["maximum_receiver_radial_offset_m"]
            and float(nominal["minimum_receiver_stop_margin_rad"]) >= gates["minimum_receiver_stop_margin_rad"]
        ),
        "braced_fixture_demand_stays_unsaturated_with_margin": (
            not bool(nominal["support_saturated_ever"])
            and float(nominal["maximum_support_horizontal_utilization"])
            <= gates["maximum_support_horizontal_utilization"]
            and float(nominal["maximum_support_moment_utilization"])
            <= gates["maximum_support_moment_utilization"]
        ),
        "rotor_housing_reactions_close_without_double_counting_static_line_torque": (
            s.line_resultant_at_fairlead
            and float(nominal["maximum_rotor_housing_internal_torque_residual_n_m"])
            <= gates["maximum_rotor_housing_internal_torque_residual_n_m"]
            and float(nominal["maximum_internal_torque_pair_residual_n_m"])
            <= gates["maximum_internal_torque_pair_residual_n_m"]
        ),
        "nonzero_drivetrain_geometry_and_torque_algebra_fixtures_pass": all(
            value <= 1e-10 for value in drivetrain_fixture.values()
        ),
        "cable_topology_transport_constitutive_force_and_moment_invariants_close": (
            float(nominal["maximum_cable_total_length_residual_m"])
            <= gates["maximum_cable_length_closure_residual_m"]
            and float(nominal["maximum_cable_clutch_transport_residual_m"])
            <= gates["maximum_cable_length_closure_residual_m"]
            and float(nominal["maximum_cable_rotor_transport_residual_m"])
            <= gates["maximum_cable_length_closure_residual_m"]
            and float(nominal["maximum_internal_line_force_residual_n"])
            <= gates["maximum_internal_line_force_residual_n"]
            and float(nominal["maximum_internal_line_moment_residual_n_m"])
            <= gates["maximum_internal_line_moment_residual_n_m"]
            and float(nominal["maximum_cable_constitutive_tension_residual_n"])
            <= gates["maximum_cable_constitutive_tension_residual_n"]
        ),
        "force_moment_momentum_and_energy_ledgers_close": (
            float(nominal["maximum_step_force_residual_n"]) <= gates["maximum_step_force_residual_n"]
            and float(nominal["maximum_step_moment_residual_n_m"]) <= gates["maximum_step_moment_residual_n_m"]
            and float(nominal["maximum_sampled_physical_body_projectile_linear_momentum_residual_n_s"])
            <= gates["maximum_linear_momentum_residual_n_s"]
            and float(nominal["maximum_sampled_physical_body_projectile_angular_momentum_residual_n_m_s"])
            <= gates["maximum_angular_momentum_residual_n_m_s"]
            and float(nominal["maximum_sampled_mechanical_energy_residual_j"]) <= gates["maximum_mechanical_energy_residual_j"]
        ),
        "electrical_bus_balance_closes_during_idle_hold": (
            float(nominal["maximum_electrical_power_residual_w"])
            <= gates["maximum_electrical_power_residual_w"]
            and abs(float(nominal["battery_energy_residual_j"]))
            <= gates["maximum_integrated_electrical_residual_j"]
            and abs(float(nominal["bus_axis_energy_residual_j"]))
            <= gates["maximum_integrated_electrical_residual_j"]
            and float(nominal["maximum_thermal_energy_residual_j"])
            <= gates["maximum_thermal_energy_residual_j"]
        ),
        "support_brake_motion_and_receiver_faults_block_continuation": all(
            result.summary["terminal_state"] == "FAULT_BLOCKED_I2_1"
            and result.summary["fault_code"] != "NONE"
            and result.checkpoint is None
            for result in faults.values()
        ) and (
            results["support_feedback_lost_mid_hold"].summary["fault_code"]
            == "SUPPORT_FEEDBACK_LOST"
            and abs(
                float(results["support_feedback_lost_mid_hold"].summary["elapsed_time_s"])
                - 0.75
            ) < 1e-10
            and int(results["support_feedback_lost_mid_hold"].summary["rhs_evaluations"])
            == 4 * round(0.75 / s.physics_dt_s)
        ),
        "initial_support_interlock_blocks_before_rhs_or_clock_advance": (
            results["support_feedback_open_at_start"].summary["fault_code"] == "SUPPORT_INTERLOCK_OPEN"
            and int(results["support_feedback_open_at_start"].summary["rhs_evaluations"]) == 0
            and float(results["support_feedback_open_at_start"].summary["elapsed_time_s"]) == 0.0
            and results["support_feedback_open_at_start"].samples[0]["absolute_time_s"]
            == s.input_snapshot["time_s"]
        ),
        "half_step_solution_is_converged": (
            bool(convergence["fine_terminal_is_complete"])
            and bool(convergence["fine_all_nominal_physics_gates_pass"])
            and float(convergence["final_com_difference_m"]) <= gates["maximum_half_step_final_com_difference_m"]
            and float(convergence["final_tension_difference_n"]) <= gates["maximum_half_step_final_tension_difference_n"]
            and float(convergence["final_projectile_position_difference_m"])
            <= gates["maximum_half_step_projectile_position_difference_m"]
            and float(convergence["final_projectile_attitude_difference_rad"])
            <= gates["maximum_half_step_projectile_attitude_difference_rad"]
            and float(convergence["final_soc_difference"]) <= gates["maximum_half_step_soc_difference"]
            and float(convergence["final_temperature_difference_deg_c"])
            <= gates["maximum_half_step_temperature_difference_deg_c"]
            and float(convergence["linear_momentum_residual_difference_n_s"])
            <= gates["maximum_half_step_momentum_residual_difference_n_s"]
            and float(convergence["angular_momentum_residual_difference_n_m_s"])
            <= gates["maximum_half_step_angular_momentum_residual_difference_n_m_s"]
            and float(convergence["energy_residual_difference_j"])
            <= gates["maximum_half_step_energy_residual_difference_j"]
            and bool(convergence["residuals_refine_or_are_below_numerical_floor"])
        ),
        "candidate_keeps_motion_and_support_release_unauthorized": (
            results["nominal_braced_zero_command_hold"].checkpoint is not None
            and results["nominal_braced_zero_command_hold"].checkpoint["status"]
            == "I2_1_BRACED_HOLD_CANDIDATE"
            and not bool(results["nominal_braced_zero_command_hold"].checkpoint["motion_authorized"])
            and not bool(results["nominal_braced_zero_command_hold"].checkpoint["support_release_authorized"])
            and not bool(nominal["drivetrain_physical_angular_momentum_modeled"])
            and not bool(nominal["distributed_cable_mass_modeled"])
            and not bool(nominal["moving_paid_length_energy_validated"])
            and not bool(nominal["unsupported_motion_or_lift_authorized"])
        ),
    }
    acceptance.update(
        nominal_run_gate_checks(s, results["nominal_braced_zero_command_hold"])
    )
    return acceptance
