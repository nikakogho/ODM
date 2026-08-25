"""Stage 8A: constrained two-rigid-body, dual-cable mechanics in three dimensions."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Callable


Vec3 = tuple[float, float, float]
Quat = tuple[float, float, float, float]
Mat3 = tuple[Vec3, Vec3, Vec3]


class Stage08AError(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value, actual = float(item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage08AError(f"invalid measurement {key!r}") from exc
    if actual != unit or not math.isfinite(value):
        raise Stage08AError(f"{key!r} must be finite and use {unit!r}")
    return value


def _v(data: dict[str, Any], key: str, unit: str) -> Vec3:
    try:
        item = data[key]
        values, actual = tuple(float(v) for v in item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage08AError(f"invalid vector {key!r}") from exc
    if actual != unit or len(values) != 3 or not all(math.isfinite(v) for v in values):
        raise Stage08AError(f"{key!r} must contain three finite values and use {unit!r}")
    return values  # type: ignore[return-value]


def add(a: Vec3, b: Vec3) -> Vec3:
    return a[0] + b[0], a[1] + b[1], a[2] + b[2]


def sub(a: Vec3, b: Vec3) -> Vec3:
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def scale(a: Vec3, k: float) -> Vec3:
    return a[0] * k, a[1] * k, a[2] * k


def dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Vec3, b: Vec3) -> Vec3:
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def norm(a: Vec3) -> float:
    return math.sqrt(dot(a, a))


def unit(a: Vec3) -> Vec3:
    magnitude = norm(a)
    if magnitude <= 1e-12:
        raise Stage08AError("zero-length 3D direction")
    return scale(a, 1.0 / magnitude)


def mat_vec(m: Mat3, v: Vec3) -> Vec3:
    return dot(m[0], v), dot(m[1], v), dot(m[2], v)


def mat_transpose(m: Mat3) -> Mat3:
    return ((m[0][0], m[1][0], m[2][0]), (m[0][1], m[1][1], m[2][1]), (m[0][2], m[1][2], m[2][2]))


def mat_mul(a: Mat3, b: Mat3) -> Mat3:
    bt = mat_transpose(b)
    return tuple(tuple(dot(row, col) for col in bt) for row in a)  # type: ignore[return-value]


def quat_mul(a: Quat, b: Quat) -> Quat:
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (
        aw * bw - ax * bx - ay * by - az * bz,
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
    )


def quat_conjugate(q: Quat) -> Quat:
    return q[0], -q[1], -q[2], -q[3]


def quat_normalize(q: Quat) -> Quat:
    magnitude = math.sqrt(sum(v * v for v in q))
    if magnitude <= 1e-12:
        raise Stage08AError("zero quaternion")
    return tuple(v / magnitude for v in q)  # type: ignore[return-value]


def quat_from_axis_angle(axis: Vec3, angle: float) -> Quat:
    if abs(angle) <= 1e-15:
        return 1.0, 0.0, 0.0, 0.0
    direction, half = unit(axis), angle / 2.0
    sn = math.sin(half)
    return math.cos(half), direction[0] * sn, direction[1] * sn, direction[2] * sn


def quat_matrix(q: Quat) -> Mat3:
    w, x, y, z = quat_normalize(q)
    return (
        (1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
        (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
        (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)),
    )


def rotate(q: Quat, v: Vec3) -> Vec3:
    return mat_vec(quat_matrix(q), v)


def quat_derivative_world(q: Quat, omega: Vec3) -> Quat:
    raw = quat_mul((0.0, omega[0], omega[1], omega[2]), quat_normalize(q))
    return tuple(0.5 * v for v in raw)  # type: ignore[return-value]


def quat_rotation_vector(q: Quat) -> Vec3:
    normalized = quat_normalize(q)
    if normalized[0] < 0.0:
        normalized = tuple(-v for v in normalized)  # type: ignore[assignment]
    w = max(-1.0, min(1.0, normalized[0]))
    vector = (normalized[1], normalized[2], normalized[3])
    magnitude = norm(vector)
    if magnitude < 1e-12:
        return 0.0, 0.0, 0.0
    angle = 2.0 * math.atan2(magnitude, w)
    return scale(vector, angle / magnitude)


def _left_jacobian_inverse_transpose_apply(rotation_vector: Vec3, vector: Vec3) -> Vec3:
    """Map a rotation-vector energy gradient to its exact spatial torque."""
    angle = norm(rotation_vector)
    if angle < 1e-7:
        coefficient = 1.0 / 12.0 + angle * angle / 720.0
    else:
        coefficient = 1.0 / (angle * angle) - (1.0 + math.cos(angle)) / (2.0 * angle * math.sin(angle))
    first_cross = cross(rotation_vector, vector)
    second_cross = cross(rotation_vector, first_cross)
    return add(add(vector, scale(first_cross, 0.5)), scale(second_cross, coefficient))


def rotate_about_y(v: Vec3, angle: float) -> Vec3:
    c, sn = math.cos(angle), math.sin(angle)
    return c * v[0] + sn * v[2], v[1], -sn * v[0] + c * v[2]


def diagonal_world_inverse(q: Quat, diagonal: Vec3) -> Mat3:
    rotation = quat_matrix(q)
    inv_local: Mat3 = ((1.0 / diagonal[0], 0.0, 0.0), (0.0, 1.0 / diagonal[1], 0.0), (0.0, 0.0, 1.0 / diagonal[2]))
    return mat_mul(mat_mul(rotation, inv_local), mat_transpose(rotation))


def diagonal_world(q: Quat, diagonal: Vec3) -> Mat3:
    rotation = quat_matrix(q)
    local: Mat3 = ((diagonal[0], 0.0, 0.0), (0.0, diagonal[1], 0.0), (0.0, 0.0, diagonal[2]))
    return mat_mul(mat_mul(rotation, local), mat_transpose(rotation))


def solve3(matrix: Mat3, rhs: Vec3) -> Vec3:
    augmented = [list(matrix[i]) + [rhs[i]] for i in range(3)]
    for col in range(3):
        pivot = max(range(col, 3), key=lambda row: abs(augmented[row][col]))
        if abs(augmented[pivot][col]) < 1e-12:
            raise Stage08AError("singular 3D constraint matrix")
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        divisor = augmented[col][col]
        augmented[col] = [value / divisor for value in augmented[col]]
        for row in range(3):
            if row == col:
                continue
            factor = augmented[row][col]
            augmented[row] = [augmented[row][i] - factor * augmented[col][i] for i in range(4)]
    return augmented[0][3], augmented[1][3], augmented[2][3]


@dataclass(frozen=True)
class Case:
    name: str
    mode: str
    target_com_m: Vec3 | None
    initial_com_m: Vec3 | None
    initial_velocity_m_per_s: Vec3 | None
    initial_common_omega_rad_per_s: Vec3
    duration_s: float | None
    left_pickup_shift_local_m: Vec3
    right_pickup_shift_local_m: Vec3
    left_anchor_offset_world_m: Vec3
    right_anchor_offset_world_m: Vec3
    world_yaw_rad: float
    right_line_cut_time_s: float | None
    gravity_enabled: bool


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    stage07_scenario_path: Path
    stage07_summary_path: Path
    stage07_centered_reference: dict[str, Any]
    stage07_shifted_reference: dict[str, Any]
    lower_mass_kg: float
    upper_mass_kg: float
    lower_inertia_local_kg_m2: Vec3
    upper_inertia_local_kg_m2: Vec3
    lower_com_to_joint_local_m: Vec3
    joint_to_upper_com_local_m: Vec3
    initial_com_m: Vec3
    initial_velocity_m_per_s: Vec3
    joint_stiffness_local_n_m_per_rad: Vec3
    joint_damping_local_n_m_s_per_rad: Vec3
    joint_limit_local_rad: Vec3
    joint_limit_stiffness_local_n_m_per_rad: Vec3
    joint_limit_damping_local_n_m_s_per_rad: Vec3
    baumgarte_frequency_rad_per_s: float
    baumgarte_damping_ratio: float
    upper_load_fraction: float
    left_upper_attachment_local_m: Vec3
    right_upper_attachment_local_m: Vec3
    left_lower_attachment_local_m: Vec3
    right_lower_attachment_local_m: Vec3
    left_anchor_world_m: Vec3
    right_anchor_world_m: Vec3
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

    @property
    def total_mass_kg(self) -> float:
        return self.lower_mass_kg + self.upper_mass_kg

    def __post_init__(self) -> None:
        positives = (
            self.lower_mass_kg, self.upper_mass_kg,
            *self.lower_inertia_local_kg_m2, *self.upper_inertia_local_kg_m2,
            self.cable_stiffness_n_per_m, self.maximum_reel_speed_m_per_s,
            self.maximum_tension_n, self.gravity_m_per_s2, self.physics_dt_s,
            self.output_interval_s, self.maximum_duration_s,
            self.baumgarte_frequency_rad_per_s, self.baumgarte_damping_ratio,
        )
        nonnegative = (
            *self.joint_stiffness_local_n_m_per_rad,
            *self.joint_damping_local_n_m_s_per_rad,
            *self.joint_limit_stiffness_local_n_m_per_rad,
            *self.joint_limit_damping_local_n_m_s_per_rad,
            self.cable_damping_n_s_per_m, self.air_drag_each_n_s_per_m,
            self.initial_hold_time_s, self.settling_time_s,
        )
        finite_values = positives + nonnegative + self.joint_limit_local_rad + tuple(self.gates.values())
        if not all(math.isfinite(value) for value in finite_values):
            raise Stage08AError("all Stage 8A scalar inputs must be finite")
        if min(positives) <= 0.0:
            raise Stage08AError("positive masses, inertias and solver values are required")
        if min(nonnegative) < 0.0 or min(self.joint_limit_local_rad) <= 0.0:
            raise Stage08AError("damping, drag and hold times cannot be negative; joint limits must be positive")
        if not 0.0 < self.upper_load_fraction < 1.0:
            raise Stage08AError("upper load fraction must lie strictly between zero and one")
        if self.output_interval_s < self.physics_dt_s:
            raise Stage08AError("output interval cannot be smaller than physics step")


@dataclass(frozen=True)
class CommandPlan:
    feasible: bool
    initial_rest_m: tuple[float, float]
    target_rest_m: tuple[float, float]
    motion_duration_s: float
    reason: str


@dataclass(frozen=True)
class CableState:
    enabled: bool
    tension_n: float
    endpoint_m: Vec3
    force_n: Vec3
    upper_force_n: Vec3
    lower_force_n: Vec3
    geometric_length_m: float
    rest_length_m: float
    rest_rate_m_per_s: float
    extension_m: float
    extension_rate_m_per_s: float
    actuator_power_w: float
    damping_power_w: float
    force_closure_n: float
    moment_closure_n_m: float


@dataclass(frozen=True)
class Dynamics:
    derivative: tuple[float, ...]
    left: CableState
    right: CableState
    state: str
    joint_force_on_lower_n: Vec3
    joint_position_gap_m: float
    joint_velocity_gap_m_per_s: float
    joint_torque_upper_n_m: Vec3
    joint_damping_power_w: float
    constraint_power_w: float


@dataclass(frozen=True)
class BodyKernelResult:
    """Stage 8 articulated-body derivative under caller-supplied wrenches.

    Forces and torques are applied at each segment COM.  Callers that apply a
    force away from a COM must include ``r x F`` in that segment's torque.
    This is the common mechanics boundary used by coupled deployment/contact
    stages; it deliberately contains no cable or actuator policy.
    """

    derivative: tuple[float, ...]
    joint_force_on_lower_n: Vec3
    joint_position_gap_m: float
    joint_velocity_gap_m_per_s: float
    joint_torque_upper_n_m: Vec3
    joint_damping_power_w: float
    constraint_power_w: float


@dataclass(frozen=True)
class Sample:
    time_s: float
    state: str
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
    lower_qw: float
    lower_qx: float
    lower_qy: float
    lower_qz: float
    upper_qw: float
    upper_qx: float
    upper_qy: float
    upper_qz: float
    lower_wx_rad_per_s: float
    lower_wy_rad_per_s: float
    lower_wz_rad_per_s: float
    upper_wx_rad_per_s: float
    upper_wy_rad_per_s: float
    upper_wz_rad_per_s: float
    relative_rotation_x_rad: float
    relative_rotation_y_rad: float
    relative_rotation_z_rad: float
    left_pickup_x_m: float
    left_pickup_y_m: float
    left_pickup_z_m: float
    right_pickup_x_m: float
    right_pickup_y_m: float
    right_pickup_z_m: float
    left_tension_n: float
    right_tension_n: float
    joint_force_n: float
    joint_torque_n_m: float
    joint_position_gap_m: float
    joint_velocity_gap_m_per_s: float
    quaternion_norm_error: float
    harness_force_closure_n: float
    harness_moment_closure_n_m: float
    linear_momentum_residual_n_s: float
    angular_momentum_residual_n_m_s: float
    kinetic_energy_j: float
    gravitational_potential_j: float
    cable_elastic_energy_j: float
    joint_elastic_energy_j: float
    cumulative_actuator_work_j: float
    cumulative_damping_loss_j: float
    cumulative_constraint_work_j: float
    cumulative_cut_release_energy_j: float
    energy_residual_j: float


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[Sample, ...]
    events: tuple[dict[str, float | str], ...]
    summary: dict[str, float | bool | str]


def _case_vec(row: dict[str, Any], key: str, default: Vec3 | None = None) -> Vec3 | None:
    if key not in row:
        return default
    values = tuple(float(v) for v in row[key])
    if len(values) != 3 or not all(math.isfinite(v) for v in values):
        raise Stage08AError(f"case field {key!r} must be a finite 3-vector")
    return values  # type: ignore[return-value]


def load_stage08a_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("hardware_predictive") is not False:
        raise Stage08AError("Stage 8A requires schema version 1 and hardware_predictive=false")
    if data.get("stage_07_status") != "approved_for_3d_development_after_audit":
        raise Stage08AError("audited Stage 7 approval is required")
    root, dep = source.parent.parent, data["dependencies"]
    stage07_scenario_path = (root / dep["stage_07_scenario"]).resolve()
    stage07_summary_path = (root / dep["stage_07_summary"]).resolve()
    summary = json.loads(stage07_summary_path.read_text(encoding="utf-8"))
    if not all(summary.get("acceptance", {}).values()):
        raise Stage08AError("Stage 7 dependency does not pass its audited acceptance gate")
    if summary.get("scenario_sha256") != hashlib.sha256(stage07_scenario_path.read_bytes()).hexdigest():
        raise Stage08AError("Stage 7 summary is stale relative to its scenario")
    stage07_model_path = root / "src" / "odm_sim" / "stage07_articulated_body_2d.py"
    if summary.get("model_sha256") != hashlib.sha256(stage07_model_path.read_bytes()).hexdigest():
        raise Stage08AError("Stage 7 summary is stale relative to its model source")
    body, joint, harness = data["body"], data["ball_joint"], data["reduced_harness"]
    cables, env = data["anchors_and_cables"], data["environment_and_solver"]
    cases: list[Case] = []
    valid_modes = {"harness", "com_reduction", "free_fall", "torque_free"}
    zero = (0.0, 0.0, 0.0)
    for name, row in data["cases"].items():
        mode = str(row["mode"])
        if mode not in valid_modes:
            raise Stage08AError(f"unsupported Stage 8A mode {mode!r}")
        scalars = [row.get("duration_s"), row.get("world_yaw_rad", 0.0), row.get("right_line_cut_time_s")]
        if any(v is not None and not math.isfinite(float(v)) for v in scalars):
            raise Stage08AError(f"case {name!r} contains a non-finite scalar")
        if row.get("duration_s") is not None and float(row["duration_s"]) <= 0.0:
            raise Stage08AError(f"case {name!r} duration must be positive")
        cases.append(Case(
            name=name, mode=mode,
            target_com_m=_case_vec(row, "target_com_m"), initial_com_m=_case_vec(row, "initial_com_m"),
            initial_velocity_m_per_s=_case_vec(row, "initial_velocity_m_per_s"),
            initial_common_omega_rad_per_s=_case_vec(row, "initial_common_angular_velocity_world_rad_per_s", zero) or zero,
            duration_s=None if row.get("duration_s") is None else float(row["duration_s"]),
            left_pickup_shift_local_m=_case_vec(row, "left_pickup_shift_local_m", zero) or zero,
            right_pickup_shift_local_m=_case_vec(row, "right_pickup_shift_local_m", zero) or zero,
            left_anchor_offset_world_m=_case_vec(row, "left_anchor_offset_world_m", zero) or zero,
            right_anchor_offset_world_m=_case_vec(row, "right_anchor_offset_world_m", zero) or zero,
            world_yaw_rad=float(row.get("world_yaw_rad", 0.0)),
            right_line_cut_time_s=None if row.get("right_line_cut_time_s") is None else float(row["right_line_cut_time_s"]),
            gravity_enabled=bool(row.get("gravity_enabled", True)),
        ))
    scenario = Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source,
        stage07_scenario_path=stage07_scenario_path, stage07_summary_path=stage07_summary_path,
        stage07_centered_reference=summary["cases"][dep["stage_07_centered_case"]],
        stage07_shifted_reference=summary["cases"][dep["stage_07_shifted_case"]],
        lower_mass_kg=_m(body, "lower_mass", "kg"), upper_mass_kg=_m(body, "upper_mass", "kg"),
        lower_inertia_local_kg_m2=_v(body, "lower_principal_inertia", "kg_m2"),
        upper_inertia_local_kg_m2=_v(body, "upper_principal_inertia", "kg_m2"),
        lower_com_to_joint_local_m=_v(body, "lower_com_to_joint_local", "m"),
        joint_to_upper_com_local_m=_v(body, "joint_to_upper_com_local", "m"),
        initial_com_m=_v(body, "initial_whole_body_com", "m"), initial_velocity_m_per_s=_v(body, "initial_whole_body_velocity", "m_per_s"),
        joint_stiffness_local_n_m_per_rad=_v(joint, "relative_rotation_stiffness_local", "N_m_per_rad"),
        joint_damping_local_n_m_s_per_rad=_v(joint, "relative_rotation_damping_local", "N_m_s_per_rad"),
        joint_limit_local_rad=_v(joint, "relative_soft_limit_local", "rad"),
        joint_limit_stiffness_local_n_m_per_rad=_v(joint, "limit_stiffness_local", "N_m_per_rad"),
        joint_limit_damping_local_n_m_s_per_rad=_v(joint, "limit_damping_local", "N_m_s_per_rad"),
        baumgarte_frequency_rad_per_s=_m(joint, "baumgarte_natural_frequency", "rad_per_s"),
        baumgarte_damping_ratio=_m(joint, "baumgarte_damping_ratio", "ratio"),
        upper_load_fraction=_m(harness, "upper_load_fraction", "ratio"),
        left_upper_attachment_local_m=_v(harness, "left_upper_attachment_local", "m"),
        right_upper_attachment_local_m=_v(harness, "right_upper_attachment_local", "m"),
        left_lower_attachment_local_m=_v(harness, "left_lower_attachment_local", "m"),
        right_lower_attachment_local_m=_v(harness, "right_lower_attachment_local", "m"),
        left_anchor_world_m=_v(cables, "left_anchor_world", "m"), right_anchor_world_m=_v(cables, "right_anchor_world", "m"),
        cable_stiffness_n_per_m=_m(cables, "axial_stiffness", "N_per_m"), cable_damping_n_s_per_m=_m(cables, "axial_damping", "N_s_per_m"),
        maximum_reel_speed_m_per_s=_m(cables, "maximum_commanded_reel_speed_each", "m_per_s"), maximum_tension_n=_m(cables, "maximum_operational_tension_each", "N"),
        initial_hold_time_s=_m(cables, "initial_hold_time", "s"), settling_time_s=_m(cables, "settling_time_after_command", "s"),
        gravity_m_per_s2=_m(env, "gravity", "m_per_s2"), air_drag_each_n_s_per_m=_m(env, "linear_air_drag_each_body", "N_s_per_m"),
        physics_dt_s=_m(env, "physics_time_step", "s"), output_interval_s=_m(env, "output_interval", "s"), maximum_duration_s=_m(env, "maximum_duration", "s"),
        gates={key: float(value) for key, value in data["development_gates"].items()}, cases=tuple(cases),
    )
    if abs(scenario.total_mass_kg - 160.0) > 1e-9:
        raise Stage08AError("Stage 8A masses must preserve the 160 kg design case")
    if abs(scenario.lower_inertia_local_kg_m2[2] - 10.5) > 1e-12 or abs(scenario.upper_inertia_local_kg_m2[2] - 8.0) > 1e-12:
        raise Stage08AError("Stage 8A z inertias must preserve the Stage 7 planar inertias")
    return scenario


def _unpack(y: tuple[float, ...]):
    return (
        y[0:3], quat_normalize(y[3:7]), y[7:10], y[10:13],
        y[13:16], quat_normalize(y[16:20]), y[20:23], y[23:26],
    )


def _pack(pl: Vec3, ql: Quat, vl: Vec3, wl: Vec3, pu: Vec3, qu: Quat, vu: Vec3, wu: Vec3) -> tuple[float, ...]:
    return (*pl, *ql, *vl, *wl, *pu, *qu, *vu, *wu)


def anchors(s: Scenario, case: Case) -> tuple[Vec3, Vec3]:
    left = rotate_about_y(add(s.left_anchor_world_m, case.left_anchor_offset_world_m), case.world_yaw_rad)
    right = rotate_about_y(add(s.right_anchor_world_m, case.right_anchor_offset_world_m), case.world_yaw_rad)
    return left, right


def initial_state(s: Scenario, case: Case) -> tuple[float, ...]:
    q0 = quat_from_axis_angle((0.0, 1.0, 0.0), case.world_yaw_rad)
    com = rotate_about_y(case.initial_com_m or s.initial_com_m, case.world_yaw_rad)
    vcom = rotate_about_y(case.initial_velocity_m_per_s or s.initial_velocity_m_per_s, case.world_yaw_rad)
    lower_to_joint = rotate(q0, s.lower_com_to_joint_local_m)
    joint_to_upper = rotate(q0, s.joint_to_upper_com_local_m)
    lower = sub(com, scale(add(lower_to_joint, joint_to_upper), s.upper_mass_kg / s.total_mass_kg))
    upper = add(add(lower, lower_to_joint), joint_to_upper)
    omega = rotate_about_y(case.initial_common_omega_rad_per_s, case.world_yaw_rad)
    lower_v = add(vcom, cross(omega, sub(lower, com)))
    upper_v = add(vcom, cross(omega, sub(upper, com)))
    return _pack(lower, q0, lower_v, omega, upper, q0, upper_v, omega)


def _kinematics(s: Scenario, y: tuple[float, ...]) -> dict[str, Vec3 | float | Quat]:
    pl, ql, vl, wl, pu, qu, vu, wu = _unpack(y)
    rlj = rotate(ql, s.lower_com_to_joint_local_m)
    ruj = rotate(qu, scale(s.joint_to_upper_com_local_m, -1.0))
    pjl, pju = add(pl, rlj), add(pu, ruj)
    vjl, vju = add(vl, cross(wl, rlj)), add(vu, cross(wu, ruj))
    com = scale(add(scale(pl, s.lower_mass_kg), scale(pu, s.upper_mass_kg)), 1.0 / s.total_mass_kg)
    com_v = scale(add(scale(vl, s.lower_mass_kg), scale(vu, s.upper_mass_kg)), 1.0 / s.total_mass_kg)
    return {"pl": pl, "ql": ql, "vl": vl, "wl": wl, "pu": pu, "qu": qu, "vu": vu, "wu": wu, "rlj": rlj, "ruj": ruj, "pjl": pjl, "pju": pju, "vjl": vjl, "vju": vju, "com": com, "com_v": com_v}


def _attachment_points(s: Scenario, case: Case, side: str, y: tuple[float, ...]):
    kin = _kinematics(s, y)
    pl, ql, vl, wl = kin["pl"], kin["ql"], kin["vl"], kin["wl"]
    pu, qu, vu, wu = kin["pu"], kin["qu"], kin["vu"], kin["wu"]
    shift = case.left_pickup_shift_local_m if side == "left" else case.right_pickup_shift_local_m
    lower_local = add(s.left_lower_attachment_local_m if side == "left" else s.right_lower_attachment_local_m, shift)
    upper_local = add(s.left_upper_attachment_local_m if side == "left" else s.right_upper_attachment_local_m, shift)
    rl, ru = rotate(ql, lower_local), rotate(qu, upper_local)
    lower_point, upper_point = add(pl, rl), add(pu, ru)
    lower_velocity, upper_velocity = add(vl, cross(wl, rl)), add(vu, cross(wu, ru))
    f = s.upper_load_fraction
    endpoint = add(scale(upper_point, f), scale(lower_point, 1.0 - f))
    velocity = add(scale(upper_velocity, f), scale(lower_velocity, 1.0 - f))
    return endpoint, velocity, (lower_point, rl), (upper_point, ru)


def _com_endpoint(s: Scenario, y: tuple[float, ...]):
    kin = _kinematics(s, y)
    return kin["com"], kin["com_v"], (kin["pl"], (0.0, 0.0, 0.0)), (kin["pu"], (0.0, 0.0, 0.0))


def _endpoint(s: Scenario, case: Case, side: str, y: tuple[float, ...]):
    return _com_endpoint(s, y) if case.mode == "com_reduction" else _attachment_points(s, case, side, y)


def _static_tensions(s: Scenario, case: Case, y: tuple[float, ...]) -> tuple[float, float] | None:
    left_anchor, right_anchor = anchors(s, case)
    lp, rp = _endpoint(s, case, "left", y)[0], _endpoint(s, case, "right", y)[0]
    ul, ur = unit(sub(left_anchor, lp)), unit(sub(right_anchor, rp))
    a, b, c = dot(ul, ul), dot(ul, ur), dot(ur, ur)
    rhs_l = s.total_mass_kg * s.gravity_m_per_s2 * ul[1]
    rhs_r = s.total_mass_kg * s.gravity_m_per_s2 * ur[1]
    determinant = a * c - b * b
    if abs(determinant) < 1e-12:
        return None
    tensions = ((c * rhs_l - b * rhs_r) / determinant, (a * rhs_r - b * rhs_l) / determinant)
    residual = add(add(scale(ul, tensions[0]), scale(ur, tensions[1])), (0.0, -s.total_mass_kg * s.gravity_m_per_s2, 0.0))
    if min(tensions) <= 0.0 or norm(residual) > 1e-6:
        return None
    return tensions


def _translated_state(y: tuple[float, ...], delta: Vec3) -> tuple[float, ...]:
    values = list(y)
    for offset in (0, 13):
        values[offset] += delta[0]
        values[offset + 1] += delta[1]
        values[offset + 2] += delta[2]
    return tuple(values)


def command_plan(s: Scenario, case: Case) -> CommandPlan:
    if case.mode in {"free_fall", "torque_free"}:
        return CommandPlan(True, (10.0, 10.0), (10.0, 10.0), 0.0, "both cables disabled")
    y0 = initial_state(s, case)
    if case.target_com_m is None:
        return CommandPlan(False, (0.0, 0.0), (0.0, 0.0), 0.0, "target missing")
    target = rotate_about_y(case.target_com_m, case.world_yaw_rad)
    current = _kinematics(s, y0)["com"]
    y1 = _translated_state(y0, sub(target, current))
    tensions0, tensions1 = _static_tensions(s, case, y0), _static_tensions(s, case, y1)
    if tensions0 is None or tensions1 is None:
        return CommandPlan(False, (0.0, 0.0), (0.0, 0.0), 0.0, "target lies outside the two-cable 3D force plane")
    left_anchor, right_anchor = anchors(s, case)
    rest0, rest1 = [], []
    for side, anchor, t0, t1 in (("left", left_anchor, tensions0[0], tensions1[0]), ("right", right_anchor, tensions0[1], tensions1[1])):
        p0, p1 = _endpoint(s, case, side, y0)[0], _endpoint(s, case, side, y1)[0]
        rest0.append(norm(sub(anchor, p0)) - t0 / s.cable_stiffness_n_per_m)
        rest1.append(norm(sub(anchor, p1)) - t1 / s.cable_stiffness_n_per_m)
    change = max(abs(rest1[i] - rest0[i]) for i in range(2))
    duration = math.pi * change / (2.0 * s.maximum_reel_speed_m_per_s)
    return CommandPlan(True, tuple(rest0), tuple(rest1), duration, "3D translational-force-plane endpoint lengths; rotational equilibrium is not solved")


def _rest_command(s: Scenario, plan: CommandPlan, time_s: float):
    if plan.motion_duration_s <= 0.0:
        return plan.initial_rest_m, (0.0, 0.0), "BENCHMARK"
    if time_s < s.initial_hold_time_s:
        return plan.initial_rest_m, (0.0, 0.0), "HOLD_INITIAL"
    elapsed = time_s - s.initial_hold_time_s
    if elapsed >= plan.motion_duration_s:
        return plan.target_rest_m, (0.0, 0.0), "SETTLE_TARGET"
    phase = elapsed / plan.motion_duration_s
    blend, blend_rate = 0.5 - 0.5 * math.cos(math.pi * phase), 0.5 * math.pi / plan.motion_duration_s * math.sin(math.pi * phase)
    rests = tuple(plan.initial_rest_m[i] + (plan.target_rest_m[i] - plan.initial_rest_m[i]) * blend for i in range(2))
    rates = tuple((plan.target_rest_m[i] - plan.initial_rest_m[i]) * blend_rate for i in range(2))
    return rests, rates, "REEL_TO_TARGET"


def _cable(s: Scenario, case: Case, side: str, y: tuple[float, ...], rest: float, rest_rate: float, enabled: bool) -> tuple[CableState, Vec3, Vec3, Vec3, Vec3]:
    anchor = anchors(s, case)[0 if side == "left" else 1]
    endpoint, velocity, lower_data, upper_data = _endpoint(s, case, side, y)
    direction = sub(anchor, endpoint)
    length, cable_unit = norm(direction), unit(direction)
    distance_rate = -dot(cable_unit, velocity)
    extension, extension_rate = length - rest, distance_rate - rest_rate
    raw = s.cable_stiffness_n_per_m * extension + s.cable_damping_n_s_per_m * extension_rate
    tension = max(0.0, raw) if enabled and extension > 0.0 else 0.0
    force = scale(cable_unit, tension)
    if case.mode == "com_reduction":
        upper_force = scale(force, s.upper_mass_kg / s.total_mass_kg)
        lower_force = scale(force, s.lower_mass_kg / s.total_mass_kg)
    else:
        upper_force, lower_force = scale(force, s.upper_load_fraction), scale(force, 1.0 - s.upper_load_fraction)
    force_closure = norm(sub(add(upper_force, lower_force), force))
    split_moment = add(cross(lower_data[0], lower_force), cross(upper_data[0], upper_force))
    moment_closure = norm(sub(split_moment, cross(endpoint, force)))
    lower_torque, upper_torque = cross(lower_data[1], lower_force), cross(upper_data[1], upper_force)
    return CableState(
        enabled=enabled, tension_n=tension, endpoint_m=endpoint, force_n=force,
        upper_force_n=upper_force, lower_force_n=lower_force,
        geometric_length_m=length, rest_length_m=rest, rest_rate_m_per_s=rest_rate,
        extension_m=max(0.0, extension) if enabled else 0.0,
        extension_rate_m_per_s=extension_rate if tension > 0.0 else 0.0,
        actuator_power_w=-tension * rest_rate,
        damping_power_w=s.cable_damping_n_s_per_m * extension_rate * extension_rate if tension > 0.0 else 0.0,
        force_closure_n=force_closure, moment_closure_n_m=moment_closure,
    ), lower_force, lower_torque, upper_force, upper_torque


def _joint_rotation(s: Scenario, ql: Quat, qu: Quat, wl: Vec3, wu: Vec3) -> tuple[Vec3, Vec3, Vec3, float]:
    relative_q = quat_mul(quat_conjugate(ql), qu)
    relative_local = quat_rotation_vector(relative_q)
    rotation_l = quat_matrix(ql)
    omega_relative_local = mat_vec(mat_transpose(rotation_l), sub(wu, wl))
    elastic_gradient = []
    damping_torque = []
    damping_power = 0.0
    for i in range(3):
        damping = s.joint_damping_local_n_m_s_per_rad[i]
        gradient = s.joint_stiffness_local_n_m_per_rad[i] * relative_local[i]
        if abs(relative_local[i]) > s.joint_limit_local_rad[i]:
            excess = abs(relative_local[i]) - s.joint_limit_local_rad[i]
            sign = 1.0 if relative_local[i] > 0.0 else -1.0
            damping += s.joint_limit_damping_local_n_m_s_per_rad[i]
            gradient += sign * s.joint_limit_stiffness_local_n_m_per_rad[i] * excess
        elastic_gradient.append(gradient)
        damping_torque.append(-damping * omega_relative_local[i])
        damping_power += damping * omega_relative_local[i] ** 2
    exact_elastic_torque = scale(
        _left_jacobian_inverse_transpose_apply(relative_local, tuple(elastic_gradient)),
        -1.0,
    )
    torque_local = add(exact_elastic_torque, tuple(damping_torque))
    torque_world = mat_vec(rotation_l, tuple(torque_local))
    return relative_local, omega_relative_local, torque_world, damping_power


def _body_alpha(q: Quat, omega: Vec3, inertia: Vec3, torque: Vec3) -> Vec3:
    world_inertia, inv = diagonal_world(q, inertia), diagonal_world_inverse(q, inertia)
    angular_momentum = mat_vec(world_inertia, omega)
    return mat_vec(inv, sub(torque, cross(omega, angular_momentum)))


def _constraint_force(s: Scenario, kin: dict[str, Any], a_l0: Vec3, alpha_l0: Vec3, a_u0: Vec3, alpha_u0: Vec3) -> Vec3:
    r_l, r_u = kin["rlj"], kin["ruj"]
    wl, wu = kin["wl"], kin["wu"]
    p_error, v_error = sub(kin["pjl"], kin["pju"]), sub(kin["vjl"], kin["vju"])
    free_l = add(add(a_l0, cross(alpha_l0, r_l)), cross(wl, cross(wl, r_l)))
    free_u = add(add(a_u0, cross(alpha_u0, r_u)), cross(wu, cross(wu, r_u)))
    free_difference = sub(free_l, free_u)
    inv_l = diagonal_world_inverse(kin["ql"], s.lower_inertia_local_kg_m2)
    inv_u = diagonal_world_inverse(kin["qu"], s.upper_inertia_local_kg_m2)
    columns: list[Vec3] = []
    for basis in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)):
        delta_a_l = scale(basis, 1.0 / s.lower_mass_kg)
        delta_alpha_l = mat_vec(inv_l, cross(r_l, basis))
        force_u = scale(basis, -1.0)
        delta_a_u = scale(force_u, 1.0 / s.upper_mass_kg)
        delta_alpha_u = mat_vec(inv_u, cross(r_u, force_u))
        columns.append(sub(add(delta_a_l, cross(delta_alpha_l, r_l)), add(delta_a_u, cross(delta_alpha_u, r_u))))
    matrix: Mat3 = ((columns[0][0], columns[1][0], columns[2][0]), (columns[0][1], columns[1][1], columns[2][1]), (columns[0][2], columns[1][2], columns[2][2]))
    omega_n = s.baumgarte_frequency_rad_per_s
    target = add(scale(v_error, -2.0 * s.baumgarte_damping_ratio * omega_n), scale(p_error, -omega_n * omega_n))
    return solve3(matrix, sub(target, free_difference))


def body_derivative(
    s: Scenario,
    y: tuple[float, ...],
    *,
    lower_force_n: Vec3 = (0.0, 0.0, 0.0),
    lower_torque_n_m: Vec3 = (0.0, 0.0, 0.0),
    upper_force_n: Vec3 = (0.0, 0.0, 0.0),
    upper_torque_n_m: Vec3 = (0.0, 0.0, 0.0),
    gravity_enabled: bool = True,
    air_drag_enabled: bool = True,
) -> BodyKernelResult:
    """Evaluate the exact Stage 8 constrained body under external wrenches."""

    kin = _kinematics(s, y)
    gravity = s.gravity_m_per_s2 if gravity_enabled else 0.0
    lower_force = add(lower_force_n, (0.0, -s.lower_mass_kg * gravity, 0.0))
    upper_force = add(upper_force_n, (0.0, -s.upper_mass_kg * gravity, 0.0))
    if air_drag_enabled:
        lower_force = add(lower_force, scale(kin["vl"], -s.air_drag_each_n_s_per_m))
        upper_force = add(upper_force, scale(kin["vu"], -s.air_drag_each_n_s_per_m))
    _, _, joint_torque_upper, joint_damping = _joint_rotation(
        s, kin["ql"], kin["qu"], kin["wl"], kin["wu"]
    )
    lower_torque = sub(lower_torque_n_m, joint_torque_upper)
    upper_torque = add(upper_torque_n_m, joint_torque_upper)
    a_l0, a_u0 = scale(lower_force, 1.0 / s.lower_mass_kg), scale(upper_force, 1.0 / s.upper_mass_kg)
    alpha_l0 = _body_alpha(kin["ql"], kin["wl"], s.lower_inertia_local_kg_m2, lower_torque)
    alpha_u0 = _body_alpha(kin["qu"], kin["wu"], s.upper_inertia_local_kg_m2, upper_torque)
    joint_force = _constraint_force(s, kin, a_l0, alpha_l0, a_u0, alpha_u0)
    a_l = add(a_l0, scale(joint_force, 1.0 / s.lower_mass_kg))
    a_u = add(a_u0, scale(joint_force, -1.0 / s.upper_mass_kg))
    alpha_l = _body_alpha(
        kin["ql"], kin["wl"], s.lower_inertia_local_kg_m2,
        add(lower_torque, cross(kin["rlj"], joint_force)),
    )
    alpha_u = _body_alpha(
        kin["qu"], kin["wu"], s.upper_inertia_local_kg_m2,
        add(upper_torque, cross(kin["ruj"], scale(joint_force, -1.0))),
    )
    qdl, qdu = quat_derivative_world(kin["ql"], kin["wl"]), quat_derivative_world(kin["qu"], kin["wu"])
    derivative = _pack(kin["vl"], qdl, a_l, alpha_l, kin["vu"], qdu, a_u, alpha_u)
    position_gap = norm(sub(kin["pjl"], kin["pju"]))
    velocity_gap = norm(sub(kin["vjl"], kin["vju"]))
    constraint_power = dot(joint_force, sub(kin["vjl"], kin["vju"]))
    return BodyKernelResult(
        derivative, joint_force, position_gap, velocity_gap,
        joint_torque_upper, joint_damping, constraint_power,
    )


def body_rk4_step_external(
    s: Scenario,
    y: tuple[float, ...],
    dt: float,
    wrench_at_state: Callable[[tuple[float, ...]], tuple[Vec3, Vec3, Vec3, Vec3]],
    *,
    gravity_enabled: bool = True,
) -> tuple[float, ...]:
    """Advance Stage 8 mechanics while a caller supplies state-dependent wrenches."""

    if dt <= 0.0:
        raise Stage08AError("external body step must be positive")

    def evaluate(state: tuple[float, ...]) -> tuple[float, ...]:
        lf, lt, uf, ut = wrench_at_state(state)
        return body_derivative(
            s, state,
            lower_force_n=lf, lower_torque_n_m=lt,
            upper_force_n=uf, upper_torque_n_m=ut,
            gravity_enabled=gravity_enabled,
        ).derivative

    def shift(base: tuple[float, ...], derivative: tuple[float, ...], factor: float) -> tuple[float, ...]:
        return _normalize_state(tuple(base[i] + factor * derivative[i] for i in range(26)))

    k1 = evaluate(y)
    k2 = evaluate(shift(y, k1, dt / 2.0))
    k3 = evaluate(shift(y, k2, dt / 2.0))
    k4 = evaluate(shift(y, k3, dt))
    return _normalize_state(tuple(
        y[i] + dt * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]) / 6.0
        for i in range(26)
    ))


def apply_segment_impulses(
    s: Scenario,
    y: tuple[float, ...],
    *,
    lower_impulses: tuple[tuple[Vec3, Vec3], ...] = (),
    upper_impulses: tuple[tuple[Vec3, Vec3], ...] = (),
) -> tuple[float, ...]:
    """Apply point impulses while preserving the Stage 8 ball-joint velocity constraint.

    Each tuple is ``(world application point, world impulse on the body)``.
    The returned state has unchanged poses and projected segment velocities.
    """

    kin = _kinematics(s, y)
    jl = [0.0, 0.0, 0.0]
    ju = [0.0, 0.0, 0.0]
    hl = [0.0, 0.0, 0.0]
    hu = [0.0, 0.0, 0.0]
    for point, impulse in lower_impulses:
        for i in range(3):
            jl[i] += impulse[i]
        angular = cross(sub(point, kin["pl"]), impulse)
        for i in range(3):
            hl[i] += angular[i]
    for point, impulse in upper_impulses:
        for i in range(3):
            ju[i] += impulse[i]
        angular = cross(sub(point, kin["pu"]), impulse)
        for i in range(3):
            hu[i] += angular[i]
    inv_l = diagonal_world_inverse(kin["ql"], s.lower_inertia_local_kg_m2)
    inv_u = diagonal_world_inverse(kin["qu"], s.upper_inertia_local_kg_m2)
    vl = add(kin["vl"], scale(tuple(jl), 1.0 / s.lower_mass_kg))
    vu = add(kin["vu"], scale(tuple(ju), 1.0 / s.upper_mass_kg))
    wl = add(kin["wl"], mat_vec(inv_l, tuple(hl)))
    wu = add(kin["wu"], mat_vec(inv_u, tuple(hu)))
    free_gap = sub(
        add(vl, cross(wl, kin["rlj"])),
        add(vu, cross(wu, kin["ruj"])),
    )
    columns: list[Vec3] = []
    for basis in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)):
        dvl = scale(basis, 1.0 / s.lower_mass_kg)
        dwl = mat_vec(inv_l, cross(kin["rlj"], basis))
        opposite = scale(basis, -1.0)
        dvu = scale(opposite, 1.0 / s.upper_mass_kg)
        dwu = mat_vec(inv_u, cross(kin["ruj"], opposite))
        columns.append(sub(add(dvl, cross(dwl, kin["rlj"])), add(dvu, cross(dwu, kin["ruj"]))))
    matrix: Mat3 = (
        (columns[0][0], columns[1][0], columns[2][0]),
        (columns[0][1], columns[1][1], columns[2][1]),
        (columns[0][2], columns[1][2], columns[2][2]),
    )
    constraint_impulse = solve3(matrix, scale(free_gap, -1.0))
    vl = add(vl, scale(constraint_impulse, 1.0 / s.lower_mass_kg))
    wl = add(wl, mat_vec(inv_l, cross(kin["rlj"], constraint_impulse)))
    opposite = scale(constraint_impulse, -1.0)
    vu = add(vu, scale(opposite, 1.0 / s.upper_mass_kg))
    wu = add(wu, mat_vec(inv_u, cross(kin["ruj"], opposite)))
    return _normalize_state(_pack(
        kin["pl"], kin["ql"], vl, wl,
        kin["pu"], kin["qu"], vu, wu,
    ))


def dynamics(s: Scenario, case: Case, plan: CommandPlan, time_s: float, y: tuple[float, ...]) -> Dynamics:
    rests, rates, state = _rest_command(s, plan, time_s)
    cables_enabled = case.mode not in {"free_fall", "torque_free"}
    right_enabled = cables_enabled and not (case.right_line_cut_time_s is not None and time_s >= case.right_line_cut_time_s)
    if cables_enabled and not right_enabled:
        state = "RIGHT_LINE_CUT"
    left, lf, lt, uf, ut = _cable(s, case, "left", y, rests[0], rates[0], cables_enabled)
    right, rf, rt, urf, urt = _cable(s, case, "right", y, rests[1], rates[1], right_enabled)
    lower_force, upper_force = add(lf, rf), add(uf, urf)
    lower_torque, upper_torque = add(lt, rt), add(ut, urt)
    kernel = body_derivative(
        s, y,
        lower_force_n=lower_force,
        lower_torque_n_m=lower_torque,
        upper_force_n=upper_force,
        upper_torque_n_m=upper_torque,
        gravity_enabled=case.gravity_enabled,
    )
    return Dynamics(
        kernel.derivative, left, right, state,
        kernel.joint_force_on_lower_n,
        kernel.joint_position_gap_m,
        kernel.joint_velocity_gap_m_per_s,
        kernel.joint_torque_upper_n_m,
        kernel.joint_damping_power_w,
        kernel.constraint_power_w,
    )


def _normalize_state(y: tuple[float, ...]) -> tuple[float, ...]:
    values = list(y)
    values[3:7] = quat_normalize(tuple(values[3:7]))
    values[16:20] = quat_normalize(tuple(values[16:20]))
    return tuple(values)


def rk4_step(s: Scenario, case: Case, plan: CommandPlan, time_s: float, y: tuple[float, ...], dt: float):
    def shift(base, derivative, factor):
        return _normalize_state(tuple(base[i] + factor * derivative[i] for i in range(26)))
    d1 = dynamics(s, case, plan, time_s, y)
    y2 = shift(y, d1.derivative, dt / 2.0)
    d2 = dynamics(s, case, plan, time_s + dt / 2.0, y2)
    y3 = shift(y, d2.derivative, dt / 2.0)
    d3 = dynamics(s, case, plan, time_s + dt / 2.0, y3)
    y4 = shift(y, d3.derivative, dt)
    d4 = dynamics(s, case, plan, time_s + dt, y4)
    updated = _normalize_state(tuple(y[i] + dt * (d1.derivative[i] + 2*d2.derivative[i] + 2*d3.derivative[i] + d4.derivative[i]) / 6.0 for i in range(26)))
    return updated, ((time_s, y, d1), (time_s + dt / 2.0, y2, d2), (time_s + dt / 2.0, y3, d3), (time_s + dt, y4, d4))


def _relative_rotation(s: Scenario, y: tuple[float, ...]) -> Vec3:
    kin = _kinematics(s, y)
    return quat_rotation_vector(quat_mul(quat_conjugate(kin["ql"]), kin["qu"]))


def _energy(s: Scenario, case: Case, y: tuple[float, ...], dyn: Dynamics):
    kin = _kinematics(s, y)
    kinetic = 0.5 * s.lower_mass_kg * dot(kin["vl"], kin["vl"]) + 0.5 * s.upper_mass_kg * dot(kin["vu"], kin["vu"])
    kinetic += 0.5 * dot(kin["wl"], mat_vec(diagonal_world(kin["ql"], s.lower_inertia_local_kg_m2), kin["wl"]))
    kinetic += 0.5 * dot(kin["wu"], mat_vec(diagonal_world(kin["qu"], s.upper_inertia_local_kg_m2), kin["wu"]))
    gravity = s.gravity_m_per_s2 if case.gravity_enabled else 0.0
    potential = gravity * (s.lower_mass_kg * kin["pl"][1] + s.upper_mass_kg * kin["pu"][1])
    cable = 0.5 * s.cable_stiffness_n_per_m * (dyn.left.extension_m ** 2 + dyn.right.extension_m ** 2)
    relative = _relative_rotation(s, y)
    joint = 0.0
    for i in range(3):
        joint += 0.5 * s.joint_stiffness_local_n_m_per_rad[i] * relative[i] ** 2
        if abs(relative[i]) > s.joint_limit_local_rad[i]:
            excess = abs(relative[i]) - s.joint_limit_local_rad[i]
            joint += 0.5 * s.joint_limit_stiffness_local_n_m_per_rad[i] * excess ** 2
    return kinetic, potential, cable, joint


def _momenta(s: Scenario, y: tuple[float, ...]):
    kin = _kinematics(s, y)
    linear = add(scale(kin["vl"], s.lower_mass_kg), scale(kin["vu"], s.upper_mass_kg))
    angular = add(cross(kin["pl"], scale(kin["vl"], s.lower_mass_kg)), cross(kin["pu"], scale(kin["vu"], s.upper_mass_kg)))
    angular = add(angular, mat_vec(diagonal_world(kin["ql"], s.lower_inertia_local_kg_m2), kin["wl"]))
    angular = add(angular, mat_vec(diagonal_world(kin["qu"], s.upper_inertia_local_kg_m2), kin["wu"]))
    return linear, angular


def _external_wrench(s: Scenario, case: Case, y: tuple[float, ...], dyn: Dynamics):
    kin = _kinematics(s, y)
    gravity = s.gravity_m_per_s2 if case.gravity_enabled else 0.0
    force = add(dyn.left.force_n, dyn.right.force_n)
    force = add(force, (0.0, -s.total_mass_kg * gravity, 0.0))
    drag_l, drag_u = scale(kin["vl"], -s.air_drag_each_n_s_per_m), scale(kin["vu"], -s.air_drag_each_n_s_per_m)
    force = add(force, add(drag_l, drag_u))
    torque = add(cross(dyn.left.endpoint_m, dyn.left.force_n), cross(dyn.right.endpoint_m, dyn.right.force_n))
    torque = add(torque, cross(kin["pl"], (0.0, -s.lower_mass_kg * gravity, 0.0)))
    torque = add(torque, cross(kin["pu"], (0.0, -s.upper_mass_kg * gravity, 0.0)))
    torque = add(torque, add(cross(kin["pl"], drag_l), cross(kin["pu"], drag_u)))
    return force, torque


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    plan = command_plan(s, case)
    if not plan.feasible:
        return Result(case, tuple(), ({"event": "infeasible_3d_force_plane", "time_s": 0.0},), {"case": case.name, "feasible": False, "terminal_state": "INFEASIBLE_3D_FORCE_PLANE", "reason": plan.reason})
    dt = s.physics_dt_s if dt_s is None else dt_s
    if dt <= 0.0 or abs(s.output_interval_s / dt - round(s.output_interval_s / dt)) > 1e-9:
        raise Stage08AError("time step must divide output interval")
    duration = case.duration_s if case.duration_s is not None else min(s.maximum_duration_s, s.initial_hold_time_s + plan.motion_duration_s + s.settling_time_s)
    y = initial_state(s, case)
    dyn0 = dynamics(s, case, plan, 0.0, y)
    initial_energy = sum(_energy(s, case, y, dyn0))
    initial_linear, initial_angular = _momenta(s, y)
    linear_impulse, angular_impulse = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    actuator_work = damping_loss = constraint_work = cut_release = 0.0
    samples: list[Sample] = []
    events: list[dict[str, float | str]] = []
    output_stride, steps = round(s.output_interval_s / dt), round(duration / dt)
    previous_right_enabled, previous_right_extension = dyn0.right.enabled, dyn0.right.extension_m
    for index in range(steps + 1):
        time_s = index * dt
        dyn = dynamics(s, case, plan, time_s, y)
        if previous_right_enabled and not dyn.right.enabled:
            released = 0.5 * s.cable_stiffness_n_per_m * previous_right_extension ** 2
            cut_release += released
            events.append({"event": "right_line_disabled", "time_s": time_s, "released_elastic_energy_j": released})
        previous_right_enabled = dyn.right.enabled
        if dyn.right.enabled:
            previous_right_extension = dyn.right.extension_m
        if index % output_stride == 0 or index == steps:
            kin = _kinematics(s, y)
            linear, angular = _momenta(s, y)
            relative = _relative_rotation(s, y)
            energies = _energy(s, case, y, dyn)
            q_errors = (abs(math.sqrt(sum(v*v for v in kin["ql"])) - 1.0), abs(math.sqrt(sum(v*v for v in kin["qu"])) - 1.0))
            samples.append(Sample(
                time_s=time_s, state=dyn.state,
                com_x_m=kin["com"][0], com_y_m=kin["com"][1], com_z_m=kin["com"][2],
                com_vx_m_per_s=kin["com_v"][0], com_vy_m_per_s=kin["com_v"][1], com_vz_m_per_s=kin["com_v"][2],
                lower_x_m=kin["pl"][0], lower_y_m=kin["pl"][1], lower_z_m=kin["pl"][2],
                upper_x_m=kin["pu"][0], upper_y_m=kin["pu"][1], upper_z_m=kin["pu"][2],
                lower_qw=kin["ql"][0], lower_qx=kin["ql"][1], lower_qy=kin["ql"][2], lower_qz=kin["ql"][3],
                upper_qw=kin["qu"][0], upper_qx=kin["qu"][1], upper_qy=kin["qu"][2], upper_qz=kin["qu"][3],
                lower_wx_rad_per_s=kin["wl"][0], lower_wy_rad_per_s=kin["wl"][1], lower_wz_rad_per_s=kin["wl"][2],
                upper_wx_rad_per_s=kin["wu"][0], upper_wy_rad_per_s=kin["wu"][1], upper_wz_rad_per_s=kin["wu"][2],
                relative_rotation_x_rad=relative[0], relative_rotation_y_rad=relative[1], relative_rotation_z_rad=relative[2],
                left_pickup_x_m=dyn.left.endpoint_m[0], left_pickup_y_m=dyn.left.endpoint_m[1], left_pickup_z_m=dyn.left.endpoint_m[2],
                right_pickup_x_m=dyn.right.endpoint_m[0], right_pickup_y_m=dyn.right.endpoint_m[1], right_pickup_z_m=dyn.right.endpoint_m[2],
                left_tension_n=dyn.left.tension_n, right_tension_n=dyn.right.tension_n,
                joint_force_n=norm(dyn.joint_force_on_lower_n), joint_torque_n_m=norm(dyn.joint_torque_upper_n_m),
                joint_position_gap_m=dyn.joint_position_gap_m, joint_velocity_gap_m_per_s=dyn.joint_velocity_gap_m_per_s,
                quaternion_norm_error=max(q_errors),
                harness_force_closure_n=max(dyn.left.force_closure_n, dyn.right.force_closure_n),
                harness_moment_closure_n_m=max(dyn.left.moment_closure_n_m, dyn.right.moment_closure_n_m),
                linear_momentum_residual_n_s=norm(sub(sub(linear, initial_linear), linear_impulse)),
                angular_momentum_residual_n_m_s=norm(sub(sub(angular, initial_angular), angular_impulse)),
                kinetic_energy_j=energies[0], gravitational_potential_j=energies[1], cable_elastic_energy_j=energies[2], joint_elastic_energy_j=energies[3],
                cumulative_actuator_work_j=actuator_work, cumulative_damping_loss_j=damping_loss, cumulative_constraint_work_j=constraint_work, cumulative_cut_release_energy_j=cut_release,
                energy_residual_j=initial_energy + actuator_work + constraint_work - damping_loss - cut_release - sum(energies),
            ))
        if index == steps:
            break
        y_new, stages = rk4_step(s, case, plan, time_s, y, dt)
        weights = (1.0, 2.0, 2.0, 1.0)
        forces, torques, actuator, damping, constraint = [], [], [], [], []
        for _, stage_y, stage_dyn in stages:
            force, torque = _external_wrench(s, case, stage_y, stage_dyn)
            forces.append(force); torques.append(torque)
            actuator.append(stage_dyn.left.actuator_power_w + stage_dyn.right.actuator_power_w)
            damping.append(stage_dyn.left.damping_power_w + stage_dyn.right.damping_power_w + stage_dyn.joint_damping_power_w)
            constraint.append(stage_dyn.constraint_power_w)
        linear_impulse = add(linear_impulse, scale(tuple(sum(weights[i] * forces[i][j] for i in range(4)) for j in range(3)), dt / 6.0))
        angular_impulse = add(angular_impulse, scale(tuple(sum(weights[i] * torques[i][j] for i in range(4)) for j in range(3)), dt / 6.0))
        actuator_work += dt * sum(weights[i] * actuator[i] for i in range(4)) / 6.0
        damping_loss += dt * sum(weights[i] * damping[i] for i in range(4)) / 6.0
        constraint_work += dt * sum(weights[i] * constraint[i] for i in range(4)) / 6.0
        y = y_new
    final = samples[-1]
    target_error = -1.0
    if case.target_com_m is not None:
        target = rotate_about_y(case.target_com_m, case.world_yaw_rad)
        target_error = norm(sub((final.com_x_m, final.com_y_m, final.com_z_m), target))
    summary: dict[str, float | bool | str] = {
        "case": case.name, "feasible": True, "terminal_state": "COMPLETED",
        "final_com_x_m": final.com_x_m, "final_com_y_m": final.com_y_m, "final_com_z_m": final.com_z_m, "target_com_error_m": target_error,
        "peak_left_tension_n": max(row.left_tension_n for row in samples), "peak_right_tension_n": max(row.right_tension_n for row in samples),
        "peak_joint_force_n": max(row.joint_force_n for row in samples), "peak_joint_torque_n_m": max(row.joint_torque_n_m for row in samples),
        "peak_relative_rotation_rad": max(norm((row.relative_rotation_x_rad, row.relative_rotation_y_rad, row.relative_rotation_z_rad)) for row in samples),
        "peak_out_of_plane_com_m": max(abs(row.com_z_m) for row in samples),
        "maximum_joint_position_gap_m": max(row.joint_position_gap_m for row in samples),
        "maximum_joint_velocity_gap_m_per_s": max(row.joint_velocity_gap_m_per_s for row in samples),
        "maximum_quaternion_norm_error": max(row.quaternion_norm_error for row in samples),
        "maximum_harness_force_closure_n": max(row.harness_force_closure_n for row in samples),
        "maximum_harness_moment_closure_n_m": max(row.harness_moment_closure_n_m for row in samples),
        "maximum_linear_momentum_residual_n_s": max(row.linear_momentum_residual_n_s for row in samples),
        "maximum_angular_momentum_residual_n_m_s": max(row.angular_momentum_residual_n_m_s for row in samples),
        "maximum_energy_residual_j": max(abs(row.energy_residual_j) for row in samples),
        "maximum_absolute_constraint_work_j": max(abs(row.cumulative_constraint_work_j) for row in samples),
        "right_line_slack_ever": any(row.right_tension_n == 0.0 for row in samples),
        "command_completed_before_end": plan.motion_duration_s <= 0.0 or duration >= s.initial_hold_time_s + plan.motion_duration_s,
    }
    return Result(case, tuple(samples), tuple(events), summary)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def stage07_reduction_check(s: Scenario, results: dict[str, Result]) -> dict[str, float]:
    centered, shifted = results["planar_centered_stage07_reduction"].summary, results["planar_shift_right_stage07_reduction"].summary
    c_ref, s_ref = s.stage07_centered_reference, s.stage07_shifted_reference
    return {
        "centered_final_com_difference_m": math.hypot(float(centered["final_com_x_m"]) - float(c_ref["final_com_x_m"]), float(centered["final_com_y_m"]) - float(c_ref["final_com_y_m"])),
        "centered_peak_tension_difference_n": max(abs(float(centered["peak_left_tension_n"]) - float(c_ref["peak_left_tension_n"])), abs(float(centered["peak_right_tension_n"]) - float(c_ref["peak_right_tension_n"]))),
        "shifted_final_com_difference_m": math.hypot(float(shifted["final_com_x_m"]) - float(s_ref["final_com_x_m"]), float(shifted["final_com_y_m"]) - float(s_ref["final_com_y_m"])),
        "shifted_peak_tension_difference_n": max(abs(float(shifted["peak_left_tension_n"]) - float(s_ref["peak_left_tension_n"])), abs(float(shifted["peak_right_tension_n"]) - float(s_ref["peak_right_tension_n"]))),
    }


def free_fall_hand_check(s: Scenario, result: Result) -> dict[str, float]:
    case, duration = result.case, result.case.duration_s or 0.0
    p = rotate_about_y(case.initial_com_m or s.initial_com_m, case.world_yaw_rad)
    v = rotate_about_y(case.initial_velocity_m_per_s or s.initial_velocity_m_per_s, case.world_yaw_rad)
    gravity = s.gravity_m_per_s2 if case.gravity_enabled else 0.0
    expected = (p[0] + v[0] * duration, p[1] + v[1] * duration - 0.5 * gravity * duration**2, p[2] + v[2] * duration)
    actual = (float(result.summary["final_com_x_m"]), float(result.summary["final_com_y_m"]), float(result.summary["final_com_z_m"]))
    return {"expected_x_m": expected[0], "expected_y_m": expected[1], "expected_z_m": expected[2], "position_error_m": norm(sub(actual, expected))}


def coordinate_rotation_check(s: Scenario, results: dict[str, Result]) -> dict[str, float]:
    base = results["planar_centered_stage07_reduction"].summary
    rotated = results["planar_geometry_rotated_30deg_about_vertical"].summary
    expected = rotate_about_y((float(base["final_com_x_m"]), float(base["final_com_y_m"]), float(base["final_com_z_m"])), math.pi / 6.0)
    actual = (float(rotated["final_com_x_m"]), float(rotated["final_com_y_m"]), float(rotated["final_com_z_m"]))
    return {"final_com_rotation_error_m": norm(sub(actual, expected)), "peak_left_tension_difference_n": abs(float(base["peak_left_tension_n"]) - float(rotated["peak_left_tension_n"])), "peak_right_tension_difference_n": abs(float(base["peak_right_tension_n"]) - float(rotated["peak_right_tension_n"]))}


def convergence_check(s: Scenario, base_results: dict[str, Result] | None = None) -> dict[str, float]:
    case = next(row for row in s.cases if row.name == "right_pickup_forward_0_12m")
    base = simulate_case(s, case) if base_results is None else base_results[case.name]
    fine = simulate_case(s, case, dt_s=s.physics_dt_s / 2.0)
    return {
        "final_com_difference_m": norm((float(base.summary["final_com_x_m"]) - float(fine.summary["final_com_x_m"]), float(base.summary["final_com_y_m"]) - float(fine.summary["final_com_y_m"]), float(base.summary["final_com_z_m"]) - float(fine.summary["final_com_z_m"]))),
        "peak_tension_difference_n": max(abs(float(base.summary["peak_left_tension_n"]) - float(fine.summary["peak_left_tension_n"])), abs(float(base.summary["peak_right_tension_n"]) - float(fine.summary["peak_right_tension_n"]))),
    }


def evaluate_acceptance(s: Scenario, results: dict[str, Result], *, convergence: dict[str, float] | None = None) -> dict[str, bool]:
    reduction = stage07_reduction_check(s, results)
    rotation = coordinate_rotation_check(s, results)
    free = free_fall_hand_check(s, results["free_fall_3d"])
    forward, backward = results["right_pickup_forward_0_12m"].summary, results["right_pickup_backward_0_12m_mirror"].summary
    spin = results["torque_free_principal_axis_spin"]
    spin_h = [math.sqrt(row.lower_wz_rad_per_s**2 + row.upper_wz_rad_per_s**2) for row in spin.samples]
    convergence = convergence_check(s, results) if convergence is None else convergence
    dynamic = [result.summary for result in results.values() if result.samples]
    expected_dynamic = [result for name, result in results.items() if name != "generic_noncoplanar_two_cable_equilibrium_rejected"]
    return {
        "all_expected_dynamic_cases_are_feasible": all(bool(result.summary["feasible"]) and bool(result.samples) for result in expected_dynamic),
        "masses_and_planar_inertias_preserve_stage07": abs(s.total_mass_kg - 160.0) < 1e-12 and s.lower_inertia_local_kg_m2[2] == 10.5 and s.upper_inertia_local_kg_m2[2] == 8.0,
        "centered_planar_case_reduces_to_stage07": reduction["centered_final_com_difference_m"] < s.gates["stage07_centered_final_com_difference_m"] and reduction["centered_peak_tension_difference_n"] < s.gates["stage07_centered_peak_tension_difference_N"],
        "shifted_planar_case_reduces_to_stage07": reduction["shifted_final_com_difference_m"] < s.gates["stage07_shifted_final_com_difference_m"] and reduction["shifted_peak_tension_difference_n"] < s.gates["stage07_shifted_peak_tension_difference_N"],
        "coordinate_rotation_preserves_solution": rotation["final_com_rotation_error_m"] < 1e-6 and max(rotation["peak_left_tension_difference_n"], rotation["peak_right_tension_difference_n"]) < 0.01,
        "out_of_plane_pickup_mirror_is_symmetric": abs(float(forward["final_com_z_m"]) + float(backward["final_com_z_m"])) < s.gates["mirror_position_difference_m"] and abs(float(forward["peak_relative_rotation_rad"]) - float(backward["peak_relative_rotation_rad"])) < s.gates["mirror_rotation_difference_rad"],
        "ball_joint_constraint_is_bounded": all(float(row["maximum_joint_position_gap_m"]) < s.gates["maximum_joint_position_gap_m"] and float(row["maximum_joint_velocity_gap_m_per_s"]) < s.gates["maximum_joint_velocity_gap_m_per_s"] for row in dynamic),
        "quaternions_remain_normalized": all(float(row["maximum_quaternion_norm_error"]) < s.gates["maximum_quaternion_norm_error"] for row in dynamic),
        "harness_force_and_moment_close": all(float(row["maximum_harness_force_closure_n"]) < s.gates["maximum_harness_force_closure_N"] and float(row["maximum_harness_moment_closure_n_m"]) < s.gates["maximum_harness_moment_closure_N_m"] for row in dynamic),
        "linear_and_angular_momentum_ledgers_close": all(float(row["maximum_linear_momentum_residual_n_s"]) < s.gates["maximum_linear_momentum_residual_N_s"] and float(row["maximum_angular_momentum_residual_n_m_s"]) < s.gates["maximum_angular_momentum_residual_N_m_s"] for row in dynamic),
        "energy_ledgers_close": all(float(row["maximum_energy_residual_j"]) < s.gates["maximum_energy_residual_J"] for row in dynamic),
        "free_fall_matches_analytic_3d_solution": free["position_error_m"] < s.gates["free_fall_position_error_m"],
        "torque_free_principal_spin_preserves_rate_and_momentum": max(spin_h) - min(spin_h) < 1e-6 and float(spin.summary["maximum_angular_momentum_residual_n_m_s"]) < s.gates["torque_free_angular_momentum_change_N_m_s"],
        "line_cut_is_explicit_and_surviving_tension_bounded": bool(results["right_line_cut_3d"].summary["right_line_slack_ever"]) and float(results["right_line_cut_3d"].summary["peak_left_tension_n"]) < s.maximum_tension_n,
        "generic_two_cable_noncoplanar_equilibrium_is_rejected": not bool(results["generic_noncoplanar_two_cable_equilibrium_rejected"].summary["feasible"]),
        "all_command_profiles_finish": all(bool(row["command_completed_before_end"]) for row in dynamic),
        "time_step_refinement_is_converged": convergence["final_com_difference_m"] < s.gates["time_step_final_com_difference_m"] and convergence["peak_tension_difference_n"] < s.gates["time_step_peak_tension_difference_N"],
    }
