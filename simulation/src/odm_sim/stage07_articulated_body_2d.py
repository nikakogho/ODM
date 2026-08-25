"""Stage 7: two-segment planar body with a reduced, body-fixed harness load path."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from .stage06_two_cable_2d import load_stage06_scenario


class Stage07Error(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value = float(item["value"])
        actual = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage07Error(f"invalid measurement {key!r}") from exc
    if actual != unit or not math.isfinite(value):
        raise Stage07Error(f"{key!r} must be finite and use {unit!r}")
    return value


def _v(data: dict[str, Any], key: str, unit: str) -> tuple[float, float]:
    try:
        item = data[key]
        values = tuple(float(value) for value in item["value"])
        actual = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage07Error(f"invalid vector {key!r}") from exc
    if actual != unit or len(values) != 2 or not all(math.isfinite(value) for value in values):
        raise Stage07Error(f"{key!r} must contain two finite values and use {unit!r}")
    return values


@dataclass(frozen=True)
class Case:
    name: str
    mode: str
    target_com_m: tuple[float, float] | None
    initial_com_m: tuple[float, float] | None
    initial_velocity_m_per_s: tuple[float, float] | None
    duration_s: float | None
    pickup_horizontal_shift_m: float
    pickup_vertical_shift_m: float
    right_line_cut_time_s: float | None


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    stage06_scenario_path: Path
    stage06_summary_path: Path
    stage06_reference: dict[str, Any]
    lower_mass_kg: float
    upper_mass_kg: float
    lower_inertia_kg_m2: float
    upper_inertia_kg_m2: float
    lower_to_joint_m: tuple[float, float]
    joint_to_upper_m: tuple[float, float]
    initial_com_m: tuple[float, float]
    initial_velocity_m_per_s: tuple[float, float]
    initial_lower_angle_rad: float
    initial_upper_angle_rad: float
    joint_rest_angle_rad: float
    joint_stiffness_n_m_per_rad: float
    joint_damping_n_m_s_per_rad: float
    joint_limit_rad: float
    joint_limit_stiffness_n_m_per_rad: float
    joint_limit_damping_n_m_s_per_rad: float
    upper_load_fraction: float
    left_upper_attachment_m: tuple[float, float]
    right_upper_attachment_m: tuple[float, float]
    left_lower_attachment_m: tuple[float, float]
    right_lower_attachment_m: tuple[float, float]
    left_anchor_m: tuple[float, float]
    right_anchor_m: tuple[float, float]
    cable_stiffness_n_per_m: float
    cable_damping_n_s_per_m: float
    maximum_reel_speed_m_per_s: float
    maximum_tension_n: float
    initial_hold_time_s: float
    settling_time_s: float
    gravity_m_per_s2: float
    air_drag_each_n_s_per_m: float
    physics_dt_s: float
    output_interval_s: float
    maximum_duration_s: float
    gates: dict[str, float]
    cases: tuple[Case, ...]

    def __post_init__(self) -> None:
        positives = (
            self.lower_mass_kg, self.upper_mass_kg, self.lower_inertia_kg_m2,
            self.upper_inertia_kg_m2, self.cable_stiffness_n_per_m,
            self.maximum_reel_speed_m_per_s, self.maximum_tension_n,
            self.gravity_m_per_s2, self.physics_dt_s, self.output_interval_s,
            self.maximum_duration_s, self.joint_limit_rad,
        )
        nonnegative = (
            self.joint_stiffness_n_m_per_rad, self.joint_damping_n_m_s_per_rad,
            self.joint_limit_stiffness_n_m_per_rad,
            self.joint_limit_damping_n_m_s_per_rad,
            self.cable_damping_n_s_per_m, self.air_drag_each_n_s_per_m,
            self.initial_hold_time_s, self.settling_time_s,
        )
        if not all(math.isfinite(value) for value in positives + nonnegative + tuple(self.gates.values())):
            raise Stage07Error("all Stage 7 scalar inputs must be finite")
        if min(positives) <= 0.0:
            raise Stage07Error("positive masses, inertias and solver steps are required")
        if not 0.0 < self.upper_load_fraction < 1.0:
            raise Stage07Error("upper load fraction must lie strictly between zero and one")
        if min(nonnegative) < 0.0:
            raise Stage07Error("damping, drag, hold times and passive joint terms cannot be negative")
        if self.output_interval_s < self.physics_dt_s:
            raise Stage07Error("output interval cannot be smaller than physics step")

    @property
    def total_mass_kg(self) -> float:
        return self.lower_mass_kg + self.upper_mass_kg


@dataclass(frozen=True)
class CableState:
    enabled: bool
    taut: bool
    endpoint_x_m: float
    endpoint_y_m: float
    geometric_length_m: float
    rest_length_m: float
    rest_rate_m_per_s: float
    extension_m: float
    extension_rate_m_per_s: float
    tension_n: float
    force_x_n: float
    force_y_n: float
    upper_force_x_n: float
    upper_force_y_n: float
    lower_force_x_n: float
    lower_force_y_n: float
    closure_error_n: float
    moment_closure_error_n_m: float
    actuator_power_w: float
    damping_power_w: float


@dataclass(frozen=True)
class CommandPlan:
    feasible: bool
    initial_rest_m: tuple[float, float]
    target_rest_m: tuple[float, float]
    motion_duration_s: float
    reason: str


@dataclass(frozen=True)
class Sample:
    time_s: float
    state: str
    com_x_m: float
    com_y_m: float
    com_vx_m_per_s: float
    com_vy_m_per_s: float
    com_ax_m_per_s2: float
    com_ay_m_per_s2: float
    com_jerk_x_m_per_s3: float
    com_jerk_y_m_per_s3: float
    lower_com_x_m: float
    lower_com_y_m: float
    upper_com_x_m: float
    upper_com_y_m: float
    lower_angle_rad: float
    upper_angle_rad: float
    lower_angular_rate_rad_per_s: float
    upper_angular_rate_rad_per_s: float
    relative_joint_angle_rad: float
    joint_torque_n_m: float
    joint_force_x_n: float
    joint_force_y_n: float
    joint_force_magnitude_n: float
    left_pickup_x_m: float
    left_pickup_y_m: float
    right_pickup_x_m: float
    right_pickup_y_m: float
    left_tension_n: float
    right_tension_n: float
    left_upper_harness_load_n: float
    left_lower_harness_load_n: float
    right_upper_harness_load_n: float
    right_lower_harness_load_n: float
    maximum_harness_wrench_closure_n: float
    maximum_harness_moment_closure_n_m: float
    left_rest_length_m: float
    right_rest_length_m: float
    left_rest_rate_m_per_s: float
    right_rest_rate_m_per_s: float
    angular_momentum_n_m_s: float
    cumulative_external_angular_impulse_n_m_s: float
    angular_momentum_residual_n_m_s: float
    linear_momentum_x_n_s: float
    linear_momentum_y_n_s: float
    cumulative_external_impulse_x_n_s: float
    cumulative_external_impulse_y_n_s: float
    linear_momentum_residual_n_s: float
    kinetic_energy_j: float
    gravitational_potential_j: float
    cable_elastic_energy_j: float
    joint_elastic_energy_j: float
    cumulative_actuator_work_j: float
    cumulative_damping_loss_j: float
    cumulative_cut_release_energy_j: float
    energy_residual_j: float


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[Sample, ...]
    events: tuple[dict[str, float | str], ...]
    summary: dict[str, float | bool | str]


def load_stage07_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("hardware_predictive") is not False:
        raise Stage07Error("Stage 7 requires schema version 1 and hardware_predictive=false")
    if data.get("stage_06_status") != "approved":
        raise Stage07Error("Stage 6 approval is required")
    root = source.parent.parent
    dep = data["dependencies"]
    stage06_path = (root / dep["stage_06_scenario"]).resolve()
    stage06_summary_path = (root / dep["stage_06_summary"]).resolve()
    stage06 = load_stage06_scenario(stage06_path)
    stage06_summary = json.loads(stage06_summary_path.read_text(encoding="utf-8"))
    actual_stage06_hash = hashlib.sha256(stage06_path.read_bytes()).hexdigest()
    if stage06_summary.get("scenario_sha256") != actual_stage06_hash:
        raise Stage07Error("Stage 6 summary is stale relative to its scenario")
    stage06_model_path = root / "src" / "odm_sim" / "stage06_two_cable_2d.py"
    if stage06_summary.get("model_sha256") != hashlib.sha256(stage06_model_path.read_bytes()).hexdigest():
        raise Stage07Error("Stage 6 summary is stale relative to its model source")
    reference = stage06_summary["cases"][dep["stage_06_reduction_case"]]
    body, joint = data["body"], data["lumbar_joint"]
    harness, env = data["reduced_harness"], data["environment_and_solver"]
    cases: list[Case] = []
    for name, row in data["cases"].items():
        target = None if row.get("target_com_m") is None else tuple(float(v) for v in row["target_com_m"])
        initial = None if row.get("initial_com_m") is None else tuple(float(v) for v in row["initial_com_m"])
        velocity = None if row.get("initial_velocity_m_per_s") is None else tuple(float(v) for v in row["initial_velocity_m_per_s"])
        if any(value is not None and (len(value) != 2 or not all(math.isfinite(item) for item in value)) for value in (target, initial, velocity)):
            raise Stage07Error(f"case {name!r} contains an invalid 2D vector")
        scalars = [row.get("duration_s"), row.get("pickup_horizontal_shift_m", 0.0), row.get("pickup_vertical_shift_m", 0.0), row.get("right_line_cut_time_s")]
        if any(value is not None and not math.isfinite(float(value)) for value in scalars):
            raise Stage07Error(f"case {name!r} contains a non-finite scalar")
        mode = str(row["mode"])
        if mode not in {"com_reduction", "harness", "free_fall", "single_left_pendulum"}:
            raise Stage07Error(f"case {name!r} has unsupported mode {mode!r}")
        if row.get("duration_s") is not None and float(row["duration_s"]) <= 0.0:
            raise Stage07Error(f"case {name!r} duration must be positive")
        cases.append(Case(
            name=name, mode=mode, target_com_m=target,
            initial_com_m=initial, initial_velocity_m_per_s=velocity,
            duration_s=None if row.get("duration_s") is None else float(row["duration_s"]),
            pickup_horizontal_shift_m=float(row.get("pickup_horizontal_shift_m", 0.0)),
            pickup_vertical_shift_m=float(row.get("pickup_vertical_shift_m", 0.0)),
            right_line_cut_time_s=None if row.get("right_line_cut_time_s") is None else float(row["right_line_cut_time_s"]),
        ))
    scenario = Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source,
        stage06_scenario_path=stage06_path, stage06_summary_path=stage06_summary_path,
        stage06_reference=reference,
        lower_mass_kg=_m(body, "lower_assembly_mass", "kg"),
        upper_mass_kg=_m(body, "upper_assembly_mass", "kg"),
        lower_inertia_kg_m2=_m(body, "lower_assembly_inertia_about_com", "kg_m2"),
        upper_inertia_kg_m2=_m(body, "upper_assembly_inertia_about_com", "kg_m2"),
        lower_to_joint_m=_v(body, "lower_com_to_lumbar", "m"),
        joint_to_upper_m=_v(body, "lumbar_to_upper_com", "m"),
        initial_com_m=_v(body, "initial_whole_body_com", "m"),
        initial_velocity_m_per_s=_v(body, "initial_whole_body_velocity", "m_per_s"),
        initial_lower_angle_rad=_m(body, "initial_lower_angle", "rad"),
        initial_upper_angle_rad=_m(body, "initial_upper_angle", "rad"),
        joint_rest_angle_rad=_m(joint, "rest_relative_angle", "rad"),
        joint_stiffness_n_m_per_rad=_m(joint, "rotational_stiffness", "N_m_per_rad"),
        joint_damping_n_m_s_per_rad=_m(joint, "rotational_damping", "N_m_s_per_rad"),
        joint_limit_rad=_m(joint, "soft_limit_absolute_angle", "rad"),
        joint_limit_stiffness_n_m_per_rad=_m(joint, "limit_stiffness", "N_m_per_rad"),
        joint_limit_damping_n_m_s_per_rad=_m(joint, "limit_damping", "N_m_s_per_rad"),
        upper_load_fraction=_m(harness, "upper_load_fraction", "ratio"),
        left_upper_attachment_m=_v(harness, "left_upper_attachment_from_upper_com", "m"),
        right_upper_attachment_m=_v(harness, "right_upper_attachment_from_upper_com", "m"),
        left_lower_attachment_m=_v(harness, "left_lower_attachment_from_lower_com", "m"),
        right_lower_attachment_m=_v(harness, "right_lower_attachment_from_lower_com", "m"),
        left_anchor_m=stage06.left_anchor_m, right_anchor_m=stage06.right_anchor_m,
        cable_stiffness_n_per_m=stage06.cable_stiffness_n_per_m,
        cable_damping_n_s_per_m=stage06.cable_damping_n_s_per_m,
        maximum_reel_speed_m_per_s=stage06.maximum_reel_speed_m_per_s,
        maximum_tension_n=stage06.maximum_tension_n,
        initial_hold_time_s=stage06.initial_hold_time_s,
        settling_time_s=stage06.settling_time_s,
        gravity_m_per_s2=_m(env, "gravity", "m_per_s2"),
        air_drag_each_n_s_per_m=_m(env, "linear_air_drag_each_assembly", "N_s_per_m"),
        physics_dt_s=_m(env, "physics_time_step", "s"),
        output_interval_s=_m(env, "output_interval", "s"),
        maximum_duration_s=_m(env, "maximum_duration", "s"),
        gates={key: float(value) for key, value in data["development_gates"].items()},
        cases=tuple(cases),
    )
    if abs(scenario.total_mass_kg - stage06.mass_kg) > 1e-9:
        raise Stage07Error("Stage 7 segment masses must sum to the Stage 6 design mass")
    if not math.isclose(scenario.gravity_m_per_s2, stage06.gravity_m_per_s2, rel_tol=0.0, abs_tol=1e-12):
        raise Stage07Error("Stage 7 and Stage 6 gravity must match")
    return scenario


def _rot(vector: tuple[float, float], angle: float) -> tuple[float, float]:
    c, sn = math.cos(angle), math.sin(angle)
    return c * vector[0] - sn * vector[1], sn * vector[0] + c * vector[1]


def _drot(vector: tuple[float, float], angle: float) -> tuple[float, float]:
    c, sn = math.cos(angle), math.sin(angle)
    return -sn * vector[0] - c * vector[1], c * vector[0] - sn * vector[1]


def _ddrot(vector: tuple[float, float], angle: float) -> tuple[float, float]:
    rotated = _rot(vector, angle)
    return -rotated[0], -rotated[1]


def _add(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return a[0] + b[0], a[1] + b[1]


def _kinematics(s: Scenario, q: tuple[float, ...], qd: tuple[float, ...]) -> dict[str, Any]:
    lower = (q[0], q[1])
    lower_joint = _rot(s.lower_to_joint_m, q[2])
    upper_offset = _rot(s.joint_to_upper_m, q[3])
    joint = _add(lower, lower_joint)
    upper = _add(joint, upper_offset)
    lower_v = (qd[0], qd[1])
    joint_v = _drot(s.lower_to_joint_m, q[2])
    upper_v_rel = _drot(s.joint_to_upper_m, q[3])
    upper_v = (qd[0] + joint_v[0] * qd[2] + upper_v_rel[0] * qd[3], qd[1] + joint_v[1] * qd[2] + upper_v_rel[1] * qd[3])
    total = s.total_mass_kg
    com = ((s.lower_mass_kg * lower[0] + s.upper_mass_kg * upper[0]) / total,
           (s.lower_mass_kg * lower[1] + s.upper_mass_kg * upper[1]) / total)
    com_v = ((s.lower_mass_kg * lower_v[0] + s.upper_mass_kg * upper_v[0]) / total,
             (s.lower_mass_kg * lower_v[1] + s.upper_mass_kg * upper_v[1]) / total)
    return {"lower": lower, "upper": upper, "joint": joint, "lower_v": lower_v, "upper_v": upper_v, "com": com, "com_v": com_v}


def _point_on_lower(q: tuple[float, ...], qd: tuple[float, ...], local: tuple[float, float]) -> tuple[tuple[float, float], tuple[float, float], tuple[tuple[float, ...], tuple[float, ...]]]:
    r, dr = _rot(local, q[2]), _drot(local, q[2])
    p = (q[0] + r[0], q[1] + r[1])
    v = (qd[0] + dr[0] * qd[2], qd[1] + dr[1] * qd[2])
    return p, v, ((1.0, 0.0, dr[0], 0.0), (0.0, 1.0, dr[1], 0.0))


def _point_on_upper(s: Scenario, q: tuple[float, ...], qd: tuple[float, ...], local: tuple[float, float]) -> tuple[tuple[float, float], tuple[float, float], tuple[tuple[float, ...], tuple[float, ...]]]:
    lower_joint, dlower_joint = _rot(s.lower_to_joint_m, q[2]), _drot(s.lower_to_joint_m, q[2])
    upper_vector = _add(s.joint_to_upper_m, local)
    rupper, drupper = _rot(upper_vector, q[3]), _drot(upper_vector, q[3])
    p = (q[0] + lower_joint[0] + rupper[0], q[1] + lower_joint[1] + rupper[1])
    v = (qd[0] + dlower_joint[0] * qd[2] + drupper[0] * qd[3], qd[1] + dlower_joint[1] * qd[2] + drupper[1] * qd[3])
    return p, v, ((1.0, 0.0, dlower_joint[0], drupper[0]), (0.0, 1.0, dlower_joint[1], drupper[1]))


def _com_point(s: Scenario, q: tuple[float, ...], qd: tuple[float, ...]) -> tuple[tuple[float, float], tuple[float, float], tuple[tuple[float, ...], tuple[float, ...]]]:
    total = s.total_mass_kg
    f = s.upper_mass_kg / total
    lower_joint, dlower_joint = _rot(s.lower_to_joint_m, q[2]), _drot(s.lower_to_joint_m, q[2])
    upper_offset, dupper_offset = _rot(s.joint_to_upper_m, q[3]), _drot(s.joint_to_upper_m, q[3])
    p = (q[0] + f * (lower_joint[0] + upper_offset[0]), q[1] + f * (lower_joint[1] + upper_offset[1]))
    v = (qd[0] + f * (dlower_joint[0] * qd[2] + dupper_offset[0] * qd[3]), qd[1] + f * (dlower_joint[1] * qd[2] + dupper_offset[1] * qd[3]))
    return p, v, ((1.0, 0.0, f * dlower_joint[0], f * dupper_offset[0]), (0.0, 1.0, f * dlower_joint[1], f * dupper_offset[1]))


def initial_state(s: Scenario, case: Case) -> tuple[float, ...]:
    com = case.initial_com_m or s.initial_com_m
    velocity = case.initial_velocity_m_per_s or s.initial_velocity_m_per_s
    phi_l, phi_u = s.initial_lower_angle_rad, s.initial_upper_angle_rad
    f = s.upper_mass_kg / s.total_mass_kg
    offset_l = _rot(s.lower_to_joint_m, phi_l)
    offset_u = _rot(s.joint_to_upper_m, phi_u)
    lower_x = com[0] - f * (offset_l[0] + offset_u[0])
    lower_y = com[1] - f * (offset_l[1] + offset_u[1])
    return lower_x, lower_y, phi_l, phi_u, velocity[0], velocity[1], 0.0, 0.0


def _attachment_locals(s: Scenario, case: Case, side: str) -> tuple[tuple[float, float], tuple[float, float]]:
    upper = s.left_upper_attachment_m if side == "left" else s.right_upper_attachment_m
    lower = s.left_lower_attachment_m if side == "left" else s.right_lower_attachment_m
    shift = (case.pickup_horizontal_shift_m, case.pickup_vertical_shift_m)
    return _add(upper, shift), _add(lower, shift)


def _effective_pickup(s: Scenario, case: Case, side: str, q: tuple[float, ...], qd: tuple[float, ...]):
    upper_local, lower_local = _attachment_locals(s, case, side)
    up, uv, uj = _point_on_upper(s, q, qd, upper_local)
    low, lv, lj = _point_on_lower(q, qd, lower_local)
    f = s.upper_load_fraction
    point = (f * up[0] + (1.0 - f) * low[0], f * up[1] + (1.0 - f) * low[1])
    velocity = (f * uv[0] + (1.0 - f) * lv[0], f * uv[1] + (1.0 - f) * lv[1])
    jac = tuple(tuple(f * uj[row][col] + (1.0 - f) * lj[row][col] for col in range(4)) for row in range(2))
    return point, velocity, jac, (up, uj), (low, lj)


def _endpoint(s: Scenario, case: Case, side: str, q: tuple[float, ...], qd: tuple[float, ...]):
    if case.mode in {"com_reduction", "single_left_pendulum"}:
        point, velocity, jac = _com_point(s, q, qd)
        return point, velocity, jac, None, None
    return _effective_pickup(s, case, side, q, qd)


def _static_tensions(s: Scenario, case: Case, q: tuple[float, ...]) -> tuple[float, float] | None:
    zero = (0.0, 0.0, 0.0, 0.0)
    lp = _endpoint(s, case, "left", q, zero)[0]
    rp = _endpoint(s, case, "right", q, zero)[0]
    vectors = []
    for anchor, point in ((s.left_anchor_m, lp), (s.right_anchor_m, rp)):
        dx, dy = anchor[0] - point[0], anchor[1] - point[1]
        length = math.hypot(dx, dy)
        vectors.append((dx / length, dy / length))
    (lx, ly), (rx, ry) = vectors
    determinant = lx * ry - rx * ly
    if abs(determinant) < 1e-12:
        return None
    weight = s.total_mass_kg * s.gravity_m_per_s2
    left, right = -rx * weight / determinant, lx * weight / determinant
    if left <= 0.0 or right <= 0.0:
        return None
    return left, right


def _translated_q(q: tuple[float, ...], dx: float, dy: float) -> tuple[float, ...]:
    return q[0] + dx, q[1] + dy, q[2], q[3]


def command_plan(s: Scenario, case: Case) -> CommandPlan:
    if case.mode == "free_fall":
        return CommandPlan(True, (10.0, 10.0), (10.0, 10.0), 0.0, "both cables disabled")
    y0 = initial_state(s, case)
    q0 = y0[:4]
    if case.mode == "single_left_pendulum":
        point = _com_point(s, q0, y0[4:])[0]
        length = math.hypot(s.left_anchor_m[0] - point[0], s.left_anchor_m[1] - point[1])
        rest = length - s.total_mass_kg * s.gravity_m_per_s2 / s.cable_stiffness_n_per_m
        return CommandPlan(True, (rest, 10.0), (rest, 10.0), 0.0, "single left cable at whole-body COM")
    if case.target_com_m is None:
        return CommandPlan(False, (0.0, 0.0), (0.0, 0.0), 0.0, "target missing")
    current_com = _kinematics(s, q0, y0[4:])["com"]
    q1 = _translated_q(q0, case.target_com_m[0] - current_com[0], case.target_com_m[1] - current_com[1])
    t0, t1 = _static_tensions(s, case, q0), _static_tensions(s, case, q1)
    if t0 is None or t1 is None:
        return CommandPlan(False, (0.0, 0.0), (0.0, 0.0), 0.0, "target outside positive-tension cone")
    rests = []
    target_rests = []
    for side, anchor, tension0, tension1 in (("left", s.left_anchor_m, t0[0], t1[0]), ("right", s.right_anchor_m, t0[1], t1[1])):
        p0 = _endpoint(s, case, side, q0, (0.0,) * 4)[0]
        p1 = _endpoint(s, case, side, q1, (0.0,) * 4)[0]
        l0, l1 = math.hypot(anchor[0] - p0[0], anchor[1] - p0[1]), math.hypot(anchor[0] - p1[0], anchor[1] - p1[1])
        rests.append(l0 - tension0 / s.cable_stiffness_n_per_m)
        target_rests.append(l1 - tension1 / s.cable_stiffness_n_per_m)
    change = max(abs(target_rests[i] - rests[i]) for i in range(2))
    duration = math.pi * change / (2.0 * s.maximum_reel_speed_m_per_s)
    return CommandPlan(True, tuple(rests), tuple(target_rests), duration, "translational-force-balance endpoint lengths; rotational equilibrium is not solved")


def _rest_command(s: Scenario, plan: CommandPlan, time_s: float) -> tuple[tuple[float, float], tuple[float, float], str]:
    if plan.motion_duration_s <= 0.0:
        return plan.initial_rest_m, (0.0, 0.0), "BENCHMARK"
    if time_s < s.initial_hold_time_s:
        return plan.initial_rest_m, (0.0, 0.0), "HOLD_INITIAL"
    elapsed = time_s - s.initial_hold_time_s
    if elapsed >= plan.motion_duration_s:
        return plan.target_rest_m, (0.0, 0.0), "SETTLE_TARGET"
    phase = elapsed / plan.motion_duration_s
    blend = 0.5 - 0.5 * math.cos(math.pi * phase)
    rate = 0.5 * math.pi / plan.motion_duration_s * math.sin(math.pi * phase)
    rest = tuple(plan.initial_rest_m[i] + (plan.target_rest_m[i] - plan.initial_rest_m[i]) * blend for i in range(2))
    rest_rate = tuple((plan.target_rest_m[i] - plan.initial_rest_m[i]) * rate for i in range(2))
    return rest, rest_rate, "REEL_TO_TARGET"


def _cable_state(s: Scenario, case: Case, side: str, q: tuple[float, ...], qd: tuple[float, ...], rest: float, rest_rate: float, enabled: bool) -> tuple[CableState, tuple[float, ...], tuple[float, ...]]:
    anchor = s.left_anchor_m if side == "left" else s.right_anchor_m
    point, velocity, jac, upper_data, lower_data = _endpoint(s, case, side, q, qd)
    dx, dy = anchor[0] - point[0], anchor[1] - point[1]
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    distance_rate = -(ux * velocity[0] + uy * velocity[1])
    extension = length - rest
    extension_rate = distance_rate - rest_rate
    raw = s.cable_stiffness_n_per_m * extension + s.cable_damping_n_s_per_m * extension_rate
    tension = max(0.0, raw) if enabled and extension > 0.0 else 0.0
    fx, fy = tension * ux, tension * uy
    generalized = tuple(jac[0][i] * fx + jac[1][i] * fy for i in range(4))
    if case.mode in {"com_reduction", "single_left_pendulum"}:
        upper_force = (s.upper_mass_kg / s.total_mass_kg * fx, s.upper_mass_kg / s.total_mass_kg * fy)
        lower_force = (s.lower_mass_kg / s.total_mass_kg * fx, s.lower_mass_kg / s.total_mass_kg * fy)
    else:
        upper_force = (s.upper_load_fraction * fx, s.upper_load_fraction * fy)
        lower_force = ((1.0 - s.upper_load_fraction) * fx, (1.0 - s.upper_load_fraction) * fy)
    closure = math.hypot(upper_force[0] + lower_force[0] - fx, upper_force[1] + lower_force[1] - fy)
    moment_closure = 0.0
    if upper_data is not None and lower_data is not None:
        up, low = upper_data[0], lower_data[0]
        split_moment = up[0] * upper_force[1] - up[1] * upper_force[0] + low[0] * lower_force[1] - low[1] * lower_force[0]
        resultant_moment = point[0] * fy - point[1] * fx
        moment_closure = abs(split_moment - resultant_moment)
    state = CableState(
        enabled=enabled, taut=tension > 0.0,
        endpoint_x_m=point[0], endpoint_y_m=point[1], geometric_length_m=length,
        rest_length_m=rest, rest_rate_m_per_s=rest_rate,
        extension_m=max(0.0, extension) if enabled else 0.0,
        extension_rate_m_per_s=extension_rate if tension > 0.0 else 0.0,
        tension_n=tension, force_x_n=fx, force_y_n=fy,
        upper_force_x_n=upper_force[0], upper_force_y_n=upper_force[1],
        lower_force_x_n=lower_force[0], lower_force_y_n=lower_force[1],
        closure_error_n=closure,
        moment_closure_error_n_m=moment_closure,
        actuator_power_w=-tension * rest_rate,
        damping_power_w=s.cable_damping_n_s_per_m * extension_rate * extension_rate if tension > 0.0 else 0.0,
    )
    upper_q = (0.0,) * 4
    lower_q = (0.0,) * 4
    if case.mode not in {"com_reduction", "single_left_pendulum"} and upper_data is not None and lower_data is not None:
        uj, lj = upper_data[1], lower_data[1]
        upper_q = tuple(uj[0][i] * upper_force[0] + uj[1][i] * upper_force[1] for i in range(4))
        lower_q = tuple(lj[0][i] * lower_force[0] + lj[1][i] * lower_force[1] for i in range(4))
        generalized = tuple(upper_q[i] + lower_q[i] for i in range(4))
    return state, generalized, tuple(upper_q[i] + lower_q[i] for i in range(4))


def _mass_matrix(s: Scenario, q: tuple[float, ...]) -> list[list[float]]:
    _, _, jl = _point_on_lower(q, (0.0,) * 4, (0.0, 0.0))
    _, _, ju = _point_on_upper(s, q, (0.0,) * 4, (0.0, 0.0))
    matrix = [[0.0] * 4 for _ in range(4)]
    for mass, jac in ((s.lower_mass_kg, jl), (s.upper_mass_kg, ju)):
        for i in range(4):
            for j in range(4):
                matrix[i][j] += mass * (jac[0][i] * jac[0][j] + jac[1][i] * jac[1][j])
    matrix[2][2] += s.lower_inertia_kg_m2
    matrix[3][3] += s.upper_inertia_kg_m2
    return matrix


def _mat_derivatives(s: Scenario, q: tuple[float, ...]) -> list[list[list[float]]]:
    eps = 1e-6
    derivatives = []
    for axis in range(4):
        if axis < 2:
            derivatives.append([[0.0] * 4 for _ in range(4)])
            continue
        plus, minus = list(q), list(q)
        plus[axis] += eps
        minus[axis] -= eps
        mp, mm = _mass_matrix(s, tuple(plus)), _mass_matrix(s, tuple(minus))
        derivatives.append([[(mp[i][j] - mm[i][j]) / (2.0 * eps) for j in range(4)] for i in range(4)])
    return derivatives


def _solve(matrix: list[list[float]], rhs: list[float]) -> tuple[float, ...]:
    augmented = [row[:] + [rhs[i]] for i, row in enumerate(matrix)]
    n = len(rhs)
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(augmented[row][col]))
        if abs(augmented[pivot][col]) < 1e-12:
            raise Stage07Error("singular articulated-body mass matrix")
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        value = augmented[col][col]
        augmented[col] = [entry / value for entry in augmented[col]]
        for row in range(n):
            if row == col:
                continue
            factor = augmented[row][col]
            augmented[row] = [augmented[row][i] - factor * augmented[col][i] for i in range(n + 1)]
    return tuple(augmented[i][-1] for i in range(n))


def _joint_torque(s: Scenario, q: tuple[float, ...], qd: tuple[float, ...]) -> tuple[float, float]:
    relative = q[3] - q[2] - s.joint_rest_angle_rad
    relative_rate = qd[3] - qd[2]
    torque_upper = -s.joint_stiffness_n_m_per_rad * relative - s.joint_damping_n_m_s_per_rad * relative_rate
    limit_energy = 0.0
    if abs(relative) > s.joint_limit_rad:
        excess = abs(relative) - s.joint_limit_rad
        sign = 1.0 if relative > 0.0 else -1.0
        torque_upper += -sign * s.joint_limit_stiffness_n_m_per_rad * excess - s.joint_limit_damping_n_m_s_per_rad * relative_rate
        limit_energy = 0.5 * s.joint_limit_stiffness_n_m_per_rad * excess * excess
    return torque_upper, limit_energy


def _joint_damping_power(s: Scenario, q: tuple[float, ...], qd: tuple[float, ...]) -> float:
    relative = q[3] - q[2] - s.joint_rest_angle_rad
    relative_rate = qd[3] - qd[2]
    damping = s.joint_damping_n_m_s_per_rad
    if abs(relative) > s.joint_limit_rad:
        damping += s.joint_limit_damping_n_m_s_per_rad
    return damping * relative_rate * relative_rate


def _states(s: Scenario, case: Case, plan: CommandPlan, time_s: float, y: tuple[float, ...]):
    q, qd = y[:4], y[4:]
    rests, rates, state = _rest_command(s, plan, time_s)
    left_enabled = case.mode != "free_fall"
    right_enabled = case.mode not in {"free_fall", "single_left_pendulum"} and not (case.right_line_cut_time_s is not None and time_s >= case.right_line_cut_time_s)
    if not right_enabled and case.right_line_cut_time_s is not None:
        state = "RIGHT_LINE_CUT"
    left, left_q, _ = _cable_state(s, case, "left", q, qd, rests[0], rates[0], left_enabled)
    right, right_q, _ = _cable_state(s, case, "right", q, qd, rests[1], rates[1], right_enabled)
    return left, right, tuple(left_q[i] + right_q[i] for i in range(4)), state


def _derivatives(s: Scenario, case: Case, plan: CommandPlan, time_s: float, y: tuple[float, ...]) -> tuple[float, ...]:
    q, qd = y[:4], y[4:]
    left, right, cable_q, _ = _states(s, case, plan, time_s, y)
    matrix = _mass_matrix(s, q)
    derivatives = _mat_derivatives(s, q)
    mdot = [[sum(derivatives[k][i][j] * qd[k] for k in range(4)) for j in range(4)] for i in range(4)]
    mdot_v = [sum(mdot[i][j] * qd[j] for j in range(4)) for i in range(4)]
    half_gradient = [0.5 * sum(qd[i] * derivatives[k][i][j] * qd[j] for i in range(4) for j in range(4)) for k in range(4)]
    grad_v = [0.0, s.total_mass_kg * s.gravity_m_per_s2,
              s.upper_mass_kg * s.gravity_m_per_s2 * _rot(s.lower_to_joint_m, q[2])[0],
              s.upper_mass_kg * s.gravity_m_per_s2 * _rot(s.joint_to_upper_m, q[3])[0]]
    torque_upper, _ = _joint_torque(s, q, qd)
    generalized = list(cable_q)
    generalized[2] -= torque_upper
    generalized[3] += torque_upper
    kin = _kinematics(s, q, qd)
    for mass, velocity, jac in ((s.lower_mass_kg, kin["lower_v"], _point_on_lower(q, qd, (0.0, 0.0))[2]),
                                (s.upper_mass_kg, kin["upper_v"], _point_on_upper(s, q, qd, (0.0, 0.0))[2])):
        fx, fy = -s.air_drag_each_n_s_per_m * velocity[0], -s.air_drag_each_n_s_per_m * velocity[1]
        for i in range(4):
            generalized[i] += jac[0][i] * fx + jac[1][i] * fy
    rhs = [generalized[i] - grad_v[i] + half_gradient[i] - mdot_v[i] for i in range(4)]
    qdd = _solve(matrix, rhs)
    return qd + qdd


def _rk4_step(s: Scenario, case: Case, plan: CommandPlan, time_s: float, y: tuple[float, ...], dt: float) -> tuple[float, ...]:
    return _rk4_step_with_stages(s, case, plan, time_s, y, dt)[0]


def _rk4_step_with_stages(s: Scenario, case: Case, plan: CommandPlan, time_s: float, y: tuple[float, ...], dt: float) -> tuple[tuple[float, ...], tuple[tuple[float, tuple[float, ...]], ...]]:
    def shifted(base, delta, scale):
        return tuple(a + scale * b for a, b in zip(base, delta))
    k1 = _derivatives(s, case, plan, time_s, y)
    y2 = shifted(y, k1, dt / 2.0)
    k2 = _derivatives(s, case, plan, time_s + dt / 2.0, y2)
    y3 = shifted(y, k2, dt / 2.0)
    k3 = _derivatives(s, case, plan, time_s + dt / 2.0, y3)
    y4 = shifted(y, k3, dt)
    k4 = _derivatives(s, case, plan, time_s + dt, y4)
    updated = tuple(y[i] + dt * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]) / 6.0 for i in range(8))
    return updated, ((time_s, y), (time_s + dt / 2.0, y2), (time_s + dt / 2.0, y3), (time_s + dt, y4))


def _accelerations(s: Scenario, q: tuple[float, ...], qd: tuple[float, ...], qdd: tuple[float, ...]):
    lower_a = (qdd[0], qdd[1])
    lr, ldr, lddr = _rot(s.lower_to_joint_m, q[2]), _drot(s.lower_to_joint_m, q[2]), _ddrot(s.lower_to_joint_m, q[2])
    ur, udr, uddr = _rot(s.joint_to_upper_m, q[3]), _drot(s.joint_to_upper_m, q[3]), _ddrot(s.joint_to_upper_m, q[3])
    upper_a = (qdd[0] + ldr[0] * qdd[2] + lddr[0] * qd[2] ** 2 + udr[0] * qdd[3] + uddr[0] * qd[3] ** 2,
               qdd[1] + ldr[1] * qdd[2] + lddr[1] * qd[2] ** 2 + udr[1] * qdd[3] + uddr[1] * qd[3] ** 2)
    total = s.total_mass_kg
    com_a = ((s.lower_mass_kg * lower_a[0] + s.upper_mass_kg * upper_a[0]) / total,
             (s.lower_mass_kg * lower_a[1] + s.upper_mass_kg * upper_a[1]) / total)
    return lower_a, upper_a, com_a


def _energy(s: Scenario, q: tuple[float, ...], qd: tuple[float, ...], left: CableState, right: CableState) -> tuple[float, float, float, float]:
    kin = _kinematics(s, q, qd)
    kinetic = 0.5 * s.lower_mass_kg * sum(v * v for v in kin["lower_v"]) + 0.5 * s.upper_mass_kg * sum(v * v for v in kin["upper_v"]) + 0.5 * s.lower_inertia_kg_m2 * qd[2] ** 2 + 0.5 * s.upper_inertia_kg_m2 * qd[3] ** 2
    gravity = s.gravity_m_per_s2 * (s.lower_mass_kg * kin["lower"][1] + s.upper_mass_kg * kin["upper"][1])
    cable = 0.5 * s.cable_stiffness_n_per_m * (left.extension_m ** 2 + right.extension_m ** 2)
    relative = q[3] - q[2] - s.joint_rest_angle_rad
    _, limit = _joint_torque(s, q, qd)
    joint = 0.5 * s.joint_stiffness_n_m_per_rad * relative ** 2 + limit
    return kinetic, gravity, cable, joint


def _angular_momentum(s: Scenario, q: tuple[float, ...], qd: tuple[float, ...]) -> float:
    kin = _kinematics(s, q, qd)
    lower_orbital = s.lower_mass_kg * (kin["lower"][0] * kin["lower_v"][1] - kin["lower"][1] * kin["lower_v"][0])
    upper_orbital = s.upper_mass_kg * (kin["upper"][0] * kin["upper_v"][1] - kin["upper"][1] * kin["upper_v"][0])
    return lower_orbital + upper_orbital + s.lower_inertia_kg_m2 * qd[2] + s.upper_inertia_kg_m2 * qd[3]


def _linear_momentum(s: Scenario, q: tuple[float, ...], qd: tuple[float, ...]) -> tuple[float, float]:
    kin = _kinematics(s, q, qd)
    return (
        s.lower_mass_kg * kin["lower_v"][0] + s.upper_mass_kg * kin["upper_v"][0],
        s.lower_mass_kg * kin["lower_v"][1] + s.upper_mass_kg * kin["upper_v"][1],
    )


def _external_force(s: Scenario, q: tuple[float, ...], qd: tuple[float, ...], left: CableState, right: CableState) -> tuple[float, float]:
    kin = _kinematics(s, q, qd)
    return (
        left.force_x_n + right.force_x_n - s.air_drag_each_n_s_per_m * (kin["lower_v"][0] + kin["upper_v"][0]),
        left.force_y_n + right.force_y_n - s.total_mass_kg * s.gravity_m_per_s2 - s.air_drag_each_n_s_per_m * (kin["lower_v"][1] + kin["upper_v"][1]),
    )


def _external_torque(s: Scenario, q: tuple[float, ...], qd: tuple[float, ...], left: CableState, right: CableState) -> float:
    kin = _kinematics(s, q, qd)
    torque = 0.0
    for cable in (left, right):
        torque += cable.endpoint_x_m * cable.force_y_n - cable.endpoint_y_m * cable.force_x_n
    torque += kin["lower"][0] * (-s.lower_mass_kg * s.gravity_m_per_s2)
    torque += kin["upper"][0] * (-s.upper_mass_kg * s.gravity_m_per_s2)
    for mass, point, velocity in ((s.lower_mass_kg, kin["lower"], kin["lower_v"]), (s.upper_mass_kg, kin["upper"], kin["upper_v"])):
        fx, fy = -s.air_drag_each_n_s_per_m * velocity[0], -s.air_drag_each_n_s_per_m * velocity[1]
        torque += point[0] * fy - point[1] * fx
    return torque


def _joint_force(s: Scenario, case: Case, plan: CommandPlan, time_s: float, y: tuple[float, ...], qdd: tuple[float, ...], left: CableState, right: CableState) -> tuple[float, float]:
    q, qd = y[:4], y[4:]
    _, upper_a, _ = _accelerations(s, q, qd, qdd)
    fx = left.upper_force_x_n + right.upper_force_x_n
    fy = left.upper_force_y_n + right.upper_force_y_n - s.upper_mass_kg * s.gravity_m_per_s2
    kin = _kinematics(s, q, qd)
    fx -= s.air_drag_each_n_s_per_m * kin["upper_v"][0]
    fy -= s.air_drag_each_n_s_per_m * kin["upper_v"][1]
    return s.upper_mass_kg * upper_a[0] - fx, s.upper_mass_kg * upper_a[1] - fy


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    plan = command_plan(s, case)
    if not plan.feasible:
        return Result(case, tuple(), ({"event": "infeasible_target", "time_s": 0.0},), {"case": case.name, "feasible": False, "terminal_state": "INFEASIBLE_STATIC_TARGET", "reason": plan.reason})
    dt = s.physics_dt_s if dt_s is None else dt_s
    if dt <= 0.0 or abs(s.output_interval_s / dt - round(s.output_interval_s / dt)) > 1e-9:
        raise Stage07Error("time step must divide output interval")
    duration = case.duration_s if case.duration_s is not None else min(s.maximum_duration_s, s.initial_hold_time_s + plan.motion_duration_s + s.settling_time_s)
    y = initial_state(s, case)
    left0, right0, _, _ = _states(s, case, plan, 0.0, y)
    initial_energy = sum(_energy(s, y[:4], y[4:], left0, right0))
    initial_h = _angular_momentum(s, y[:4], y[4:])
    initial_p = _linear_momentum(s, y[:4], y[4:])
    actuator_work = damping_loss = cut_release = angular_impulse = 0.0
    linear_impulse = [0.0, 0.0]
    samples: list[Sample] = []
    events: list[dict[str, float | str]] = []
    output_stride = round(s.output_interval_s / dt)
    steps = round(duration / dt)
    previous_right_enabled = right0.enabled
    previous_right_extension = right0.extension_m
    previous_com_acceleration: tuple[float, float] | None = None
    pendulum_crossing_time: float | None = None
    previous_pendulum_offset = _kinematics(s, y[:4], y[4:])["com"][0] - s.left_anchor_m[0]
    initial_derivative = _derivatives(s, case, plan, 0.0, y)
    initial_lower_angular_acceleration = initial_derivative[6]
    initial_upper_angular_acceleration = initial_derivative[7]
    for index in range(steps + 1):
        time_s = index * dt
        q, qd = y[:4], y[4:]
        left, right, _, state = _states(s, case, plan, time_s, y)
        derivative = _derivatives(s, case, plan, time_s, y)
        qdd = derivative[4:]
        lower_a, upper_a, com_a = _accelerations(s, q, qd, qdd)
        if previous_right_enabled and not right.enabled:
            released = 0.5 * s.cable_stiffness_n_per_m * previous_right_extension ** 2
            cut_release += released
            events.append({"event": "right_line_disabled", "time_s": time_s, "released_elastic_energy_j": released})
        previous_right_enabled = right.enabled
        if right.enabled:
            previous_right_extension = right.extension_m
        if index % output_stride == 0 or index == steps:
            kin = _kinematics(s, q, qd)
            joint_torque, _ = _joint_torque(s, q, qd)
            joint_force = _joint_force(s, case, plan, time_s, y, qdd, left, right)
            energies = _energy(s, q, qd, left, right)
            momentum = _angular_momentum(s, q, qd)
            linear_momentum = _linear_momentum(s, q, qd)
            jerk = (0.0, 0.0) if previous_com_acceleration is None else ((com_a[0] - previous_com_acceleration[0]) / s.output_interval_s, (com_a[1] - previous_com_acceleration[1]) / s.output_interval_s)
            previous_com_acceleration = com_a
            samples.append(Sample(
                time_s=time_s, state=state,
                com_x_m=kin["com"][0], com_y_m=kin["com"][1], com_vx_m_per_s=kin["com_v"][0], com_vy_m_per_s=kin["com_v"][1],
                com_ax_m_per_s2=com_a[0], com_ay_m_per_s2=com_a[1], com_jerk_x_m_per_s3=jerk[0], com_jerk_y_m_per_s3=jerk[1],
                lower_com_x_m=kin["lower"][0], lower_com_y_m=kin["lower"][1], upper_com_x_m=kin["upper"][0], upper_com_y_m=kin["upper"][1],
                lower_angle_rad=q[2], upper_angle_rad=q[3], lower_angular_rate_rad_per_s=qd[2], upper_angular_rate_rad_per_s=qd[3],
                relative_joint_angle_rad=q[3] - q[2], joint_torque_n_m=joint_torque,
                joint_force_x_n=joint_force[0], joint_force_y_n=joint_force[1], joint_force_magnitude_n=math.hypot(*joint_force),
                left_pickup_x_m=left.endpoint_x_m, left_pickup_y_m=left.endpoint_y_m, right_pickup_x_m=right.endpoint_x_m, right_pickup_y_m=right.endpoint_y_m,
                left_tension_n=left.tension_n, right_tension_n=right.tension_n,
                left_upper_harness_load_n=s.upper_load_fraction * left.tension_n, left_lower_harness_load_n=(1.0 - s.upper_load_fraction) * left.tension_n,
                right_upper_harness_load_n=s.upper_load_fraction * right.tension_n, right_lower_harness_load_n=(1.0 - s.upper_load_fraction) * right.tension_n,
                maximum_harness_wrench_closure_n=max(left.closure_error_n, right.closure_error_n),
                maximum_harness_moment_closure_n_m=max(left.moment_closure_error_n_m, right.moment_closure_error_n_m),
                left_rest_length_m=left.rest_length_m, right_rest_length_m=right.rest_length_m,
                left_rest_rate_m_per_s=left.rest_rate_m_per_s, right_rest_rate_m_per_s=right.rest_rate_m_per_s,
                angular_momentum_n_m_s=momentum, cumulative_external_angular_impulse_n_m_s=angular_impulse,
                angular_momentum_residual_n_m_s=momentum - initial_h - angular_impulse,
                linear_momentum_x_n_s=linear_momentum[0], linear_momentum_y_n_s=linear_momentum[1],
                cumulative_external_impulse_x_n_s=linear_impulse[0], cumulative_external_impulse_y_n_s=linear_impulse[1],
                linear_momentum_residual_n_s=math.hypot(linear_momentum[0] - initial_p[0] - linear_impulse[0], linear_momentum[1] - initial_p[1] - linear_impulse[1]),
                kinetic_energy_j=energies[0], gravitational_potential_j=energies[1], cable_elastic_energy_j=energies[2], joint_elastic_energy_j=energies[3],
                cumulative_actuator_work_j=actuator_work, cumulative_damping_loss_j=damping_loss, cumulative_cut_release_energy_j=cut_release,
                energy_residual_j=initial_energy + actuator_work - damping_loss - cut_release - sum(energies),
            ))
        if case.mode == "single_left_pendulum" and time_s > 0.1:
            offset = _kinematics(s, q, qd)["com"][0] - s.left_anchor_m[0]
            if previous_pendulum_offset > 0.0 and offset <= 0.0 and _kinematics(s, q, qd)["com_v"][0] < 0.0 and pendulum_crossing_time is None:
                pendulum_crossing_time = time_s
                events.append({"event": "pendulum_half_period_crossing", "time_s": time_s})
            previous_pendulum_offset = offset
        if index == steps:
            break
        y_new, stages = _rk4_step_with_stages(s, case, plan, time_s, y, dt)
        left_new, right_new, _, _ = _states(s, case, plan, time_s + dt, y_new)
        weights = (1.0, 2.0, 2.0, 1.0)
        stage_torques: list[float] = []
        stage_forces: list[tuple[float, float]] = []
        stage_actuator_powers: list[float] = []
        stage_damping_powers: list[float] = []
        for stage_time, stage_y in stages:
            stage_left, stage_right, _, _ = _states(s, case, plan, stage_time, stage_y)
            stage_torques.append(_external_torque(s, stage_y[:4], stage_y[4:], stage_left, stage_right))
            stage_forces.append(_external_force(s, stage_y[:4], stage_y[4:], stage_left, stage_right))
            stage_actuator_powers.append(stage_left.actuator_power_w + stage_right.actuator_power_w)
            stage_damping_powers.append(stage_left.damping_power_w + stage_right.damping_power_w + _joint_damping_power(s, stage_y[:4], stage_y[4:]))
        angular_impulse += dt * sum(weights[i] * stage_torques[i] for i in range(4)) / 6.0
        linear_impulse[0] += dt * sum(weights[i] * stage_forces[i][0] for i in range(4)) / 6.0
        linear_impulse[1] += dt * sum(weights[i] * stage_forces[i][1] for i in range(4)) / 6.0
        actuator_work += dt * sum(weights[i] * stage_actuator_powers[i] for i in range(4)) / 6.0
        damping_loss += dt * sum(weights[i] * stage_damping_powers[i] for i in range(4)) / 6.0
        y = y_new
    final = samples[-1]
    target_error = -1.0 if case.target_com_m is None else math.hypot(final.com_x_m - case.target_com_m[0], final.com_y_m - case.target_com_m[1])
    summary: dict[str, float | bool | str] = {
        "case": case.name, "feasible": True, "terminal_state": "COMPLETED",
        "final_com_x_m": final.com_x_m, "final_com_y_m": final.com_y_m, "target_com_error_m": target_error,
        "final_lower_angle_rad": final.lower_angle_rad, "final_upper_angle_rad": final.upper_angle_rad,
        "peak_absolute_lower_angle_rad": max(abs(row.lower_angle_rad) for row in samples),
        "peak_absolute_upper_angle_rad": max(abs(row.upper_angle_rad) for row in samples),
        "peak_absolute_relative_joint_angle_rad": max(abs(row.relative_joint_angle_rad) for row in samples),
        "peak_joint_torque_n_m": max(abs(row.joint_torque_n_m) for row in samples),
        "peak_joint_force_n": max(row.joint_force_magnitude_n for row in samples),
        "peak_left_tension_n": max(row.left_tension_n for row in samples), "peak_right_tension_n": max(row.right_tension_n for row in samples),
        "peak_com_acceleration_m_per_s2": max(math.hypot(row.com_ax_m_per_s2, row.com_ay_m_per_s2) for row in samples),
        "peak_com_jerk_m_per_s3": max(math.hypot(row.com_jerk_x_m_per_s3, row.com_jerk_y_m_per_s3) for row in samples),
        "maximum_harness_wrench_closure_n": max(row.maximum_harness_wrench_closure_n for row in samples),
        "maximum_harness_moment_closure_n_m": max(row.maximum_harness_moment_closure_n_m for row in samples),
        "maximum_angular_momentum_residual_n_m_s": max(abs(row.angular_momentum_residual_n_m_s) for row in samples),
        "maximum_linear_momentum_residual_n_s": max(row.linear_momentum_residual_n_s for row in samples),
        "maximum_energy_residual_j": max(abs(row.energy_residual_j) for row in samples),
        "right_line_slack_ever": any(row.right_tension_n == 0.0 for row in samples),
        "actuator_work_j": final.cumulative_actuator_work_j,
        "initial_lower_angular_acceleration_rad_per_s2": initial_lower_angular_acceleration,
        "initial_upper_angular_acceleration_rad_per_s2": initial_upper_angular_acceleration,
        "initial_rotational_equilibrium": max(abs(initial_lower_angular_acceleration), abs(initial_upper_angular_acceleration)) < 1e-6,
        "command_completed_before_end": plan.motion_duration_s <= 0.0 or duration >= s.initial_hold_time_s + plan.motion_duration_s,
        "pendulum_half_period_s": -1.0 if pendulum_crossing_time is None else pendulum_crossing_time,
    }
    return Result(case, tuple(samples), tuple(events), summary)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def stage06_reduction_check(s: Scenario, result: Result) -> dict[str, float]:
    ref = s.stage06_reference
    return {
        "final_position_difference_m": math.hypot(float(result.summary["final_com_x_m"]) - float(ref["final_position_x_m"]), float(result.summary["final_com_y_m"]) - float(ref["final_position_y_m"])),
        "peak_left_tension_difference_n": abs(float(result.summary["peak_left_tension_n"]) - float(ref["peak_left_tension_n"])),
        "peak_right_tension_difference_n": abs(float(result.summary["peak_right_tension_n"]) - float(ref["peak_right_tension_n"])),
    }


def free_fall_hand_check(s: Scenario, result: Result) -> dict[str, float]:
    case = result.case
    duration = case.duration_s or 0.0
    p = case.initial_com_m or s.initial_com_m
    v = case.initial_velocity_m_per_s or s.initial_velocity_m_per_s
    expected = (p[0] + v[0] * duration, p[1] + v[1] * duration - 0.5 * s.gravity_m_per_s2 * duration ** 2)
    return {"expected_x_m": expected[0], "expected_y_m": expected[1], "position_error_m": math.hypot(float(result.summary["final_com_x_m"]) - expected[0], float(result.summary["final_com_y_m"]) - expected[1])}


def simple_pendulum_benchmark(s: Scenario, result: Result | None = None, *, dt_s: float | None = None) -> dict[str, float]:
    case = next(row for row in s.cases if row.name == "single_left_line_pendulum")
    actual = simulate_case(s, case, dt_s=dt_s) if result is None else result
    initial = case.initial_com_m or s.initial_com_m
    length = math.hypot(s.left_anchor_m[0] - initial[0], s.left_anchor_m[1] - initial[1])
    expected = math.pi * math.sqrt(length / s.gravity_m_per_s2)
    simulated = float(actual.summary["pendulum_half_period_s"])
    return {"simulated_half_period_s": simulated, "expected_small_angle_half_period_s": expected, "absolute_error_s": abs(simulated - expected)}


def convergence_check(s: Scenario, base_results: dict[str, Result] | None = None) -> dict[str, Any]:
    details: dict[str, dict[str, float]] = {}
    for name in ("centered_harness_vertical_lift", "pickup_shift_right_0_12m", "right_line_cut_centered_harness"):
        case = next(row for row in s.cases if row.name == name)
        base = simulate_case(s, case) if base_results is None else base_results[name]
        fine = simulate_case(s, case, dt_s=s.physics_dt_s / 2.0)
        details[name] = {
            "final_com_difference_m": math.hypot(float(base.summary["final_com_x_m"]) - float(fine.summary["final_com_x_m"]), float(base.summary["final_com_y_m"]) - float(fine.summary["final_com_y_m"])),
            "peak_tension_difference_n": max(abs(float(base.summary["peak_left_tension_n"]) - float(fine.summary["peak_left_tension_n"])), abs(float(base.summary["peak_right_tension_n"]) - float(fine.summary["peak_right_tension_n"]))),
            "peak_joint_force_difference_n": abs(float(base.summary["peak_joint_force_n"]) - float(fine.summary["peak_joint_force_n"])),
        }
    return {
        "final_com_difference_m": max(row["final_com_difference_m"] for row in details.values()),
        "peak_tension_difference_n": max(row["peak_tension_difference_n"] for row in details.values()),
        "peak_joint_force_difference_n": max(row["peak_joint_force_difference_n"] for row in details.values()),
        "cases": details,
    }


def evaluate_acceptance(s: Scenario, results: dict[str, Result], *, convergence: dict[str, Any] | None = None) -> dict[str, bool]:
    reduction = stage06_reduction_check(s, results["com_attachment_stage06_reduction"])
    centered = results["centered_harness_vertical_lift"].summary
    right = results["pickup_shift_right_0_12m"].summary
    left = results["pickup_shift_left_0_12m_mirror"].summary
    raised = results["pickup_raised_0_20m"].summary
    cut = results["right_line_cut_centered_harness"].summary
    free = results["free_fall_articulated_body"]
    free_check = free_fall_hand_check(s, free)
    pendulum = simple_pendulum_benchmark(s, results["single_left_line_pendulum"])
    convergence = convergence_check(s, results) if convergence is None else convergence
    dynamic = [result.summary for result in results.values() if result.samples]
    return {
        "segment_masses_sum_to_160_kg": abs(s.total_mass_kg - 160.0) < 1e-12,
        "com_attachment_reduces_to_stage06": reduction["final_position_difference_m"] < s.gates["stage_06_reduction_position_difference_m"] and max(reduction["peak_left_tension_difference_n"], reduction["peak_right_tension_difference_n"]) < s.gates["stage_06_reduction_tension_difference_N"],
        "centered_harness_preserves_planar_symmetry": abs(float(centered["final_com_x_m"])) < 1e-6 and abs(float(centered["final_upper_angle_rad"])) < 1e-6 and abs(float(centered["final_lower_angle_rad"])) < 1e-6,
        "shifted_pickups_are_mirrored": abs(float(right["final_com_x_m"]) + float(left["final_com_x_m"])) < s.gates["mirror_position_difference_m"] and abs(float(right["final_upper_angle_rad"]) + float(left["final_upper_angle_rad"])) < s.gates["mirror_angle_difference_rad"] and abs(float(right["peak_left_tension_n"]) - float(left["peak_right_tension_n"])) < 2.0,
        "pickup_position_changes_joint_load": abs(float(right["peak_joint_force_n"]) - float(centered["peak_joint_force_n"])) > 10.0 and abs(float(raised["peak_left_tension_n"]) - float(centered["peak_left_tension_n"])) > 1.0,
        "harness_resultant_force_closes": all(float(row["maximum_harness_wrench_closure_n"]) < s.gates["maximum_harness_wrench_closure_N"] for row in dynamic),
        "harness_resultant_moment_closes": all(float(row["maximum_harness_moment_closure_n_m"]) < s.gates["maximum_harness_moment_closure_N_m"] for row in dynamic),
        "linear_momentum_balance_closes": all(float(row["maximum_linear_momentum_residual_n_s"]) < s.gates["maximum_linear_momentum_residual_N_s"] for row in dynamic),
        "angular_momentum_balance_closes": all(float(row["maximum_angular_momentum_residual_n_m_s"]) < s.gates["maximum_angular_momentum_residual_N_m_s"] for row in dynamic),
        "energy_ledgers_close": all(float(row["maximum_energy_residual_j"]) < s.gates["maximum_energy_residual_J"] for row in dynamic),
        "free_fall_matches_hand_solution_and_keeps_pose": free_check["position_error_m"] < s.gates["free_fall_position_error_m"] and float(free.summary["peak_absolute_relative_joint_angle_rad"]) < 1e-9,
        "pendulum_integrator_matches_small_angle_solution": pendulum["absolute_error_s"] < 0.003,
        "shifted_pickup_is_explicitly_not_static_equilibrium": not bool(right["initial_rotational_equilibrium"]) and bool(centered["initial_rotational_equilibrium"]),
        "all_command_profiles_finish_before_case_end": all(bool(row["command_completed_before_end"]) for row in dynamic),
        "line_cut_is_explicit_and_rotates_body": bool(cut["right_line_slack_ever"]) and float(cut["peak_absolute_upper_angle_rad"]) > 0.01,
        "joint_soft_limit_not_crossed_in_nominal_sweeps": max(float(centered["peak_absolute_relative_joint_angle_rad"]), float(right["peak_absolute_relative_joint_angle_rad"]), float(left["peak_absolute_relative_joint_angle_rad"]), float(raised["peak_absolute_relative_joint_angle_rad"])) < s.gates["maximum_relative_joint_angle_rad"],
        "time_step_refinement_is_converged": convergence["final_com_difference_m"] < 0.001 and convergence["peak_tension_difference_n"] < 5.0 and convergence["peak_joint_force_difference_n"] < 5.0,
    }
