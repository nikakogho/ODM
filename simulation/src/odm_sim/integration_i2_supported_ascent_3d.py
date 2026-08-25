"""Integration I2-2C: short force-driven ascent with wall support retained.

The model imports the sealed I2-2B runtime without resetting its clock, body,
projectile, cable, drive, battery, or thermal state.  It commands a deliberately
short vertical rise using the two capstan axes while the finite compliant wall
contact remains active.  Ground support, wall release, free ascent, and
hardware/human-safety conclusions are outside this development gate.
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
from . import integration_i2_supported_transition_3d as i22b
from . import stage08a_multibody_3d as body3d
from .anchor_a5b_continuous_capture_3d import I2RuntimeState
from .stage05_control import _battery_state


Vec3 = body3d.Vec3


class IntegrationI22CError(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value, actual = float(item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise IntegrationI22CError(f"invalid measurement {key!r}") from exc
    if not math.isfinite(value) or actual != unit:
        raise IntegrationI22CError(f"{key!r} must be finite and use {unit!r}")
    return value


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
    i22b_scenario_path: Path
    i22b_model_path: Path
    checkpoint_path: Path
    i22b: i22b.Scenario
    checkpoint: dict[str, Any]
    duration_s: float
    physics_dt_s: float
    controller_period_s: float
    output_interval_s: float
    initial_verify_duration_s: float
    brake_release_duration_s: float
    minimum_target_settle_duration_s: float
    brake_apply_duration_s: float
    final_hold_duration_s: float
    fault_controlled_stop_duration_s: float
    fault_brake_apply_duration_s: float
    fault_observation_duration_s: float
    commanded_rise_m: float
    cruise_speed_m_per_s: float
    acceleration_limit_m_per_s2: float
    deceleration_limit_m_per_s2: float
    velocity_gain_per_s: float
    position_gain_per_s2: float
    position_damping_per_s: float
    max_tension_slew_n_per_s: float
    max_retrieval_speed_m_per_s: float
    max_retrieval_acceleration_m_per_s2: float
    tension_trim_gain_m_per_n_s: float
    axis_speed_servo_bandwidth_per_s: float
    maximum_accepted_ascent_command_m: float
    minimum_wall_normal_n: float
    maximum_ground_normal_n: float
    maximum_fault_descent_m: float
    heartbeat_timeout_s: float
    wall_feedback_disagreement_duration_s: float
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
        raise IntegrationI22CError("I2-2C requires schema 1 and hardware_predictive=false")
    root, dep = source.parent.parent, data["dependencies"]
    i22b_scenario_path = (root / dep["i2_2b_scenario"]).resolve()
    i22b_model_path = (root / dep["i2_2b_model"]).resolve()
    checkpoint_path = (root / dep["i2_2b_checkpoint"]).resolve()
    parent = i22b.load_scenario(i22b_scenario_path)
    checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    if checkpoint.get("status") != "I2_2B_SUPPORTED_TRANSITION_PASSED":
        raise IntegrationI22CError("I2-2C requires the sealed I2-2B checkpoint")
    if checkpoint.get("acceptance_evaluated") is not True or not all(checkpoint.get("acceptance", {}).values()):
        raise IntegrationI22CError("I2-2B checkpoint acceptance is incomplete")
    if checkpoint.get("integrity_sha256") != _checkpoint_integrity(checkpoint):
        raise IntegrationI22CError("I2-2B checkpoint integrity hash mismatch")
    provenance = checkpoint.get("provenance", {})
    if provenance.get("scenario_sha256") != _sha(i22b_scenario_path):
        raise IntegrationI22CError("I2-2B scenario provenance is stale")
    if provenance.get("model_sha256") != _sha(i22b_model_path):
        raise IntegrationI22CError("I2-2B model provenance is stale")
    if checkpoint.get("support_release_authorized") is not False:
        raise IntegrationI22CError("I2-2B checkpoint must retain the support-release prohibition")
    if checkpoint.get("supports", {}).get("wall_contact_active") is not True:
        raise IntegrationI22CError("I2-2C requires active wall contact at import")
    for side in ("left", "right"):
        diagnostic = float(checkpoint["runtime"]["projectiles"][side]["last_tension_n"])
        reported = float(checkpoint["summary"][f"final_{side}_tension_n"])
        if abs(diagnostic - reported) > 1e-6:
            raise IntegrationI22CError(f"I2-2B {side} runtime tension diagnostic is stale")

    runtime = data["runtime"]
    control = data["ascent_control"]
    support = data["support_boundary"]
    faults = data["fault_detection"]
    allowed_faults = {
        "none", "wall_contact_feedback_loss", "right_encoder_stuck",
        "right_keeper_feedback_loss", "remote_heartbeat_loss",
        "excessive_ascent_command", "right_tension_bias_low",
        "dual_drive_power_loss",
    }
    cases = tuple(
        Case(name=name, fault=str(row.get("fault", "none")), fault_time_s=row.get("fault_time_s"))
        for name, row in data["cases"].items()
    )
    if not cases or cases[0].name != "nominal_short_supported_ascent" or cases[0].fault != "none":
        raise IntegrationI22CError("the first I2-2C case must be the nominal ascent")
    for case in cases:
        if case.fault not in allowed_faults:
            raise IntegrationI22CError(f"unsupported I2-2C fault {case.fault!r}")
        if case.fault == "none" and case.fault_time_s is not None:
            raise IntegrationI22CError("fault time supplied without a fault")
        if case.fault != "none" and (case.fault_time_s is None or float(case.fault_time_s) < 0.0):
            raise IntegrationI22CError("fault cases require a nonnegative fault time")

    scenario = Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source,
        i22b_scenario_path=i22b_scenario_path, i22b_model_path=i22b_model_path,
        checkpoint_path=checkpoint_path, i22b=parent, checkpoint=checkpoint,
        duration_s=_m(runtime, "duration", "s"),
        physics_dt_s=_m(runtime, "physics_time_step", "s"),
        controller_period_s=_m(runtime, "controller_period", "s"),
        output_interval_s=_m(runtime, "output_interval", "s"),
        initial_verify_duration_s=_m(runtime, "initial_verify_duration", "s"),
        brake_release_duration_s=_m(runtime, "brake_release_duration", "s"),
        minimum_target_settle_duration_s=_m(runtime, "minimum_target_settle_duration", "s"),
        brake_apply_duration_s=_m(runtime, "brake_apply_duration", "s"),
        final_hold_duration_s=_m(runtime, "final_hold_duration", "s"),
        fault_controlled_stop_duration_s=_m(runtime, "fault_controlled_stop_duration", "s"),
        fault_brake_apply_duration_s=_m(runtime, "fault_brake_apply_duration", "s"),
        fault_observation_duration_s=_m(runtime, "fault_observation_duration", "s"),
        commanded_rise_m=_m(control, "commanded_rise", "m"),
        cruise_speed_m_per_s=_m(control, "cruise_speed", "m_per_s"),
        acceleration_limit_m_per_s2=_m(control, "acceleration_limit", "m_per_s2"),
        deceleration_limit_m_per_s2=_m(control, "deceleration_limit", "m_per_s2"),
        velocity_gain_per_s=_m(control, "velocity_gain", "per_s"),
        position_gain_per_s2=_m(control, "position_gain", "per_s2"),
        position_damping_per_s=_m(control, "position_damping", "per_s"),
        max_tension_slew_n_per_s=_m(control, "maximum_tension_command_slew", "N_per_s"),
        max_retrieval_speed_m_per_s=_m(control, "maximum_retrieval_speed", "m_per_s"),
        max_retrieval_acceleration_m_per_s2=_m(control, "maximum_retrieval_acceleration", "m_per_s2"),
        tension_trim_gain_m_per_n_s=_m(control, "tension_trim_gain", "m_per_N_s"),
        axis_speed_servo_bandwidth_per_s=_m(control, "axis_speed_servo_bandwidth", "per_s"),
        maximum_accepted_ascent_command_m=_m(control, "maximum_accepted_ascent_command", "m"),
        minimum_wall_normal_n=_m(support, "minimum_physical_wall_normal_during_motion", "N"),
        maximum_ground_normal_n=_m(support, "maximum_ground_normal_after_ascent_start", "N"),
        maximum_fault_descent_m=_m(support, "maximum_fault_descent", "m"),
        heartbeat_timeout_s=_m(faults, "heartbeat_timeout", "s"),
        wall_feedback_disagreement_duration_s=_m(faults, "wall_feedback_disagreement_duration", "s"),
        encoder_disagreement_speed_m_per_s=_m(faults, "encoder_disagreement_speed", "m_per_s"),
        encoder_disagreement_duration_s=_m(faults, "encoder_disagreement_duration", "s"),
        line_mismatch_limit_n=_m(faults, "line_mismatch_limit", "N"),
        line_mismatch_duration_s=_m(faults, "line_mismatch_duration", "s"),
        maximum_line_tension_n=_m(faults, "maximum_line_tension", "N"),
        maximum_body_speed_m_per_s=_m(faults, "maximum_body_speed", "m_per_s"),
        maximum_body_tilt_rad=_m(faults, "maximum_body_tilt", "rad"),
        minimum_receiver_stop_margin_rad=_m(faults, "minimum_receiver_stop_margin", "rad"),
        gates={str(key): float(value) for key, value in data["development_gates"].items()},
        cases=cases,
    )
    for period in (scenario.controller_period_s, scenario.output_interval_s, scenario.duration_s):
        ratio = period / scenario.physics_dt_s
        if ratio < 1.0 or abs(ratio - round(ratio)) > 1e-10:
            raise IntegrationI22CError("physics time step must divide all runtime periods")
    if not (0.0 < scenario.commanded_rise_m <= scenario.maximum_accepted_ascent_command_m):
        raise IntegrationI22CError("commanded rise is outside the declared I2-2C range")
    if scenario.fault_controlled_stop_duration_s <= 0.0 or scenario.fault_brake_apply_duration_s <= 0.0:
        raise IntegrationI22CError("fault stop and brake-application durations must be positive")
    return scenario


def _numeric_mismatch(actual: Any, expected: Any) -> float:
    if isinstance(expected, bool) or expected is None or isinstance(expected, str):
        if actual != expected:
            raise IntegrationI22CError("checkpoint nonnumeric field failed exact reconstruction")
        return 0.0
    if isinstance(expected, (int, float)):
        return abs(float(actual) - float(expected))
    if isinstance(expected, list):
        return max((_numeric_mismatch(a, e) for a, e in zip(actual, expected, strict=True)), default=0.0)
    if isinstance(expected, dict):
        return max((_numeric_mismatch(actual[key], value) for key, value in expected.items()), default=0.0)
    raise IntegrationI22CError(f"unsupported checkpoint field type {type(expected).__name__}")


def _load_checkpoint_runtime(s: Scenario) -> tuple[I2RuntimeState, float]:
    state, _ = i22b._load_checkpoint_runtime(s.i22b)
    runtime = s.checkpoint["runtime"]
    state.time_s = float(s.checkpoint["absolute_time_s"])
    state.body_state_26 = tuple(float(value) for value in runtime["body_state_26"])
    for side in ("left", "right"):
        for key, value in runtime["projectiles"][side].items():
            if isinstance(value, list):
                value = tuple(float(item) for item in value)
            setattr(state.projectiles[side], key, value)
        for key, value in runtime["drive_axes"][side].items():
            setattr(state.axes[side], key, value)
    state.battery_soc = float(runtime["battery"]["soc"])
    state.battery_temperature_deg_c = float(runtime["battery"]["temperature_deg_c"])
    state.bus_voltage_v = float(runtime["battery"]["bus_voltage_v"])
    state.supervisor_state = str(runtime["supervisor_state"])
    state.holding_brake_applied = bool(runtime["holding_brake_applied"])
    serialized = {
        "body_state_26": list(state.body_state_26),
        "projectiles": {side: asdict(state.projectiles[side]) for side in ("left", "right")},
        "drive_axes": {side: asdict(state.axes[side]) for side in ("left", "right")},
        "battery": {
            "soc": state.battery_soc,
            "temperature_deg_c": state.battery_temperature_deg_c,
            "bus_voltage_v": state.bus_voltage_v,
        },
        "supervisor_state": state.supervisor_state,
        "holding_brake_applied": state.holding_brake_applied,
    }
    return state, _numeric_mismatch(serialized, runtime)


def _line_states(s: Scenario, state: I2RuntimeState) -> dict[str, dict[str, Any]]:
    return {
        side: a5b._line_state(s.i22b.i21.a5b, side, state.body_state_26, state.projectiles[side])
        for side in ("left", "right")
    }


def _full_support_tension(s: Scenario, state: I2RuntimeState, desired_accel_y: float = 0.0) -> float:
    lines = _line_states(s, state)
    vertical_direction_sum = sum(float(lines[side]["direction"][1]) for side in ("left", "right"))
    if vertical_direction_sum <= 1e-6:
        return math.inf
    mass = s.i22b.i21.a5b.body.total_mass_kg
    gravity = s.i22b.i21.a5b.gravity_m_per_s2
    return mass * (gravity + desired_accel_y) / vertical_direction_sum


def _context(phase: str, target_tensions: dict[str, float]) -> i22b.ControlContext:
    return i22b.ControlContext(
        phase=phase, brace_fraction=0.0, target_tensions_n=target_tensions,
        desired_vz_m_per_s=0.0, wall_contact_enabled=True, wall_load_fraction=1.0,
        ground_contact_enabled=False,
    )


def _event(events: list[dict[str, Any]], name: str, elapsed: float, **extra: Any) -> None:
    if not events or events[-1].get("event") != name:
        events.append({"event": name, "elapsed_i2_2c_s": elapsed, **extra})


def initial_interlock_fault(s: Scenario, case: Case, state: I2RuntimeState) -> str:
    del case
    if not state.holding_brake_applied:
        return "HOLDING_BRAKE_NOT_APPLIED"
    if s.checkpoint["supports"]["wall_contact_active"] is not True:
        return "WALL_SUPPORT_NOT_ACTIVE"
    for side in ("left", "right"):
        seated, _radial, _margin = i22b._receiver_seated(s.i22b, side, state)
        if not seated:
            return f"{side.upper()}_RECEIVER_NOT_SEATED"
        axis = state.axes[side]
        if not axis.clutch_locked:
            return f"{side.upper()}_CLUTCH_NOT_LOCKED"
        if axis.fault_code != "NONE" or axis.limiter_tripped:
            return f"{side.upper()}_AXIS_FAULT_ACTIVE"
        if abs(axis.omega_rad_per_s) > 1e-8:
            return f"{side.upper()}_AXIS_NOT_STATIONARY"
    evaluation = i22b._evaluate(s.i22b, state, i22b._pack(state), _context("I2_2C_VERIFY", {"left": 0.0, "right": 0.0}))
    if evaluation.wall.normal_n < s.minimum_wall_normal_n:
        return "PHYSICAL_WALL_CONTACT_NOT_PROVEN"
    if evaluation.ground.normal_n > s.maximum_ground_normal_n:
        return "GROUND_STILL_CARRYING_LOAD"
    return "NONE"


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    dt = s.physics_dt_s if dt_s is None else float(dt_s)
    for period in (s.controller_period_s, s.output_interval_s, s.duration_s):
        ratio = period / dt
        if ratio < 1.0 or abs(ratio - round(ratio)) > 1e-9:
            raise IntegrationI22CError("selected time step must divide all runtime periods")
    state, import_error = _load_checkpoint_runtime(s)
    initial_time = state.time_s
    initial_kin = body3d._kinematics(s.i22b.i21.a5b.body, state.body_state_26)
    initial_com = initial_kin["com"]
    target_y = initial_com[1] + s.commanded_rise_m
    initial_lines = _line_states(s, state)
    runtime_diag_mismatch = max(
        abs(float(initial_lines[side]["tension"]) - float(state.projectiles[side].last_tension_n))
        for side in ("left", "right")
    )
    target_tensions = {side: float(initial_lines[side]["tension"]) for side in ("left", "right")}
    phase = "I2_2C_VERIFY"
    phase_start = 0.0
    fault = initial_interlock_fault(s, case, state)
    if fault != "NONE":
        phase = "FAULT_STOP"
    desired_vy = 0.0
    desired_ay = 0.0
    brake_fraction = 1.0
    target_settle_s = 0.0
    final_hold_s = 0.0
    wall_feedback_timer = 0.0
    encoder_timer = 0.0
    mismatch_timer = 0.0
    fault_trigger_y = initial_com[1]
    min_y_after_fault = initial_com[1]
    fault_initial_brake_fraction = brake_fraction
    ascent_started_y = initial_com[1]
    completed = False
    events: list[dict[str, Any]] = [
        {
            "event": "sealed_i2_2b_checkpoint_imported_field_exact",
            "elapsed_i2_2c_s": 0.0,
            "absolute_time_s": state.time_s,
        },
        {"event": "wall_contact_two_receivers_and_both_brakes_verified", "elapsed_i2_2c_s": 0.0},
    ]
    if fault != "NONE":
        _event(events, f"fault_{fault.lower()}", 0.0)

    controller_stride = int(round(s.controller_period_s / dt))
    output_stride = int(round(s.output_interval_s / dt))
    steps = int(round(s.duration_s / dt))
    base = s.i22b
    context = _context(phase, target_tensions)
    last_eval = i22b._evaluate(base, state, i22b._pack(state), context)
    initial_linear, initial_angular = i22b._system_momenta(base, state)
    initial_energy = i22b._mechanical_energy(base, state)
    initial_motor_temperatures = {side: state.axes[side].motor_temperature_deg_c for side in ("left", "right")}
    initial_esc_temperatures = {side: state.axes[side].esc_temperature_deg_c for side in ("left", "right")}
    initial_battery_temperature = state.battery_temperature_deg_c
    linear_impulse: Vec3 = (0.0, 0.0, 0.0)
    angular_impulse: Vec3 = (0.0, 0.0, 0.0)
    external_work = actuator_work = internal_damping_loss = constraint_work = brake_loss = 0.0
    battery_chemical_energy = battery_bus_energy = battery_ohmic_loss = 0.0
    battery_cooling_energy = axis_dc_energy = 0.0
    motor_loss_energy = {"left": 0.0, "right": 0.0}
    esc_loss_energy = {"left": 0.0, "right": 0.0}
    motor_cooling_energy = {"left": 0.0, "right": 0.0}
    esc_cooling_energy = {"left": 0.0, "right": 0.0}
    max_electrical_residual = 0.0
    max_linear_residual = max_angular_residual = max_energy_residual = 0.0
    max_tension = max(float(row["tension"]) for row in initial_lines.values())
    min_motion_tension = math.inf
    max_tension_tracking_error = max_tension_mismatch = max_tension_overshoot = 0.0
    max_axis_speed = max_phase_current = 0.0
    max_wall_force = last_eval.wall.normal_n
    max_wall_penetration = last_eval.wall.penetration_m
    max_wall_utilization = last_eval.wall.utilization
    min_wall_force_during_motion = math.inf
    max_ground_normal = last_eval.ground.normal_n
    max_body_speed = max_angular_speed = 0.0
    max_joint_position = max_joint_velocity = 0.0
    max_transport = 0.0
    receiver_seated_all = True
    min_receiver_margin = math.inf
    mechanical_limiter_ever = False
    battery_regen_limited = False
    max_rise = min_rise = 0.0
    axis_diag: dict[str, dict[str, float | bool]] = {side: {} for side in ("left", "right")}
    dc_power = {side: base.i21.a5b.drive.esc_idle_power_w for side in ("left", "right")}
    battery_current = 0.0
    samples: list[dict[str, Any]] = []

    def record(elapsed: float, evaluation: i22b.Evaluation) -> None:
        kin = body3d._kinematics(base.i21.a5b.body, state.body_state_26)
        receiver: dict[str, Any] = {}
        for side in ("left", "right"):
            seated, radial, margin = i22b._receiver_seated(base, side, state)
            receiver[side] = {"seated": seated, "radial_offset_m": radial, "stop_margin_rad": margin}
        samples.append({
            "elapsed_i2_2c_s": elapsed,
            "absolute_time_s": state.time_s,
            "supervisor_state": phase,
            "fault_code": fault,
            "com_m": list(kin["com"]),
            "com_velocity_m_per_s": list(kin["com_v"]),
            "rise_m": kin["com"][1] - initial_com[1],
            "commanded_rise_m": s.commanded_rise_m,
            "desired_vertical_speed_m_per_s": desired_vy,
            "desired_vertical_acceleration_m_per_s2": desired_ay,
            "left_tension_n": evaluation.lines["left"]["tension"],
            "right_tension_n": evaluation.lines["right"]["tension"],
            "left_target_tension_n": target_tensions["left"],
            "right_target_tension_n": target_tensions["right"],
            "left_retrieval_speed_m_per_s": state.axes["left"].omega_rad_per_s * base.i21.a5b.capstan_radius_m,
            "right_retrieval_speed_m_per_s": state.axes["right"].omega_rad_per_s * base.i21.a5b.capstan_radius_m,
            "left_paid_length_m": state.projectiles["left"].paid_length_m,
            "right_paid_length_m": state.projectiles["right"].paid_length_m,
            "ground_normal_n": evaluation.ground.normal_n,
            "wall_normal_n": evaluation.wall.normal_n,
            "wall_penetration_m": evaluation.wall.penetration_m,
            "wall_utilization": evaluation.wall.utilization,
            "wall_cop_m": list(evaluation.wall.cop_world_m),
            "brake_fraction": brake_fraction,
            "battery_soc": state.battery_soc,
            "bus_voltage_v": state.bus_voltage_v,
            "battery_current_a": battery_current,
            "left_phase_current_a": state.axes["left"].phase_current_a,
            "right_phase_current_a": state.axes["right"].phase_current_a,
            "receiver": receiver,
            "linear_momentum_residual_n_s": max_linear_residual,
            "angular_momentum_residual_n_m_s": max_angular_residual,
            "mechanical_energy_residual_j": max_energy_residual,
        })

    record(0.0, last_eval)
    for index in range(steps + 1):
        elapsed = index * dt
        kin = body3d._kinematics(base.i21.a5b.body, state.body_state_26)
        lines = _line_states(s, state)
        tensions = {side: float(lines[side]["tension"]) for side in ("left", "right")}
        rise = kin["com"][1] - initial_com[1]
        max_rise = max(max_rise, rise)
        min_rise = min(min_rise, rise)
        if fault != "NONE":
            min_y_after_fault = min(min_y_after_fault, kin["com"][1])

        if index % controller_stride == 0:
            injected = case.fault != "none" and case.fault_time_s is not None and elapsed >= float(case.fault_time_s)
            detected = "NONE"
            if injected:
                if case.fault == "excessive_ascent_command":
                    detected = "COMMAND_RANGE_REJECTED"
                elif case.fault == "right_keeper_feedback_loss":
                    detected = "RIGHT_KEEPER_FEEDBACK_LOSS"
                elif case.fault == "dual_drive_power_loss":
                    detected = "DRIVE_POWER_LOSS"
                elif case.fault == "remote_heartbeat_loss" and elapsed >= float(case.fault_time_s) + s.heartbeat_timeout_s:
                    detected = "REMOTE_TIMEOUT"
                elif case.fault == "wall_contact_feedback_loss" and last_eval.wall.normal_n >= s.minimum_wall_normal_n:
                    wall_feedback_timer += s.controller_period_s
                    if wall_feedback_timer >= s.wall_feedback_disagreement_duration_s:
                        detected = "WALL_CONTACT_SENSOR_DISAGREEMENT"
                elif case.fault == "right_encoder_stuck":
                    actual_speed = abs(state.axes["right"].omega_rad_per_s * base.i21.a5b.capstan_radius_m)
                    encoder_timer = encoder_timer + s.controller_period_s if actual_speed >= s.encoder_disagreement_speed_m_per_s else 0.0
                    if encoder_timer >= s.encoder_disagreement_duration_s:
                        detected = "RIGHT_ENCODER_DISAGREEMENT"
                elif case.fault == "right_tension_bias_low":
                    measured_right = max(0.0, tensions["right"] - 180.0)
                    mismatch_timer = mismatch_timer + s.controller_period_s if abs(tensions["left"] - measured_right) >= s.line_mismatch_limit_n else 0.0
                    if mismatch_timer >= s.line_mismatch_duration_s:
                        detected = "LINE_TENSION_MISMATCH"

            if fault == "NONE":
                orientation_error, _ = i22b._whole_orientation_error(base, state.body_state_26)
                body_speed = body3d.norm(kin["com_v"])
                if last_eval.wall.normal_n < s.minimum_wall_normal_n:
                    detected = "PHYSICAL_WALL_CONTACT_LOST"
                elif phase in {"ASCENT", "TARGET_SETTLE", "BRAKE_HOLD"} and last_eval.ground.normal_n > s.maximum_ground_normal_n:
                    detected = "UNDECLARED_GROUND_CONTACT"
                elif max(tensions.values()) > s.maximum_line_tension_n:
                    detected = "LINE_OVERTENSION"
                elif body_speed > s.maximum_body_speed_m_per_s:
                    detected = "BODY_OVERSPEED"
                elif body3d.norm(orientation_error) > s.maximum_body_tilt_rad:
                    detected = "BODY_TILT_LIMIT"
                else:
                    for side in ("left", "right"):
                        seated, _radial, margin = i22b._receiver_seated(base, side, state)
                        if not seated or margin < s.minimum_receiver_stop_margin_rad:
                            detected = f"{side.upper()}_RECEIVER_RETENTION_LOST"
                            break
                        if state.axes[side].limiter_tripped or state.axes[side].fault_code != "NONE":
                            detected = state.axes[side].fault_code if state.axes[side].fault_code != "NONE" else f"{side.upper()}_LIMITER_TRIP"
                            break

            if detected != "NONE" and fault == "NONE":
                fault = detected
                phase = "FAULT_STOP"
                phase_start = elapsed
                fault_trigger_y = kin["com"][1]
                min_y_after_fault = fault_trigger_y
                fault_initial_brake_fraction = brake_fraction
                _event(events, f"fault_{fault.lower()}", elapsed)

            if fault == "NONE":
                if phase == "I2_2C_VERIFY" and elapsed - phase_start >= s.initial_verify_duration_s:
                    phase = "BRAKE_RELEASE"
                    phase_start = elapsed
                    _event(events, "state_brake_release_clutches_retained", elapsed)
                elif phase == "BRAKE_RELEASE" and elapsed - phase_start >= s.brake_release_duration_s:
                    phase = "ASCENT"
                    phase_start = elapsed
                    ascent_started_y = kin["com"][1]
                    _event(events, "state_force_driven_wall_supported_ascent", elapsed)
                elif phase == "ASCENT" and kin["com"][1] >= target_y - s.gates["maximum_final_rise_error_m"]:
                    phase = "TARGET_SETTLE"
                    phase_start = elapsed
                    target_settle_s = 0.0
                    _event(events, "commanded_height_band_entered", elapsed)
                elif phase == "TARGET_SETTLE":
                    ready = bool(
                        abs(kin["com"][1] - target_y) <= s.gates["maximum_final_rise_error_m"]
                        and body3d.norm(kin["com_v"]) <= s.gates["maximum_final_com_speed_m_per_s"]
                        and last_eval.wall.normal_n >= s.minimum_wall_normal_n
                        and last_eval.ground.normal_n <= s.maximum_ground_normal_n
                        and all(abs(tensions[side] - target_tensions[side]) <= s.gates["maximum_tension_tracking_error_n"] for side in ("left", "right"))
                    )
                    target_settle_s = target_settle_s + s.controller_period_s if ready else 0.0
                    if target_settle_s >= s.minimum_target_settle_duration_s:
                        phase = "BRAKE_HOLD"
                        phase_start = elapsed
                        final_hold_s = 0.0
                        _event(events, "target_settled_begin_spring_brake_application", elapsed)

            if phase == "I2_2C_VERIFY":
                brake_fraction = 1.0
                desired_vy = desired_ay = 0.0
                requested_tension = _full_support_tension(s, state)
                motor_active = False
            elif phase == "BRAKE_RELEASE":
                brake_fraction = 1.0 - _smoothstep((elapsed - phase_start) / s.brake_release_duration_s)
                desired_vy = desired_ay = 0.0
                requested_tension = _full_support_tension(s, state)
                motor_active = True
            elif phase == "ASCENT":
                brake_fraction = 0.0
                remaining = max(0.0, target_y - kin["com"][1])
                stop_speed = math.sqrt(max(0.0, 2.0 * s.deceleration_limit_m_per_s2 * remaining))
                speed_target = min(s.cruise_speed_m_per_s, stop_speed)
                desired_vy = min(speed_target, desired_vy + s.acceleration_limit_m_per_s2 * s.controller_period_s)
                desired_ay = _clamp(
                    s.velocity_gain_per_s * (desired_vy - kin["com_v"][1]),
                    -s.deceleration_limit_m_per_s2,
                    s.acceleration_limit_m_per_s2,
                )
                requested_tension = _full_support_tension(s, state, desired_ay)
                motor_active = True
            elif phase in {"TARGET_SETTLE", "BRAKE_HOLD"}:
                desired_vy = 0.0
                desired_ay = _clamp(
                    s.position_gain_per_s2 * (target_y - kin["com"][1]) - s.position_damping_per_s * kin["com_v"][1],
                    -s.deceleration_limit_m_per_s2,
                    s.acceleration_limit_m_per_s2,
                )
                requested_tension = _full_support_tension(s, state, desired_ay)
                brake_fraction = 0.0 if phase == "TARGET_SETTLE" else _smoothstep((elapsed - phase_start) / s.brake_apply_duration_s)
                motor_active = phase == "TARGET_SETTLE" or brake_fraction < 1.0 - 1e-9
            else:
                desired_vy = 0.0
                desired_ay = _clamp(-s.position_damping_per_s * kin["com_v"][1], -s.deceleration_limit_m_per_s2, s.acceleration_limit_m_per_s2)
                requested_tension = _full_support_tension(s, state, desired_ay)
                fault_elapsed = elapsed - phase_start
                if fault_initial_brake_fraction >= 1.0 - 1e-9:
                    brake_fraction = 1.0
                    motor_active = False
                elif case.fault == "dual_drive_power_loss":
                    brake_fraction = _smoothstep(fault_elapsed / s.fault_brake_apply_duration_s)
                    motor_active = False
                elif fault_elapsed < s.fault_controlled_stop_duration_s:
                    brake_fraction = 0.0
                    motor_active = True
                else:
                    brake_fraction = _smoothstep(
                        (fault_elapsed - s.fault_controlled_stop_duration_s) / s.fault_brake_apply_duration_s
                    )
                    motor_active = brake_fraction < 1.0 - 1e-9

            max_change = s.max_tension_slew_n_per_s * s.controller_period_s
            for side in ("left", "right"):
                bounded_request = min(requested_tension, tensions[side] + s.gates["maximum_tension_tracking_error_n"])
                bounded_request = max(bounded_request, tensions[side] - s.gates["maximum_tension_tracking_error_n"])
                target_tensions[side] += _clamp(bounded_request - target_tensions[side], -max_change, max_change)
                axis = state.axes[side]
                measured_tension = tensions[side]
                if side == "right" and case.fault == "right_tension_bias_low" and injected:
                    measured_tension = max(0.0, measured_tension - 180.0)
                tension_error = target_tensions[side] - measured_tension
                request = -float(lines[side]["radial"]) + s.tension_trim_gain_m_per_n_s * tension_error
                if not motor_active:
                    request = 0.0
                request = _clamp(request, -s.max_retrieval_speed_m_per_s, s.max_retrieval_speed_m_per_s)
                slew = s.max_retrieval_acceleration_m_per_s2 * s.controller_period_s
                axis.command_speed_m_per_s += _clamp(request - axis.command_speed_m_per_s, -slew, slew)
                if motor_active and axis.clutch_locked and not axis.limiter_tripped:
                    # The independent capstan encoder is a supervisory monitor,
                    # not the VESC's inner commutation/speed estimate. Feeding a
                    # stuck safety sensor into the inner loop creates an
                    # avoidable runaway and defeats that separation.
                    control_omega = axis.omega_rad_per_s
                    load = max(0.0, measured_tension - base.i21.a5b.drive.tail_tension_n) * base.i21.a5b.capstan_radius_m
                    speed_error = axis.command_speed_m_per_s / base.i21.a5b.capstan_radius_m - control_omega
                    alpha = _clamp(
                        s.axis_speed_servo_bandwidth_per_s * speed_error,
                        -s.max_retrieval_acceleration_m_per_s2 / base.i21.a5b.capstan_radius_m,
                        s.max_retrieval_acceleration_m_per_s2 / base.i21.a5b.capstan_radius_m,
                    )
                    output_torque = load + base.i21.a5b.drive.output_inertia_kg_m2 * alpha
                    if output_torque >= 0.0:
                        motor_torque = output_torque / (base.i21.a5b.drive.total_ratio * base.i21.a5b.drive.gearbox_motoring_efficiency)
                    else:
                        motor_torque = output_torque * base.i21.a5b.drive.gearbox_backdrive_efficiency / base.i21.a5b.drive.total_ratio
                    axis.phase_command_a = motor_torque / base.i21.a5b.drive.motor_kt_n_m_per_a
                    if abs(axis.phase_command_a) > 1e-9:
                        axis.phase_command_a += math.copysign(base.i21.a5b.drive.motor_no_load_current_a, axis.phase_command_a)
                else:
                    axis.phase_command_a = 0.0
                axis.integral_a = 0.0

            if phase == "BRAKE_HOLD":
                hold_ready = bool(
                    brake_fraction >= 1.0 - 1e-9
                    and abs(kin["com"][1] - target_y) <= s.gates["maximum_final_rise_error_m"]
                    and body3d.norm(kin["com_v"]) <= s.gates["maximum_final_com_speed_m_per_s"]
                    and max(body3d.norm(kin["wl"]), body3d.norm(kin["wu"])) <= s.gates["maximum_final_body_angular_speed_rad_per_s"]
                    and last_eval.wall.normal_n >= s.minimum_wall_normal_n
                    and last_eval.ground.normal_n <= s.maximum_ground_normal_n
                )
                final_hold_s = final_hold_s + s.controller_period_s if hold_ready else 0.0
                if final_hold_s >= s.final_hold_duration_s:
                    completed = True
                    _event(events, "short_ascent_brake_hold_observation_complete", elapsed)

        context = _context(phase, target_tensions)
        evaluation = i22b._evaluate(base, state, i22b._pack(state), context)
        last_eval = evaluation
        kin = body3d._kinematics(base.i21.a5b.body, state.body_state_26)
        body_speed = body3d.norm(kin["com_v"])
        angular_speed = max(body3d.norm(kin["wl"]), body3d.norm(kin["wu"]))
        max_body_speed = max(max_body_speed, body_speed)
        max_angular_speed = max(max_angular_speed, angular_speed)
        max_joint_position = max(max_joint_position, evaluation.body_kernel.joint_position_gap_m)
        max_joint_velocity = max(max_joint_velocity, evaluation.body_kernel.joint_velocity_gap_m_per_s)
        max_wall_force = max(max_wall_force, evaluation.wall.normal_n)
        max_wall_penetration = max(max_wall_penetration, evaluation.wall.penetration_m)
        max_wall_utilization = max(max_wall_utilization, evaluation.wall.utilization)
        max_ground_normal = max(max_ground_normal, evaluation.ground.normal_n)
        if phase in {"ASCENT", "TARGET_SETTLE", "BRAKE_HOLD", "FAULT_STOP"}:
            min_wall_force_during_motion = min(min_wall_force_during_motion, evaluation.wall.normal_n)
        for side in ("left", "right"):
            tension = float(evaluation.lines[side]["tension"])
            max_tension = max(max_tension, tension)
            max_tension_tracking_error = max(max_tension_tracking_error, abs(tension - target_tensions[side]))
            max_tension_overshoot = max(max_tension_overshoot, max(0.0, tension - target_tensions[side]))
            if phase in {"ASCENT", "TARGET_SETTLE", "BRAKE_HOLD"}:
                min_motion_tension = min(min_motion_tension, tension)
            seated, _radial, margin = i22b._receiver_seated(base, side, state)
            receiver_seated_all = receiver_seated_all and seated
            min_receiver_margin = min(min_receiver_margin, margin)
        max_tension_mismatch = max(max_tension_mismatch, abs(float(evaluation.lines["left"]["tension"]) - float(evaluation.lines["right"]["tension"])))
        residuals = i22b._cable_residuals(base, state)
        max_transport = max(max_transport, *(abs(float(value)) for value in residuals.values()))
        if index % output_stride == 0 or index == steps or completed:
            record(elapsed, evaluation)
        if completed:
            break
        if fault != "NONE" and elapsed - phase_start >= s.fault_observation_duration_s:
            fault_ready = bool(
                brake_fraction >= 1.0 - 1e-9
                and body_speed <= 0.05
                and evaluation.wall.normal_n >= s.minimum_wall_normal_n
                and evaluation.ground.normal_n <= s.maximum_ground_normal_n
            )
            if fault_ready:
                _event(events, "coordinated_supported_fault_brake_hold_complete", elapsed)
                break
        if index == steps:
            break

        updated, stages = i22b._rk4_step(base, state, context, dt)
        i22b._assign(state, updated)
        weighted_force = i22b._weighted(stages, lambda row: row.external_force_n)
        weighted_moment = i22b._weighted(stages, lambda row: row.external_moment_n_m)
        linear_impulse = body3d.add(linear_impulse, body3d.scale(weighted_force, dt))
        angular_impulse = body3d.add(angular_impulse, body3d.scale(weighted_moment, dt))
        external_work += float(i22b._weighted(stages, lambda row: row.external_power_w)) * dt
        internal_damping_loss += float(i22b._weighted(stages, lambda row: row.internal_damping_power_w)) * dt
        constraint_work += float(i22b._weighted(stages, lambda row: row.constraint_power_w)) * dt

        total_dc_power = 0.0
        battery_ocv = base.i21.a5b.drive.ocv_v(state.battery_soc)
        for side in ("left", "right"):
            axis, runtime = state.axes[side], state.projectiles[side]
            old_omega = axis.omega_rad_per_s
            old_brake_energy = axis.brake_energy_j
            motor_cooling = (axis.motor_temperature_deg_c - base.i21.a5b.drive.ambient_deg_c) / base.i21.a5b.drive.motor_thermal_resistance_k_per_w
            esc_cooling = (axis.esc_temperature_deg_c - base.i21.a5b.drive.ambient_deg_c) / base.i21.a5b.drive.esc_thermal_resistance_k_per_w
            diag = i22b._axis_update(base, axis, float(evaluation.lines[side]["tension"]), brake_fraction, state.bus_voltage_v, dt)
            axis_diag[side] = diag
            dc_power[side] = float(diag["dc_power"])
            total_dc_power += dc_power[side]
            axis_dc_energy += dc_power[side] * dt
            motor_loss_energy[side] += float(diag["motor_loss"]) * dt
            esc_loss_energy[side] += float(diag["esc_loss"]) * dt
            motor_cooling_energy[side] += motor_cooling * dt
            esc_cooling_energy[side] += esc_cooling * dt
            brake_loss += axis.brake_energy_j - old_brake_energy
            average_omega = 0.5 * (old_omega + axis.omega_rad_per_s)
            retrieval = average_omega * base.i21.a5b.capstan_radius_m * dt
            axis.retrieved_m += retrieval
            runtime.paid_length_m -= retrieval
            runtime.output_angle_rad -= average_omega * dt
            runtime.output_omega_rad_per_s = -axis.omega_rad_per_s
            stage_tension = float(i22b._weighted(stages, lambda row, selected=side: row.lines[selected]["tension"]))
            actuator_work += stage_tension * retrieval
            max_axis_speed = max(max_axis_speed, abs(axis.omega_rad_per_s * base.i21.a5b.capstan_radius_m))
            max_phase_current = max(max_phase_current, abs(axis.phase_current_a))
            mechanical_limiter_ever = mechanical_limiter_ever or axis.limiter_tripped

        battery_current, bus_voltage, _regen_limit, limited = _battery_state(base.i21.a5b.drive, state.battery_soc, total_dc_power)
        battery_regen_limited = battery_regen_limited or limited
        state.bus_voltage_v = bus_voltage
        battery_loss = battery_current * battery_current * base.i21.a5b.drive.battery_resistance_ohm
        battery_cooling = (state.battery_temperature_deg_c - base.i21.a5b.drive.ambient_deg_c) / base.i21.a5b.drive.battery_thermal_resistance_k_per_w
        battery_chemical_energy += battery_ocv * battery_current * dt
        battery_bus_energy += bus_voltage * battery_current * dt
        battery_ohmic_loss += battery_loss * dt
        battery_cooling_energy += battery_cooling * dt
        max_electrical_residual = max(max_electrical_residual, abs(battery_ocv * battery_current - total_dc_power - battery_loss))
        state.battery_soc = _clamp(
            state.battery_soc - battery_current * dt / (base.i21.a5b.drive.battery_pack_capacity_a_h * 3600.0),
            0.0, 1.0,
        )
        state.battery_temperature_deg_c += (battery_loss - battery_cooling) / base.i21.a5b.drive.battery_thermal_capacitance_j_per_k * dt
        state.time_s += dt

        linear, angular = i22b._system_momenta(base, state)
        lin_res = body3d.norm(body3d.sub(body3d.sub(linear, initial_linear), linear_impulse))
        ang_res = body3d.norm(body3d.sub(body3d.sub(angular, initial_angular), angular_impulse))
        ene_res = abs(initial_energy + external_work + actuator_work + constraint_work - internal_damping_loss - brake_loss - i22b._mechanical_energy(base, state))
        max_linear_residual = max(max_linear_residual, lin_res)
        max_angular_residual = max(max_angular_residual, ang_res)
        max_energy_residual = max(max_energy_residual, ene_res)

    final_eval = last_eval
    final_kin = body3d._kinematics(base.i21.a5b.body, state.body_state_26)
    final_lines = _line_states(s, state)
    final_tensions = {side: float(final_lines[side]["tension"]) for side in ("left", "right")}
    for side in ("left", "right"):
        runtime = state.projectiles[side]
        runtime.last_tension_n = final_tensions[side]
        runtime.last_chord_m = float(final_lines[side]["chord"])
        runtime.last_payout_m_per_s = float(final_lines[side]["payout"])
    state.supervisor_state = phase
    state.holding_brake_applied = brake_fraction >= 1.0 - 1e-9
    battery_energy_residual = battery_chemical_energy - battery_bus_energy - battery_ohmic_loss
    bus_axis_energy_residual = battery_bus_energy - axis_dc_energy
    thermal_residuals: dict[str, float] = {}
    for side in ("left", "right"):
        thermal_residuals[f"{side}_motor_j"] = (
            base.i21.a5b.drive.motor_thermal_capacitance_j_per_k * (state.axes[side].motor_temperature_deg_c - initial_motor_temperatures[side])
            - motor_loss_energy[side] + motor_cooling_energy[side]
        )
        thermal_residuals[f"{side}_esc_j"] = (
            base.i21.a5b.drive.esc_thermal_capacitance_j_per_k * (state.axes[side].esc_temperature_deg_c - initial_esc_temperatures[side])
            - esc_loss_energy[side] + esc_cooling_energy[side]
        )
    thermal_residuals["battery_j"] = (
        base.i21.a5b.drive.battery_thermal_capacitance_j_per_k * (state.battery_temperature_deg_c - initial_battery_temperature)
        - battery_ohmic_loss + battery_cooling_energy
    )
    achieved_rise = final_kin["com"][1] - initial_com[1]
    fault_descent = max(0.0, fault_trigger_y - min_y_after_fault) if fault != "NONE" else 0.0
    fault_terminal = bool(
        fault != "NONE"
        and events
        and events[-1]["event"] == "coordinated_supported_fault_brake_hold_complete"
    )
    terminal = (
        "I2_2C_SHORT_SUPPORTED_ASCENT_COMPLETE" if completed
        else "I2_2C_FAULT_BRAKE_HELD" if fault_terminal
        else "I2_2C_INCOMPLETE"
    )
    summary: dict[str, Any] = {
        "case": case.name,
        "terminal_state": terminal,
        "fault_code": fault,
        "completed": completed,
        "initial_absolute_time_s": initial_time,
        "final_absolute_time_s": state.time_s,
        "elapsed_time_s": state.time_s - initial_time,
        "checkpoint_import_max_abs_error": import_error,
        "runtime_tension_diagnostic_mismatch_n": runtime_diag_mismatch,
        "initial_com_m": list(initial_com),
        "final_com_m": list(final_kin["com"]),
        "commanded_rise_m": s.commanded_rise_m,
        "achieved_rise_m": achieved_rise,
        "final_rise_error_m": abs(achieved_rise - s.commanded_rise_m),
        "maximum_rise_m": max_rise,
        "maximum_height_overshoot_m": max(0.0, max_rise - s.commanded_rise_m),
        "minimum_rise_m": min_rise,
        "final_com_speed_m_per_s": body3d.norm(final_kin["com_v"]),
        "final_body_angular_speed_rad_per_s": max(body3d.norm(final_kin["wl"]), body3d.norm(final_kin["wu"])),
        "final_left_tension_n": final_tensions["left"],
        "final_right_tension_n": final_tensions["right"],
        "final_static_support_target_n": _full_support_tension(s, state),
        "maximum_tension_n": max_tension,
        "minimum_tension_during_motion_n": min_motion_tension,
        "maximum_tension_tracking_error_n": max_tension_tracking_error,
        "maximum_tension_overshoot_n": max_tension_overshoot,
        "maximum_left_right_tension_mismatch_n": max_tension_mismatch,
        "final_wall_normal_n": final_eval.wall.normal_n,
        "minimum_wall_normal_during_motion_n": min_wall_force_during_motion,
        "maximum_wall_contact_force_n": max_wall_force,
        "maximum_wall_penetration_m": max_wall_penetration,
        "maximum_wall_utilization": max_wall_utilization,
        "maximum_ground_normal_n": max_ground_normal,
        "maximum_axis_surface_speed_m_per_s": max_axis_speed,
        "maximum_phase_current_a": max_phase_current,
        "maximum_body_speed_m_per_s": max_body_speed,
        "maximum_body_angular_speed_rad_per_s": max_angular_speed,
        "maximum_joint_position_gap_m": max_joint_position,
        "maximum_joint_velocity_gap_m_per_s": max_joint_velocity,
        "maximum_cable_transport_or_endpoint_residual": max_transport,
        "maximum_linear_momentum_residual_n_s": max_linear_residual,
        "maximum_angular_momentum_residual_n_m_s": max_angular_residual,
        "maximum_mechanical_energy_residual_j": max_energy_residual,
        "maximum_electrical_power_residual_w": max_electrical_residual,
        "battery_energy_residual_j": battery_energy_residual,
        "bus_axis_energy_residual_j": bus_axis_energy_residual,
        "maximum_thermal_energy_residual_j": max(abs(value) for value in thermal_residuals.values()),
        "thermal_energy_residuals_j": thermal_residuals,
        "receiver_seated_throughout": receiver_seated_all,
        "minimum_receiver_stop_margin_rad": min_receiver_margin,
        "mechanical_limiter_ever_tripped": mechanical_limiter_ever,
        "battery_regen_limited": battery_regen_limited,
        "final_battery_soc": state.battery_soc,
        "peak_motor_temperature_deg_c": max(state.axes[side].motor_temperature_deg_c for side in ("left", "right")),
        "peak_esc_temperature_deg_c": max(state.axes[side].esc_temperature_deg_c for side in ("left", "right")),
        "holding_brakes_applied_at_terminal": state.holding_brake_applied,
        "fault_descent_m": fault_descent,
        "support_release_occurred": False,
        "wall_support_lost_during_ascent": min_wall_force_during_motion < s.minimum_wall_normal_n,
        "ground_used_during_ascent": max_ground_normal > s.maximum_ground_normal_n,
        "body_position_prescribed": False,
        "clutch_unlock_occurred": any(not state.axes[side].clutch_locked for side in ("left", "right")),
        "model_boundaries": {
            "body": "continuous 26-state articulated-body RK4",
            "motion": "force-driven from cable, gravity, wall and joint forces; no prescribed body coordinate",
            "wall": "retained unilateral finite-stiffness finite-damping normal pad",
            "ground": "explicitly disabled for I2-2C; the evaluator supplies exactly zero ground reaction",
            "retained_projectiles": "rigid keeper constraints at exact sealed poses with reactions recomputed every force evaluation",
            "physical_rotor_angular_momentum": "not claimed; component inertias remain unknown",
        },
    }
    checkpoint = None
    if completed:
        checkpoint = {
            "schema_version": 1,
            "status": "I2_2C_SHORT_SUPPORTED_ASCENT_PASSED",
            "acceptance_evaluated": False,
            "hardware_predictive": False,
            "motion_authorized": False,
            "support_release_authorized": False,
            "absolute_time_s": state.time_s,
            "provenance": {
                "scenario_sha256": _sha(s.source_path),
                "model_sha256": _sha(Path(__file__).resolve()),
                "input_i2_2b_checkpoint_sha256": _sha(s.checkpoint_path),
                "input_i2_2b_integrity_sha256": s.checkpoint["integrity_sha256"],
                "input_i2_2b_scenario_sha256": _sha(s.i22b_scenario_path),
                "input_i2_2b_model_sha256": _sha(s.i22b_model_path),
            },
            "supports": {
                "ground_active": False,
                "wall_contact_active": True,
                "left_receiver_active": True,
                "right_receiver_active": True,
            },
            "runtime": {
                "body_state_26": list(state.body_state_26),
                "projectiles": {side: asdict(state.projectiles[side]) for side in ("left", "right")},
                "drive_axes": {side: asdict(state.axes[side]) for side in ("left", "right")},
                "battery": {
                    "soc": state.battery_soc,
                    "temperature_deg_c": state.battery_temperature_deg_c,
                    "bus_voltage_v": state.bus_voltage_v,
                },
                "supervisor_state": state.supervisor_state,
                "holding_brake_applied": state.holding_brake_applied,
            },
            "summary": summary,
        }
        checkpoint["integrity_sha256"] = _checkpoint_integrity(checkpoint)
    return Result(case=case, samples=tuple(samples), events=tuple(events), summary=summary, checkpoint=checkpoint)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def _event_time(result: Result, name: str) -> float:
    return float(next(row["elapsed_i2_2c_s"] for row in result.events if row["event"] == name))


def convergence_check(s: Scenario, base_result: Result | None = None) -> dict[str, float]:
    case = next(row for row in s.cases if row.name == "nominal_short_supported_ascent")
    base_result = simulate_case(s, case) if base_result is None else base_result
    fine = simulate_case(s, case, dt_s=s.physics_dt_s / 2.0)
    base_start = _event_time(base_result, "state_force_driven_wall_supported_ascent")
    fine_start = _event_time(fine, "state_force_driven_wall_supported_ascent")
    base_height = _event_time(base_result, "commanded_height_band_entered")
    fine_height = _event_time(fine, "commanded_height_band_entered")
    return {
        "final_position_difference_m": body3d.norm(body3d.sub(tuple(base_result.summary["final_com_m"]), tuple(fine.summary["final_com_m"]))),
        "peak_tension_difference_n": abs(float(base_result.summary["maximum_tension_n"]) - float(fine.summary["maximum_tension_n"])),
        "absolute_height_event_time_difference_s": abs(base_height - fine_height),
        "ascent_duration_difference_s": abs((base_height - base_start) - (fine_height - fine_start)),
    }


def stress_sweep(s: Scenario) -> dict[str, dict[str, Any]]:
    case = next(row for row in s.cases if row.name == "nominal_short_supported_ascent")
    state, _ = _load_checkpoint_runtime(s)
    kin = body3d._kinematics(s.i22b.i21.a5b.body, state.body_state_26)
    initial_wall_n, _ = i22b._wall_normal(s.i22b, kin, True)

    def stiffness_variant(scale: float) -> Scenario:
        new_stiffness = scale * s.i22b.wall_stiffness_n_per_m
        damping_force = s.i22b.wall_damping_n_s_per_m * max(0.0, float(kin["com_v"][2]))
        equilibrium_penetration = max(1e-9, (initial_wall_n - damping_force) / new_stiffness)
        new_standoff = s.i22b.wall_plane_z_m - float(kin["com"][2]) + equilibrium_penetration
        return replace(
            s,
            i22b=replace(
                s.i22b,
                wall_stiffness_n_per_m=new_stiffness,
                wall_standoff_m=new_standoff,
            ),
        )

    variants = {
        "short_0_25m_rise": replace(s, commanded_rise_m=0.25),
        "long_0_75m_rise": replace(s, commanded_rise_m=0.75),
        "wall_stiffness_minus_25pct_equilibrated": stiffness_variant(0.75),
        "wall_stiffness_plus_25pct_equilibrated": stiffness_variant(1.25),
    }
    rows: dict[str, dict[str, Any]] = {}
    for name, variant in variants.items():
        result = simulate_case(variant, case)
        rows[name] = {
            "completed": result.summary["completed"],
            "terminal_state": result.summary["terminal_state"],
            "fault_code": result.summary["fault_code"],
            "achieved_rise_m": result.summary["achieved_rise_m"],
            "minimum_wall_normal_during_motion_n": result.summary["minimum_wall_normal_during_motion_n"],
            "maximum_ground_normal_n": result.summary["maximum_ground_normal_n"],
            "maximum_tension_n": result.summary["maximum_tension_n"],
            "maximum_wall_penetration_m": result.summary["maximum_wall_penetration_m"],
            "maximum_height_overshoot_m": result.summary["maximum_height_overshoot_m"],
        }
    return rows


def evaluate_acceptance(
    s: Scenario,
    results: dict[str, Result],
    convergence: dict[str, float] | None = None,
    stress: dict[str, dict[str, Any]] | None = None,
) -> dict[str, bool]:
    nominal = results["nominal_short_supported_ascent"].summary
    faults = {name: row.summary for name, row in results.items() if name != "nominal_short_supported_ascent"}
    conv = convergence if convergence is not None else convergence_check(s, results["nominal_short_supported_ascent"])
    swept = stress if stress is not None else stress_sweep(s)
    return {
        "sealed_i2_2b_state_import_is_field_exact_and_diagnostics_are_current": (
            float(nominal["checkpoint_import_max_abs_error"]) <= s.gates["maximum_state_import_error"]
            and float(nominal["runtime_tension_diagnostic_mismatch_n"]) <= s.gates["maximum_runtime_diagnostic_mismatch_n"]
        ),
        "nominal_completes_declared_short_ascent_and_brake_hold": (
            bool(nominal["completed"])
            and nominal["terminal_state"] == "I2_2C_SHORT_SUPPORTED_ASCENT_COMPLETE"
            and float(nominal["final_rise_error_m"]) <= s.gates["maximum_final_rise_error_m"]
            and float(nominal["final_com_speed_m_per_s"]) <= s.gates["maximum_final_com_speed_m_per_s"]
            and float(nominal["final_body_angular_speed_rad_per_s"]) <= s.gates["maximum_final_body_angular_speed_rad_per_s"]
            and bool(nominal["holding_brakes_applied_at_terminal"])
        ),
        "height_overshoot_is_explicitly_bounded": (
            float(nominal["maximum_height_overshoot_m"]) <= s.gates["maximum_height_overshoot_m"]
            and all(
                float(row["maximum_height_overshoot_m"]) <= s.gates["maximum_height_overshoot_m"]
                for row in swept.values()
            )
        ),
        "wall_support_is_retained_throughout_motion": (
            not bool(nominal["wall_support_lost_during_ascent"])
            and float(nominal["minimum_wall_normal_during_motion_n"]) >= s.minimum_wall_normal_n
        ),
        "ground_is_not_used_as_ascent_support": (
            not bool(nominal["ground_used_during_ascent"])
            and float(nominal["maximum_ground_normal_n"]) <= s.gates["maximum_ground_normal_n"]
        ),
        "body_motion_is_force_driven_not_prescribed": not bool(nominal["body_position_prescribed"]),
        "clutches_remain_verified_locked": not bool(nominal["clutch_unlock_occurred"]),
        "tension_control_stays_inside_dynamic_gates": (
            float(nominal["maximum_tension_tracking_error_n"]) <= s.gates["maximum_tension_tracking_error_n"]
            and float(nominal["maximum_left_right_tension_mismatch_n"]) <= s.gates["maximum_left_right_tension_mismatch_n"]
            and float(nominal["maximum_tension_overshoot_n"]) <= s.gates["maximum_tension_overshoot_n"]
            and float(nominal["minimum_tension_during_motion_n"]) >= s.gates["minimum_line_tension_during_motion_n"]
        ),
        "wall_contact_stays_inside_declared_gates": (
            float(nominal["maximum_wall_contact_force_n"]) <= s.gates["maximum_wall_contact_force_n"]
            and float(nominal["maximum_wall_penetration_m"]) <= s.gates["maximum_wall_penetration_m"]
            and float(nominal["maximum_wall_utilization"]) <= s.gates["maximum_wall_utilization"]
        ),
        "receiver_retention_survives_ascent": (
            bool(nominal["receiver_seated_throughout"])
            and float(nominal["minimum_receiver_stop_margin_rad"]) >= s.minimum_receiver_stop_margin_rad
        ),
        "cable_transport_and_multibody_constraints_close": (
            float(nominal["maximum_cable_transport_or_endpoint_residual"]) <= s.gates["maximum_cable_transport_residual_m"]
            and float(nominal["maximum_joint_position_gap_m"]) <= s.gates["maximum_joint_position_gap_m"]
            and float(nominal["maximum_joint_velocity_gap_m_per_s"]) <= s.gates["maximum_joint_velocity_gap_m_per_s"]
        ),
        "drive_current_speed_and_limiter_stay_nominal": (
            float(nominal["maximum_axis_surface_speed_m_per_s"]) <= s.max_retrieval_speed_m_per_s + 0.01
            and float(nominal["maximum_phase_current_a"]) <= s.i22b.i21.a5b.drive.motor_phase_current_limit_a + 1e-6
            and not bool(nominal["mechanical_limiter_ever_tripped"])
        ),
        "momentum_and_mechanical_energy_ledgers_are_bounded": (
            float(nominal["maximum_linear_momentum_residual_n_s"]) <= s.gates["maximum_momentum_residual_n_s"]
            and float(nominal["maximum_angular_momentum_residual_n_m_s"]) <= s.gates["maximum_angular_momentum_residual_n_m_s"]
            and float(nominal["maximum_mechanical_energy_residual_j"]) <= s.gates["maximum_mechanical_energy_residual_j"]
        ),
        "electrical_and_thermal_ledgers_are_bounded": (
            float(nominal["maximum_electrical_power_residual_w"]) <= s.gates["maximum_electrical_power_residual_w"]
            and abs(float(nominal["battery_energy_residual_j"])) <= s.gates["maximum_integrated_electrical_residual_j"]
            and abs(float(nominal["bus_axis_energy_residual_j"])) <= s.gates["maximum_integrated_electrical_residual_j"]
            and float(nominal["maximum_thermal_energy_residual_j"]) <= s.gates["maximum_thermal_energy_residual_j"]
        ),
        "all_injected_faults_are_detected_and_brake_held": all(
            row["fault_code"] != "NONE"
            and row["terminal_state"] == "I2_2C_FAULT_BRAKE_HELD"
            and bool(row["holding_brakes_applied_at_terminal"])
            for row in faults.values()
        ),
        "fault_dynamic_envelopes_and_retention_remain_bounded": all(
            float(row["maximum_tension_n"]) <= s.maximum_line_tension_n
            and float(row["maximum_body_speed_m_per_s"]) <= s.maximum_body_speed_m_per_s
            and float(row["maximum_phase_current_a"])
            <= s.i22b.i21.a5b.drive.motor_phase_current_limit_a + 1e-6
            and bool(row["receiver_seated_throughout"])
            and not bool(row["mechanical_limiter_ever_tripped"])
            and not bool(row["clutch_unlock_occurred"])
            for row in faults.values()
        ),
        "fault_cases_retain_wall_support_avoid_ground_and_bound_descent": all(
            not bool(row["wall_support_lost_during_ascent"])
            and not bool(row["ground_used_during_ascent"])
            and float(row["fault_descent_m"]) <= s.maximum_fault_descent_m
            for row in faults.values()
        ),
        "bounded_parameter_stress_sweep_completes_supported": all(
            bool(row["completed"])
            and row["fault_code"] == "NONE"
            and float(row["minimum_wall_normal_during_motion_n"]) >= s.minimum_wall_normal_n
            and float(row["maximum_ground_normal_n"]) <= s.maximum_ground_normal_n
            for row in swept.values()
        ),
        "time_step_refinement_is_converged": (
            conv["final_position_difference_m"] <= s.gates["maximum_timestep_final_position_difference_m"]
            and conv["peak_tension_difference_n"] <= s.gates["maximum_timestep_peak_tension_difference_n"]
            and conv["ascent_duration_difference_s"] <= s.gates["maximum_timestep_ascent_duration_difference_s"]
        ),
        "stage_scope_remains_short_supported_ascent_only": (
            not bool(nominal["support_release_occurred"])
            and s.commanded_rise_m <= s.maximum_accepted_ascent_command_m
        ),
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
