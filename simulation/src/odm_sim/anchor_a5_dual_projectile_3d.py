"""Track A5: dual 3D muzzle-exit, tether, recoil and receiver classification.

The approved A1 muzzle-exit state is the launcher boundary.  A5 gives that
boundary an explicit body-mounted 3D pose, applies its recoil translation and
angular impulse to one rigid recoil body, integrates two independent rigid
projectiles and reduced tension-only tethers, then classifies each 3D
receiver-frame impact with the legacy A3 compliant capture submodel.  The A3
response is deliberately *not* represented as an I2-ready continuous state:
that coupled contact/drive/harness boundary is the next A5B gate.  A5 is not a
flexible-rope, detailed-harness or hardware-predictive model.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import json
import math
from pathlib import Path
from typing import Any

from .anchor_a3_contact import Case as A3Case
from .anchor_a3_contact import Scenario as A3Scenario
from .anchor_a3_contact import load_anchor_a3_scenario, simulate_case as simulate_a3_case
from .stage08a_multibody_3d import (
    Quat,
    Vec3,
    add,
    cross,
    diagonal_world,
    diagonal_world_inverse,
    dot,
    mat_vec,
    norm,
    quat_conjugate,
    quat_derivative_world,
    quat_from_axis_angle,
    quat_mul,
    quat_normalize,
    quat_rotation_vector,
    rotate,
    rotate_about_y,
    scale,
    sub,
    unit,
)


class AnchorA5Error(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit_name: str) -> float:
    try:
        item = data[key]
        value, actual = float(item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AnchorA5Error(f"invalid measurement {key!r}") from exc
    if actual != unit_name or not math.isfinite(value):
        raise AnchorA5Error(f"{key!r} must be finite and use {unit_name!r}")
    return value


def _v(data: dict[str, Any], key: str, unit_name: str) -> Vec3:
    try:
        item = data[key]
        values = tuple(float(v) for v in item["value"])
        actual = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AnchorA5Error(f"invalid vector {key!r}") from exc
    if actual != unit_name or len(values) != 3 or not all(math.isfinite(v) for v in values):
        raise AnchorA5Error(f"{key!r} must contain three finite values and use {unit_name!r}")
    return values  # type: ignore[return-value]


def _json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _quat_from_x_axis(direction: Vec3) -> Quat:
    target = unit(direction)
    x_axis = (1.0, 0.0, 0.0)
    cosine = _clamp(dot(x_axis, target), -1.0, 1.0)
    if cosine > 1.0 - 1e-12:
        return 1.0, 0.0, 0.0, 0.0
    if cosine < -1.0 + 1e-12:
        return quat_from_axis_angle((0.0, 1.0, 0.0), math.pi)
    return quat_from_axis_angle(unit(cross(x_axis, target)), math.acos(cosine))


@dataclass(frozen=True)
class Case:
    name: str
    left_enabled: bool
    right_enabled: bool
    left_launch_time_s: float
    right_launch_time_s: float
    left_guide_local_m: Vec3
    right_guide_local_m: Vec3
    left_receiver_unrotated_m: Vec3
    right_receiver_unrotated_m: Vec3
    left_launch_yaw_error_rad: float
    right_launch_yaw_error_rad: float
    left_launch_pitch_error_rad: float
    right_launch_pitch_error_rad: float
    left_target_yaw_rad: float
    right_target_yaw_rad: float
    left_keeper_enabled: bool
    right_keeper_enabled: bool
    left_total_tether_length_m: float
    right_total_tether_length_m: float
    left_misfire: bool
    right_misfire: bool
    world_yaw_rad: float
    wind_unrotated_m_per_s: Vec3
    body_rotation_locked: bool
    single_side_mass_reduction: bool

    def __post_init__(self) -> None:
        if self.left_launch_time_s < 0.0 or self.right_launch_time_s < 0.0:
            raise AnchorA5Error("launch times cannot be negative")
        if min(self.left_total_tether_length_m, self.right_total_tether_length_m) <= 0.0:
            raise AnchorA5Error("tether lengths must be positive")
        if not self.left_enabled and not self.right_enabled:
            raise AnchorA5Error("at least one launch side must be enabled")


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    root: Path
    a2_scenario_path: Path
    a2_summary_path: Path
    a3_scenario_path: Path
    a3_summary_path: Path
    a4_summary_path: Path
    stage08b_summary_path: Path
    a2_summary: dict[str, Any]
    a3_summary: dict[str, Any]
    a4_summary: dict[str, Any]
    stage08b_summary: dict[str, Any]
    a3: A3Scenario
    reference_body_position_m: Vec3
    dual_body_base_mass_kg: float
    single_body_base_mass_kg: float
    body_inertia_local_kg_m2: Vec3
    translation_support_stiffness_n_per_m: float
    translation_support_damping_n_s_per_m: float
    rotation_support_stiffness_n_m_per_rad: float
    rotation_support_damping_n_m_s_per_rad: float
    left_guide_local_m: Vec3
    right_guide_local_m: Vec3
    left_receiver_unrotated_m: Vec3
    right_receiver_unrotated_m: Vec3
    receiver_normal_unrotated: Vec3
    launch_elevation_rad: float
    projectile_radius_m: float
    throat_half_width_m: float
    throat_half_height_m: float
    maximum_incidence_rad: float
    maximum_alignment_rad: float
    projectile_exit_speed_m_per_s: float
    payout_exit_speed_m_per_s: float
    deployed_exit_length_m: float
    recoil_exit_displacement_m: float
    recoil_exit_speed_m_per_s: float
    exit_tether_tension_n: float
    projectile_mass_kg: float
    projectile_inertia_local_kg_m2: Vec3
    projectile_area_m2: float
    projectile_cd: float
    projectile_rotational_drag_n_m_s_per_rad: float
    projectile_alignment_stiffness_n_m_per_rad: float
    projectile_alignment_damping_n_m_s_per_rad: float
    total_tether_length_m: float
    tether_linear_density_kg_per_m: float
    tether_diameter_m: float
    tether_cd: float
    tether_stiffness_n_per_m: float
    tether_damping_n_s_per_m: float
    guide_drag_n: float
    payout_damping_n_s_per_m: float
    payout_equivalent_mass_kg: float
    capstan_radius_m: float
    gravity_m_per_s2: float
    air_density_kg_per_m3: float
    wind_unrotated_m_per_s: Vec3
    physics_dt_s: float
    output_interval_s: float
    maximum_duration_s: float
    gates: dict[str, float]
    cases: tuple[Case, ...]

    def __post_init__(self) -> None:
        positive = (
            self.dual_body_base_mass_kg,
            self.single_body_base_mass_kg,
            *self.body_inertia_local_kg_m2,
            self.projectile_radius_m,
            self.projectile_exit_speed_m_per_s,
            self.deployed_exit_length_m,
            self.projectile_mass_kg,
            *self.projectile_inertia_local_kg_m2,
            self.projectile_area_m2,
            self.projectile_cd,
            self.total_tether_length_m,
            self.tether_linear_density_kg_per_m,
            self.tether_diameter_m,
            self.tether_stiffness_n_per_m,
            self.payout_equivalent_mass_kg,
            self.capstan_radius_m,
            self.physics_dt_s,
            self.output_interval_s,
            self.maximum_duration_s,
        )
        if any(value <= 0.0 for value in positive):
            raise AnchorA5Error("positive masses, dimensions and solver values are required")
        ratio = self.output_interval_s / self.physics_dt_s
        if abs(ratio - round(ratio)) > 1e-9:
            raise AnchorA5Error("physics step must divide output interval")
        if self.deployed_exit_length_m >= self.total_tether_length_m:
            raise AnchorA5Error("muzzle-exit line length must leave stored tether")
        reference_projectile_speed = self.payout_exit_speed_m_per_s + self.recoil_exit_speed_m_per_s
        if abs(self.projectile_exit_speed_m_per_s - reference_projectile_speed) > 1e-6:
            raise AnchorA5Error(
                "A1 muzzle-exit speeds must satisfy projectile = guide recoil + relative payout"
            )


@dataclass(frozen=True)
class Sample:
    time_s: float
    body_x_m: float
    body_y_m: float
    body_z_m: float
    body_vx_m_per_s: float
    body_vy_m_per_s: float
    body_vz_m_per_s: float
    body_qw: float
    body_qx: float
    body_qy: float
    body_qz: float
    body_wx_rad_per_s: float
    body_wy_rad_per_s: float
    body_wz_rad_per_s: float
    body_rotation_rad: float
    quaternion_norm_error: float
    left_state: str
    left_x_m: float
    left_y_m: float
    left_z_m: float
    left_vx_m_per_s: float
    left_vy_m_per_s: float
    left_vz_m_per_s: float
    left_tether_length_m: float
    left_payout_speed_m_per_s: float
    left_chord_m: float
    left_tension_n: float
    left_target_gap_m: float
    right_state: str
    right_x_m: float
    right_y_m: float
    right_z_m: float
    right_vx_m_per_s: float
    right_vy_m_per_s: float
    right_vz_m_per_s: float
    right_tether_length_m: float
    right_payout_speed_m_per_s: float
    right_chord_m: float
    right_tension_n: float
    right_target_gap_m: float


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[Sample, ...]
    events: tuple[dict[str, float | str], ...]
    summary: dict[str, Any]


@dataclass
class _SideRuntime:
    side: str
    enabled: bool
    status: str
    terminal_state: str = ""
    contact_time_s: float = math.inf
    completion_time_s: float = math.inf
    contact_position_m: Vec3 = (0.0, 0.0, 0.0)
    contact_velocity_m_per_s: Vec3 = (0.0, 0.0, 0.0)
    contact_normal_speed_m_per_s: float = 0.0
    contact_incidence_rad: float = 0.0
    contact_alignment_rad: float = 0.0
    contact_lateral_offset_m: float = 0.0
    contact_vertical_offset_m: float = 0.0
    contact_geometry_eligible: bool = False
    contact_paid_length_m: float = 0.0
    contact_payout_speed_m_per_s: float = 0.0
    contact_tension_n: float = 0.0
    contact_effective_mass_kg: float = 0.0
    contact_projectile_quaternion: Quat = (1.0, 0.0, 0.0, 0.0)
    contact_projectile_angular_velocity_rad_per_s: Vec3 = (0.0, 0.0, 0.0)
    contact_guide_position_m: Vec3 = (0.0, 0.0, 0.0)
    contact_guide_velocity_m_per_s: Vec3 = (0.0, 0.0, 0.0)
    contact_projectile_momentum_magnitude_n_s: float = 0.0
    peak_a3_contact_force_n: float = 0.0
    peak_a3_keeper_force_n: float = 0.0
    final_paid_length_m: float = 0.0
    final_payout_speed_m_per_s: float = 0.0
    final_free_slack_m: float = 0.0
    handoff_chord_m: float = 0.0
    post_summary: dict[str, Any] | None = None


def load_anchor_a5_scenario(path: str | Path) -> Scenario:
    scenario_path = Path(path).resolve()
    data = _json(scenario_path)
    if not str(data.get("stage_08b_status", "")).startswith("approved"):
        raise AnchorA5Error("approved Stage 8B development gate is required")
    root = scenario_path.parent.parent
    deps = data["dependencies"]
    dep_paths = {name: (root / relative).resolve() for name, relative in deps.items()}
    a2_summary = _json(dep_paths["anchor_a2_summary"])
    a3_summary = _json(dep_paths["anchor_a3_summary"])
    a4_summary = _json(dep_paths["anchor_a4_summary"])
    stage08b_summary = _json(dep_paths["stage_08b_summary"])
    if not all(a2_summary.get("acceptance", {}).values()):
        raise AnchorA5Error("A2 dependency is not accepted")
    if not all(a3_summary.get("acceptance", {}).values()):
        raise AnchorA5Error("A3 dependency is not accepted")
    if not all(a4_summary.get("acceptance", {}).values()):
        raise AnchorA5Error("A4 dependency is not accepted")
    if not all(stage08b_summary.get("acceptance", {}).values()):
        raise AnchorA5Error("Stage 8B dependency is not accepted")
    a3 = load_anchor_a3_scenario(dep_paths["anchor_a3_scenario"])
    body = data["recoil_body"]
    geometry = data["launcher_and_receiver_geometry"]
    handoff = data["a1_muzzle_exit_handoff"]
    projectile = data["projectile"]
    tether = data["reduced_tether"]
    environment = data["environment"]
    solver = data["solver"]
    defaults = {
        "left_guide": _v(geometry, "left_guide_body_local", "m"),
        "right_guide": _v(geometry, "right_guide_body_local", "m"),
        "left_receiver": _v(geometry, "left_receiver_center_world_unrotated", "m"),
        "right_receiver": _v(geometry, "right_receiver_center_world_unrotated", "m"),
        "wind": _v(environment, "wind_world_unrotated", "m_per_s"),
        "length": _m(tether, "total_length_each", "m"),
    }
    cases: list[Case] = []
    for name, overrides in data["cases"].items():
        cases.append(Case(
            name=name,
            left_enabled=bool(overrides.get("left_enabled", True)),
            right_enabled=bool(overrides.get("right_enabled", True)),
            left_launch_time_s=float(overrides.get("left_launch_time_s", 0.0)),
            right_launch_time_s=float(overrides.get("right_launch_time_s", 0.30)),
            left_guide_local_m=tuple(float(v) for v in overrides.get("left_guide_body_local_m", defaults["left_guide"])),  # type: ignore[arg-type]
            right_guide_local_m=tuple(float(v) for v in overrides.get("right_guide_body_local_m", defaults["right_guide"])),  # type: ignore[arg-type]
            left_receiver_unrotated_m=tuple(float(v) for v in overrides.get("left_receiver_center_world_unrotated_m", defaults["left_receiver"])),  # type: ignore[arg-type]
            right_receiver_unrotated_m=tuple(float(v) for v in overrides.get("right_receiver_center_world_unrotated_m", defaults["right_receiver"])),  # type: ignore[arg-type]
            left_launch_yaw_error_rad=math.radians(float(overrides.get("left_launch_yaw_error_deg", 0.0))),
            right_launch_yaw_error_rad=math.radians(float(overrides.get("right_launch_yaw_error_deg", 0.0))),
            left_launch_pitch_error_rad=math.radians(float(overrides.get("left_launch_pitch_error_deg", 0.0))),
            right_launch_pitch_error_rad=math.radians(float(overrides.get("right_launch_pitch_error_deg", 0.0))),
            left_target_yaw_rad=math.radians(float(overrides.get("left_target_yaw_deg", 0.0))),
            right_target_yaw_rad=math.radians(float(overrides.get("right_target_yaw_deg", 0.0))),
            left_keeper_enabled=bool(overrides.get("left_keeper_enabled", True)),
            right_keeper_enabled=bool(overrides.get("right_keeper_enabled", True)),
            left_total_tether_length_m=float(overrides.get("left_total_tether_length_m", defaults["length"])),
            right_total_tether_length_m=float(overrides.get("right_total_tether_length_m", defaults["length"])),
            left_misfire=bool(overrides.get("left_misfire", False)),
            right_misfire=bool(overrides.get("right_misfire", False)),
            world_yaw_rad=math.radians(float(overrides.get("world_yaw_deg", 0.0))),
            wind_unrotated_m_per_s=tuple(float(v) for v in overrides.get("wind_world_unrotated_m_per_s", defaults["wind"])),  # type: ignore[arg-type]
            body_rotation_locked=bool(overrides.get("body_rotation_locked", False)),
            single_side_mass_reduction=bool(overrides.get("single_side_mass_reduction", False)),
        ))
    return Scenario(
        scenario_id=str(data["scenario_id"]),
        root=root,
        a2_scenario_path=dep_paths["anchor_a2_scenario"],
        a2_summary_path=dep_paths["anchor_a2_summary"],
        a3_scenario_path=dep_paths["anchor_a3_scenario"],
        a3_summary_path=dep_paths["anchor_a3_summary"],
        a4_summary_path=dep_paths["anchor_a4_summary"],
        stage08b_summary_path=dep_paths["stage_08b_summary"],
        a2_summary=a2_summary,
        a3_summary=a3_summary,
        a4_summary=a4_summary,
        stage08b_summary=stage08b_summary,
        a3=a3,
        reference_body_position_m=_v(body, "reference_com_world", "m"),
        dual_body_base_mass_kg=_m(body, "mass_excluding_two_projectiles_and_tethers", "kg"),
        single_body_base_mass_kg=_m(body, "single_side_a2_reduction_mass_excluding_projectile_and_tether", "kg"),
        body_inertia_local_kg_m2=_v(body, "principal_inertia", "kg_m2"),
        translation_support_stiffness_n_per_m=_m(body, "translation_support_stiffness", "N_per_m"),
        translation_support_damping_n_s_per_m=_m(body, "translation_support_damping", "N_s_per_m"),
        rotation_support_stiffness_n_m_per_rad=_m(body, "rotation_support_stiffness", "N_m_per_rad"),
        rotation_support_damping_n_m_s_per_rad=_m(body, "rotation_support_damping", "N_m_s_per_rad"),
        left_guide_local_m=defaults["left_guide"],
        right_guide_local_m=defaults["right_guide"],
        left_receiver_unrotated_m=defaults["left_receiver"],
        right_receiver_unrotated_m=defaults["right_receiver"],
        receiver_normal_unrotated=unit(_v(geometry, "baseline_receiver_outward_normal_unrotated", "one")),
        launch_elevation_rad=math.radians(_m(geometry, "baseline_elevation_above_horizontal", "deg")),
        projectile_radius_m=_m(geometry, "projectile_collision_radius", "m"),
        throat_half_width_m=_m(geometry, "receiver_throat_half_width", "m"),
        throat_half_height_m=_m(geometry, "receiver_throat_half_height", "m"),
        maximum_incidence_rad=math.radians(_m(geometry, "maximum_incidence_from_receiver_normal", "deg")),
        maximum_alignment_rad=math.radians(_m(geometry, "maximum_projectile_axis_misalignment", "deg")),
        projectile_exit_speed_m_per_s=_m(handoff, "projectile_speed", "m_per_s"),
        payout_exit_speed_m_per_s=_m(handoff, "relative_payout_speed", "m_per_s"),
        deployed_exit_length_m=_m(handoff, "deployed_tether_length", "m"),
        recoil_exit_displacement_m=_m(handoff, "recoil_displacement_along_launch_axis", "m"),
        recoil_exit_speed_m_per_s=_m(handoff, "recoil_speed_along_launch_axis", "m_per_s"),
        exit_tether_tension_n=_m(handoff, "projectile_tether_tension", "N"),
        projectile_mass_kg=_m(projectile, "mass", "kg"),
        projectile_inertia_local_kg_m2=_v(projectile, "principal_inertia", "kg_m2"),
        projectile_area_m2=_m(projectile, "reference_area", "m2"),
        projectile_cd=_m(projectile, "drag_coefficient", "one"),
        projectile_rotational_drag_n_m_s_per_rad=_m(projectile, "rotational_drag", "N_m_s_per_rad"),
        projectile_alignment_stiffness_n_m_per_rad=_m(projectile, "aerodynamic_alignment_stiffness", "N_m_per_rad"),
        projectile_alignment_damping_n_m_s_per_rad=_m(projectile, "aerodynamic_alignment_damping", "N_m_s_per_rad"),
        total_tether_length_m=defaults["length"],
        tether_linear_density_kg_per_m=_m(tether, "linear_density", "kg_per_m"),
        tether_diameter_m=_m(tether, "diameter", "m"),
        tether_cd=_m(tether, "normal_drag_coefficient", "one"),
        tether_stiffness_n_per_m=_m(tether, "axial_stiffness", "N_per_m"),
        tether_damping_n_s_per_m=_m(tether, "axial_damping", "N_s_per_m"),
        guide_drag_n=_m(tether, "constant_guide_drag", "N"),
        payout_damping_n_s_per_m=_m(tether, "payout_path_damping", "N_s_per_m"),
        payout_equivalent_mass_kg=_m(tether, "open_output_equivalent_mass", "kg"),
        capstan_radius_m=_m(tether, "capstan_radius", "m"),
        gravity_m_per_s2=_m(environment, "gravity", "m_per_s2"),
        air_density_kg_per_m3=_m(environment, "air_density", "kg_per_m3"),
        wind_unrotated_m_per_s=defaults["wind"],
        physics_dt_s=_m(solver, "physics_time_step", "s"),
        output_interval_s=_m(solver, "output_interval", "s"),
        maximum_duration_s=_m(solver, "maximum_duration", "s"),
        gates={key: float(value) for key, value in data["development_gates"].items()},
        cases=tuple(cases),
    )


BODY_P, BODY_V, BODY_Q, BODY_W = 0, 3, 6, 10
LEFT, RIGHT = 13, 28
SIDE_P, SIDE_V, SIDE_Q, SIDE_W, SIDE_L, SIDE_LV = 0, 3, 6, 10, 13, 14
STATE_SIZE = 43


def _vec(y: tuple[float, ...], start: int) -> Vec3:
    return y[start], y[start + 1], y[start + 2]


def _quat(y: tuple[float, ...], start: int) -> Quat:
    return y[start], y[start + 1], y[start + 2], y[start + 3]


def _put(values: list[float], start: int, data: tuple[float, ...]) -> None:
    values[start:start + len(data)] = data


def _offset(side: str) -> int:
    return LEFT if side == "left" else RIGHT


def _guide_local(case: Case, side: str) -> Vec3:
    return case.left_guide_local_m if side == "left" else case.right_guide_local_m


def _receiver(case: Case, side: str) -> Vec3:
    base = case.left_receiver_unrotated_m if side == "left" else case.right_receiver_unrotated_m
    return rotate_about_y(base, case.world_yaw_rad)


def _target_frame(s: Scenario, case: Case, side: str) -> tuple[Vec3, Vec3, Vec3, Vec3]:
    extra = case.left_target_yaw_rad if side == "left" else case.right_target_yaw_rad
    normal = rotate_about_y(s.receiver_normal_unrotated, case.world_yaw_rad + extra)
    up = (0.0, 1.0, 0.0)
    lateral = unit(cross(normal, up))
    return _receiver(case, side), unit(normal), lateral, up


def _launch_axis_local(s: Scenario, case: Case, side: str) -> Vec3:
    guide = _guide_local(case, side)
    receiver = case.left_receiver_unrotated_m if side == "left" else case.right_receiver_unrotated_m
    yaw = math.atan2(receiver[0] - guide[0], receiver[2] - guide[2])
    yaw += case.left_launch_yaw_error_rad if side == "left" else case.right_launch_yaw_error_rad
    elevation = s.launch_elevation_rad + (case.left_launch_pitch_error_rad if side == "left" else case.right_launch_pitch_error_rad)
    horizontal = math.cos(elevation)
    return unit((math.sin(yaw) * horizontal, math.sin(elevation), math.cos(yaw) * horizontal))


def _body_reference_quaternion(case: Case) -> Quat:
    return quat_from_axis_angle((0.0, 1.0, 0.0), case.world_yaw_rad)


def _initial_state(s: Scenario, case: Case) -> tuple[float, ...]:
    values = [0.0] * STATE_SIZE
    _put(values, BODY_P, s.reference_body_position_m)
    _put(values, BODY_Q, _body_reference_quaternion(case))
    _put(values, LEFT + SIDE_Q, (1.0, 0.0, 0.0, 0.0))
    _put(values, RIGHT + SIDE_Q, (1.0, 0.0, 0.0, 0.0))
    return tuple(values)


def _normalize_state(y: tuple[float, ...], runtimes: dict[str, _SideRuntime]) -> tuple[float, ...]:
    values = list(y)
    _put(values, BODY_Q, quat_normalize(_quat(y, BODY_Q)))
    for side in ("left", "right"):
        if runtimes[side].status not in {"DISABLED", "WAITING", "MISFIRE"}:
            off = _offset(side)
            _put(values, off + SIDE_Q, quat_normalize(_quat(y, off + SIDE_Q)))
            values[off + SIDE_LV] = max(0.0, values[off + SIDE_LV])
    return tuple(values)


def _side_total_length(case: Case, side: str) -> float:
    return case.left_total_tether_length_m if side == "left" else case.right_total_tether_length_m


def _body_mass(s: Scenario, case: Case, y: tuple[float, ...], runtimes: dict[str, _SideRuntime]) -> float:
    base = s.single_body_base_mass_kg if case.single_side_mass_reduction else s.dual_body_base_mass_kg
    for side in ("left", "right"):
        runtime = runtimes[side]
        if not runtime.enabled:
            continue
        off = _offset(side)
        total_line_mass = s.tether_linear_density_kg_per_m * _side_total_length(case, side)
        if runtime.status in {"WAITING", "MISFIRE"}:
            base += s.projectile_mass_kg + total_line_mass
        else:
            deployed = max(0.0, y[off + SIDE_L])
            base += s.tether_linear_density_kg_per_m * max(_side_total_length(case, side) - deployed, 0.0)
            base += 0.5 * s.tether_linear_density_kg_per_m * deployed
    return base


def _side_diagnostics(
    s: Scenario,
    case: Case,
    side: str,
    y: tuple[float, ...],
    runtime: _SideRuntime,
) -> dict[str, Any]:
    off = _offset(side)
    bp, bv, bq, bw = _vec(y, BODY_P), _vec(y, BODY_V), _quat(y, BODY_Q), _vec(y, BODY_W)
    local = _guide_local(case, side)
    arm = rotate(bq, local)
    guide = add(bp, arm)
    guide_v = add(bv, cross(bw, arm))
    p, v = _vec(y, off + SIDE_P), _vec(y, off + SIDE_V)
    delta = sub(p, guide)
    chord = max(norm(delta), 1e-12)
    direction = scale(delta, 1.0 / chord)
    radial_v = dot(sub(v, guide_v), direction)
    rest, rest_v = y[off + SIDE_L], y[off + SIDE_LV]
    extension = chord - rest
    tension = 0.0
    if runtime.status == "FLIGHT" and extension > 0.0:
        tension = max(0.0, s.tether_stiffness_n_per_m * extension + s.tether_damping_n_s_per_m * (radial_v - rest_v))
    target, normal, lateral, up = _target_frame(s, case, side)
    relative_target = sub(p, target)
    gap = dot(relative_target, normal) - s.projectile_radius_m
    return {
        "guide": guide,
        "guide_v": guide_v,
        "arm": arm,
        "position": p,
        "velocity": v,
        "direction": direction,
        "chord": chord,
        "radial_v": radial_v,
        "extension": extension,
        "tension": tension,
        "target": target,
        "normal": normal,
        "lateral": lateral,
        "up": up,
        "gap": gap,
    }


def _dynamics(
    s: Scenario,
    case: Case,
    y: tuple[float, ...],
    runtimes: dict[str, _SideRuntime],
) -> tuple[tuple[float, ...], dict[str, dict[str, Any]]]:
    derivative = [0.0] * STATE_SIZE
    bp, bv, bq, bw = _vec(y, BODY_P), _vec(y, BODY_V), _quat(y, BODY_Q), _vec(y, BODY_W)
    body_force = add(scale(sub(bp, s.reference_body_position_m), -s.translation_support_stiffness_n_per_m), scale(bv, -s.translation_support_damping_n_s_per_m))
    reference_q = _body_reference_quaternion(case)
    relative_rotation = quat_rotation_vector(quat_mul(quat_conjugate(reference_q), bq))
    body_torque = add(
        rotate(reference_q, scale(relative_rotation, -s.rotation_support_stiffness_n_m_per_rad)),
        scale(bw, -s.rotation_support_damping_n_m_s_per_rad),
    )
    wind = rotate_about_y(case.wind_unrotated_m_per_s, case.world_yaw_rad)
    diagnostics: dict[str, dict[str, Any]] = {}
    for side in ("left", "right"):
        runtime = runtimes[side]
        d = _side_diagnostics(s, case, side, y, runtime)
        diagnostics[side] = d
        if runtime.status != "FLIGHT":
            continue
        off = _offset(side)
        p, v, pq, pw = _vec(y, off + SIDE_P), _vec(y, off + SIDE_V), _quat(y, off + SIDE_Q), _vec(y, off + SIDE_W)
        rest, rest_v = y[off + SIDE_L], y[off + SIDE_LV]
        deployed_mass = s.tether_linear_density_kg_per_m * max(rest, 0.0)
        projectile_mass = s.projectile_mass_kg + 0.5 * deployed_mass
        relative_air = sub(v, wind)
        air_speed = norm(relative_air)
        drag_scale = 0.5 * s.air_density_kg_per_m3 * s.projectile_cd * s.projectile_area_m2 * air_speed
        projectile_drag = scale(relative_air, -drag_scale)
        midpoint_velocity = sub(scale(add(v, d["guide_v"]), 0.5), wind)
        axial_midpoint = dot(midpoint_velocity, d["direction"])
        normal_velocity = sub(midpoint_velocity, scale(d["direction"], axial_midpoint))
        normal_speed = norm(normal_velocity)
        tether_drag_scale = 0.5 * s.air_density_kg_per_m3 * s.tether_cd * s.tether_diameter_m * max(rest, 0.0) * normal_speed
        tether_drag = scale(normal_velocity, -tether_drag_scale)
        tether_force_projectile = scale(d["direction"], -d["tension"])
        projectile_force = add(add(projectile_drag, scale(tether_drag, 0.5)), tether_force_projectile)
        projectile_force = add(projectile_force, (0.0, -projectile_mass * s.gravity_m_per_s2, 0.0))
        projectile_acceleration = scale(projectile_force, 1.0 / projectile_mass)
        _put(derivative, off + SIDE_P, v)
        _put(derivative, off + SIDE_V, projectile_acceleration)
        _put(derivative, off + SIDE_Q, quat_derivative_world(pq, pw))
        inertia_world = diagonal_world(pq, s.projectile_inertia_local_kg_m2)
        projectile_axis = rotate(pq, (1.0, 0.0, 0.0))
        velocity_direction = unit(relative_air) if air_speed > 1e-9 else projectile_axis
        alignment_axis = cross(projectile_axis, velocity_direction)
        alignment_torque = scale(alignment_axis, s.projectile_alignment_stiffness_n_m_per_rad)
        rotational_damping = scale(pw, -(s.projectile_rotational_drag_n_m_s_per_rad + s.projectile_alignment_damping_n_m_s_per_rad))
        angular_rhs = sub(add(alignment_torque, rotational_damping), cross(pw, mat_vec(inertia_world, pw)))
        _put(derivative, off + SIDE_W, mat_vec(diagonal_world_inverse(pq, s.projectile_inertia_local_kg_m2), angular_rhs))
        derivative[off + SIDE_L] = rest_v
        if rest_v > 0.0 or d["tension"] > s.guide_drag_n:
            rest_acceleration = (d["tension"] - s.guide_drag_n - s.payout_damping_n_s_per_m * rest_v) / s.payout_equivalent_mass_kg
        else:
            rest_acceleration = max(0.0, (d["tension"] - s.guide_drag_n) / s.payout_equivalent_mass_kg)
        derivative[off + SIDE_LV] = rest_acceleration
        guide_force = add(scale(d["direction"], d["tension"]), scale(tether_drag, 0.5))
        body_force = add(body_force, guide_force)
        body_torque = add(body_torque, cross(d["arm"], guide_force))
        d["projectile_drag"] = projectile_drag
        d["tether_drag"] = tether_drag
    body_mass = _body_mass(s, case, y, runtimes)
    _put(derivative, BODY_P, bv)
    _put(derivative, BODY_V, scale(body_force, 1.0 / body_mass))
    if not case.body_rotation_locked:
        _put(derivative, BODY_Q, quat_derivative_world(bq, bw))
        inertia_world = diagonal_world(bq, s.body_inertia_local_kg_m2)
        angular_rhs = sub(body_torque, cross(bw, mat_vec(inertia_world, bw)))
        _put(derivative, BODY_W, mat_vec(diagonal_world_inverse(bq, s.body_inertia_local_kg_m2), angular_rhs))
    return tuple(derivative), diagnostics


def _rk4_step(s: Scenario, case: Case, y: tuple[float, ...], runtimes: dict[str, _SideRuntime], dt: float) -> tuple[float, ...]:
    def shifted(base: tuple[float, ...], derivative: tuple[float, ...], factor: float) -> tuple[float, ...]:
        return _normalize_state(tuple(base[i] + factor * derivative[i] for i in range(STATE_SIZE)), runtimes)
    k1 = _dynamics(s, case, y, runtimes)[0]
    k2 = _dynamics(s, case, shifted(y, k1, dt / 2.0), runtimes)[0]
    k3 = _dynamics(s, case, shifted(y, k2, dt / 2.0), runtimes)[0]
    k4 = _dynamics(s, case, shifted(y, k3, dt), runtimes)[0]
    updated = tuple(y[i] + dt * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]) / 6.0 for i in range(STATE_SIZE))
    values = list(_normalize_state(updated, runtimes))
    for side in ("left", "right"):
        off = _offset(side)
        total = _side_total_length(case, side)
        if values[off + SIDE_L] >= total:
            values[off + SIDE_L] = total
            values[off + SIDE_LV] = 0.0
    return tuple(values)


def _launch_group(
    s: Scenario,
    case: Case,
    sides: list[str],
    y: tuple[float, ...],
    runtimes: dict[str, _SideRuntime],
    time_s: float,
    events: list[dict[str, float | str]],
) -> tuple[float, ...]:
    """Apply simultaneous muzzle-exit handoffs from one common body state."""
    values = list(y)
    bq = _quat(y, BODY_Q)
    body_position = _vec(y, BODY_P)
    body_velocity_before = _vec(y, BODY_V)
    body_velocity = body_velocity_before
    angular_impulse_total = (0.0, 0.0, 0.0)
    launch_data: dict[str, tuple[Vec3, Vec3]] = {}
    successful: list[str] = []
    for side in sides:
        runtime = runtimes[side]
        misfire = case.left_misfire if side == "left" else case.right_misfire
        if misfire:
            runtime.status = "MISFIRE"
            runtime.terminal_state = "MISFIRE"
            events.append({"event": f"{side}_muzzle_exit_not_detected", "time_s": time_s})
            continue
        axis = rotate(bq, _launch_axis_local(s, case, side))
        arm = rotate(bq, _guide_local(case, side))
        # The A1 recoil displacement belongs to the omitted launch stroke.  It
        # is retained only in the dedicated single-side A2 reduction.  Applying
        # it as an instantaneous global COM position jump during a later shot
        # would create an artificial extension impulse in the already-deployed
        # opposite line.
        if case.single_side_mass_reduction:
            body_position = add(body_position, scale(axis, s.recoil_exit_displacement_m))
        delta_velocity = scale(axis, s.recoil_exit_speed_m_per_s)
        body_velocity = add(body_velocity, delta_velocity)
        if not case.body_rotation_locked:
            base_mass = s.single_body_base_mass_kg if case.single_side_mass_reduction else s.dual_body_base_mass_kg
            total_line_mass = s.tether_linear_density_kg_per_m * _side_total_length(case, side)
            impulse = scale(delta_velocity, base_mass + s.projectile_mass_kg + total_line_mass)
            angular_impulse = cross(arm, impulse)
            angular_impulse_total = add(angular_impulse_total, angular_impulse)
        launch_data[side] = axis, arm
        successful.append(side)
    _put(values, BODY_P, body_position)
    _put(values, BODY_V, body_velocity)
    if not case.body_rotation_locked and successful:
        delta_w = mat_vec(diagonal_world_inverse(bq, s.body_inertia_local_kg_m2), angular_impulse_total)
        _put(values, BODY_W, add(_vec(y, BODY_W), delta_w))
    body_omega = _vec(tuple(values), BODY_W)
    for side in successful:
        runtime = runtimes[side]
        axis, arm = launch_data[side]
        guide = add(body_position, arm)
        guide_velocity = add(body_velocity, cross(body_omega, arm))
        off = _offset(side)
        _put(values, off + SIDE_P, add(guide, scale(axis, s.deployed_exit_length_m)))
        # A1's payout speed is guide-relative: in the planar reference case,
        # v_projectile = v_guide_after_recoil + v_payout.  Carrying the same
        # relation into 3D prevents a moving/rotating guide from injecting a
        # spurious line-extension step at a later launch.
        _put(values, off + SIDE_V, add(guide_velocity, scale(axis, s.payout_exit_speed_m_per_s)))
        _put(values, off + SIDE_Q, _quat_from_x_axis(axis))
        _put(values, off + SIDE_W, (0.0, 0.0, 0.0))
        values[off + SIDE_L] = s.deployed_exit_length_m - s.exit_tether_tension_n / s.tether_stiffness_n_per_m
        values[off + SIDE_LV] = s.payout_exit_speed_m_per_s
        runtime.status = "FLIGHT"
        events.append({"event": f"{side}_a1_muzzle_exit_handoff", "time_s": time_s})
    return _normalize_state(tuple(values), runtimes)


def _interpolate_state(a: tuple[float, ...], b: tuple[float, ...], fraction: float, runtimes: dict[str, _SideRuntime]) -> tuple[float, ...]:
    return _normalize_state(tuple(x + fraction * (z - x) for x, z in zip(a, b)), runtimes)


def _contact_fraction(s: Scenario, case: Case, side: str, old: tuple[float, ...], new: tuple[float, ...], runtime: _SideRuntime) -> float | None:
    old_gap = float(_side_diagnostics(s, case, side, old, runtime)["gap"])
    new_gap = float(_side_diagnostics(s, case, side, new, runtime)["gap"])
    if old_gap > 0.0 and new_gap <= 0.0:
        return old_gap / max(old_gap - new_gap, 1e-15)
    return None


def _process_contact(
    s: Scenario,
    case: Case,
    side: str,
    y: tuple[float, ...],
    runtime: _SideRuntime,
    contact_time_s: float,
    events: list[dict[str, float | str]],
) -> tuple[float, ...]:
    d = _side_diagnostics(s, case, side, y, runtime)
    off = _offset(side)
    velocity = _vec(y, off + SIDE_V)
    speed = max(norm(velocity), 1e-12)
    normal_speed = max(0.0, -dot(velocity, d["normal"]))
    tangential_velocity = sub(velocity, scale(d["normal"], dot(velocity, d["normal"])))
    incidence = math.acos(_clamp(normal_speed / speed, -1.0, 1.0))
    projectile_axis = rotate(_quat(y, off + SIDE_Q), (1.0, 0.0, 0.0))
    alignment = math.acos(_clamp(dot(projectile_axis, scale(d["normal"], -1.0)), -1.0, 1.0))
    relative = sub(d["position"], d["target"])
    lateral_offset = dot(relative, d["lateral"])
    vertical_offset = dot(relative, d["up"])
    geometry_eligible = (
        abs(lateral_offset) <= s.throat_half_width_m
        and abs(vertical_offset) <= s.throat_half_height_m
        and incidence <= s.maximum_incidence_rad
        and alignment <= s.maximum_alignment_rad
    )
    deployed_mass = s.tether_linear_density_kg_per_m * max(y[off + SIDE_L], 0.0)
    effective_mass = s.projectile_mass_kg + 0.5 * deployed_mass

    runtime.contact_time_s = contact_time_s
    runtime.contact_position_m = d["position"]
    runtime.contact_velocity_m_per_s = velocity
    runtime.contact_normal_speed_m_per_s = normal_speed
    runtime.contact_incidence_rad = incidence
    runtime.contact_alignment_rad = alignment
    runtime.contact_lateral_offset_m = lateral_offset
    runtime.contact_vertical_offset_m = vertical_offset
    runtime.contact_geometry_eligible = geometry_eligible
    runtime.contact_paid_length_m = y[off + SIDE_L]
    runtime.contact_payout_speed_m_per_s = y[off + SIDE_LV]
    runtime.contact_tension_n = float(d["tension"])
    runtime.contact_effective_mass_kg = effective_mass
    runtime.contact_projectile_quaternion = _quat(y, off + SIDE_Q)
    runtime.contact_projectile_angular_velocity_rad_per_s = _vec(y, off + SIDE_W)
    runtime.contact_guide_position_m = d["guide"]
    runtime.contact_guide_velocity_m_per_s = d["guide_v"]
    runtime.contact_projectile_momentum_magnitude_n_s = effective_mass * norm(velocity)
    runtime.final_paid_length_m = y[off + SIDE_L]
    runtime.final_payout_speed_m_per_s = y[off + SIDE_LV]
    runtime.handoff_chord_m = float(d["chord"])
    runtime.final_free_slack_m = max(0.0, runtime.final_paid_length_m - runtime.handoff_chord_m)
    events.append({"event": f"{side}_receiver_first_contact", "time_s": contact_time_s})

    if not geometry_eligible:
        # A5 can classify the 3D entry as outside the declared receiver window,
        # but it has no wall/receiver-surround contact law.  Ending this side is
        # more honest than freezing it and pretending to know the rebound.
        runtime.status = "GEOMETRY_REJECTED_CONTACT_RESPONSE_UNMODELED"
        runtime.terminal_state = runtime.status
        runtime.completion_time_s = contact_time_s
        events.append({"event": f"{side}_receiver_geometry_rejected", "time_s": contact_time_s})
        return y

    baseline: A3Case = next(row for row in s.a3.cases if row.name == "nominal_engineered_receiver")
    keeper_enabled = case.left_keeper_enabled if side == "left" else case.right_keeper_enabled
    mapped = replace(
        baseline,
        name=f"a5_{case.name}_{side}",
        normal_impact_speed_m_per_s=max(normal_speed, 1e-6),
        tangential_impact_speed_m_per_s=norm(tangential_velocity),
        initial_tangential_offset_m=math.hypot(lateral_offset, vertical_offset),
        initial_orientation_deg=math.degrees(alignment),
        keeper_enabled=keeper_enabled,
        # Qualification is deliberately moved out of this detached response
        # estimate.  A5B/I2 must generate proof through the common drivetrain.
        proof_load_n=0.0,
    )
    post = simulate_a3_case(s.a3, mapped)
    runtime.status = "CAPTURE_PROCESSING"
    runtime.peak_a3_contact_force_n = float(post.summary["peak_normal_contact_force_n"])
    runtime.peak_a3_keeper_force_n = float(post.summary["peak_keeper_force_n"])
    runtime.final_paid_length_m = y[off + SIDE_L] + float(post.summary["added_slack_after_impact_m"])
    runtime.final_payout_speed_m_per_s = float(post.summary["handoff_payout_speed_m_per_s"])
    candidate_captured = bool(post.summary["captured"]) and abs(runtime.final_payout_speed_m_per_s) < 1e-9
    runtime.terminal_state = "CANDIDATE_CAPTURE_CLASSIFIED" if candidate_captured else str(post.summary["terminal_state"])
    if candidate_captured:
        classification_events = {
            "positive_keeper_closed",
            "keeper_bearing_contact",
            "output_payout_stopped",
        }
        classification_time = max(
            float(event["time_s"])
            for event in post.events
            if str(event["event"]) in classification_events
        )
        runtime.completion_time_s = contact_time_s + classification_time
    else:
        runtime.completion_time_s = contact_time_s + float(post.summary["terminal_time_s"])
    runtime.post_summary = post.summary
    for event in post.events[1:]:
        events.append({"event": f"{side}_a3_{event['event']}", "time_s": contact_time_s + float(event["time_s"])})
    values = list(y)
    _put(values, off + SIDE_V, (0.0, 0.0, 0.0))
    _put(values, off + SIDE_W, (0.0, 0.0, 0.0))
    values[off + SIDE_LV] = 0.0
    return tuple(values)


def _complete_side(
    s: Scenario,
    case: Case,
    side: str,
    y: tuple[float, ...],
    runtime: _SideRuntime,
    time_s: float,
    events: list[dict[str, float | str]],
) -> tuple[float, ...]:
    values = list(y)
    off = _offset(side)
    values[off + SIDE_L] = min(runtime.final_paid_length_m, _side_total_length(case, side))
    values[off + SIDE_LV] = runtime.final_payout_speed_m_per_s
    runtime.status = runtime.terminal_state
    d = _side_diagnostics(s, case, side, tuple(values), runtime)
    runtime.handoff_chord_m = float(d["chord"])
    runtime.final_free_slack_m = max(0.0, runtime.final_paid_length_m - runtime.handoff_chord_m)
    events.append({"event": f"{side}_{runtime.terminal_state.lower()}", "time_s": time_s})
    return tuple(values)


def _advance_with_contact_events(
    s: Scenario,
    case: Case,
    y: tuple[float, ...],
    runtimes: dict[str, _SideRuntime],
    start_time_s: float,
    dt_s: float,
    events: list[dict[str, float | str]],
) -> tuple[float, ...]:
    """Advance one outer step without discarding post-event time.

    All receiver crossings at the earliest root (within numerical tolerance)
    are processed together.  The remaining fraction of the outer step is then
    integrated with the updated side states, eliminating the former order bias
    for mirror-symmetric simultaneous contacts.
    """
    state = y
    elapsed = 0.0
    remaining = dt_s
    for _ in range(4):
        if remaining <= 1e-15:
            break
        updated = _rk4_step(s, case, state, runtimes, remaining)
        fractions: dict[str, float] = {}
        for side in ("left", "right"):
            runtime = runtimes[side]
            if runtime.status != "FLIGHT":
                continue
            fraction = _contact_fraction(s, case, side, state, updated, runtime)
            if fraction is not None:
                fractions[side] = fraction
        if not fractions:
            return updated
        earliest = min(fractions.values())
        state = _interpolate_state(state, updated, earliest, runtimes)
        contact_time = start_time_s + elapsed + earliest * remaining
        simultaneous = [
            side for side, fraction in fractions.items()
            if abs(fraction - earliest) * remaining <= 1e-10
        ]
        for side in simultaneous:
            state = _process_contact(
                s, case, side, state, runtimes[side], contact_time, events
            )
        consumed = earliest * remaining
        elapsed += consumed
        remaining -= consumed
        if consumed <= 1e-15 and not simultaneous:
            raise AnchorA5Error("contact event advance made no progress")
    return state


def _record(s: Scenario, case: Case, y: tuple[float, ...], runtimes: dict[str, _SideRuntime], time_s: float) -> Sample:
    _, diagnostics = _dynamics(s, case, y, runtimes)
    bp, bv, bq, bw = _vec(y, BODY_P), _vec(y, BODY_V), _quat(y, BODY_Q), _vec(y, BODY_W)
    relative = quat_rotation_vector(quat_mul(quat_conjugate(_body_reference_quaternion(case)), bq))
    q_error = abs(math.sqrt(sum(v * v for v in bq)) - 1.0)
    rows: dict[str, list[Any]] = {}
    for side in ("left", "right"):
        off = _offset(side)
        pq = _quat(y, off + SIDE_Q)
        if runtimes[side].status not in {"DISABLED", "WAITING", "MISFIRE"}:
            q_error = max(q_error, abs(math.sqrt(sum(v * v for v in pq)) - 1.0))
        rows[side] = [
            runtimes[side].status,
            *_vec(y, off + SIDE_P),
            *_vec(y, off + SIDE_V),
            y[off + SIDE_L],
            y[off + SIDE_LV],
            diagnostics[side]["chord"],
            diagnostics[side]["tension"],
            diagnostics[side]["gap"],
        ]
    return Sample(
        time_s,
        *bp,
        *bv,
        *bq,
        *bw,
        norm(relative),
        q_error,
        *rows["left"],
        *rows["right"],
    )


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    dt = s.physics_dt_s if dt_s is None else dt_s
    if dt <= 0.0 or abs(s.output_interval_s / dt - round(s.output_interval_s / dt)) > 1e-9:
        raise AnchorA5Error("time step must be positive and divide the output interval")
    runtimes = {
        "left": _SideRuntime("left", case.left_enabled, "WAITING" if case.left_enabled else "DISABLED", "DISABLED" if not case.left_enabled else ""),
        "right": _SideRuntime("right", case.right_enabled, "WAITING" if case.right_enabled else "DISABLED", "DISABLED" if not case.right_enabled else ""),
    }
    y = _initial_state(s, case)
    events: list[dict[str, float | str]] = [{"event": "a5_3d_timeline_started", "time_s": 0.0}]
    samples: list[Sample] = []
    stride = round(s.output_interval_s / dt)
    steps = round(s.maximum_duration_s / dt)
    peak_tensions = {"left": 0.0, "right": 0.0}
    peak_rotation = peak_angular_speed = 0.0
    last_time = 0.0
    for index in range(steps + 1):
        time_s = index * dt
        last_time = time_s
        launching: list[str] = []
        for side in ("left", "right"):
            runtime = runtimes[side]
            launch_time = case.left_launch_time_s if side == "left" else case.right_launch_time_s
            if runtime.status == "WAITING" and time_s + 1e-12 >= launch_time:
                launching.append(side)
        if launching:
            y = _launch_group(s, case, launching, y, runtimes, time_s, events)
        for side in ("left", "right"):
            runtime = runtimes[side]
            if runtime.status == "CAPTURE_PROCESSING" and time_s + 1e-12 >= runtime.completion_time_s:
                y = _complete_side(s, case, side, y, runtime, time_s, events)
        dyn, diagnostics = _dynamics(s, case, y, runtimes)
        del dyn
        for side in ("left", "right"):
            peak_tensions[side] = max(peak_tensions[side], float(diagnostics[side]["tension"]))
        body_relative = quat_rotation_vector(quat_mul(quat_conjugate(_body_reference_quaternion(case)), _quat(y, BODY_Q)))
        peak_rotation = max(peak_rotation, norm(body_relative))
        peak_angular_speed = max(peak_angular_speed, norm(_vec(y, BODY_W)))
        if index % stride == 0 or index == steps:
            samples.append(_record(s, case, y, runtimes, time_s))
        active_done = all(runtime.status not in {"WAITING", "FLIGHT", "CAPTURE_PROCESSING"} for runtime in runtimes.values())
        if active_done and index > 0:
            break
        if index == steps:
            break
        y = _advance_with_contact_events(s, case, y, runtimes, time_s, dt, events)
        for side in ("left", "right"):
            runtime = runtimes[side]
            if runtime.status != "FLIGHT":
                continue
            off = _offset(side)
            if y[off + SIDE_L] >= _side_total_length(case, side) - 1e-12:
                runtime.status = "TETHER_LIMIT_DETECTED_NO_STOP_LOAD_MODEL"
                runtime.terminal_state = runtime.status
                events.append({"event": f"{side}_stored_tether_exhausted", "time_s": time_s + dt})
            elif y[off + SIDE_P + 1] <= s.projectile_radius_m:
                runtime.status = "GROUND_INTERSECTION"
                runtime.terminal_state = runtime.status
                events.append({"event": f"{side}_ground_intersection", "time_s": time_s + dt})
    if not samples or abs(samples[-1].time_s - last_time) > 1e-12:
        samples.append(_record(s, case, y, runtimes, last_time))
    for runtime in runtimes.values():
        if runtime.status in {"WAITING", "FLIGHT", "CAPTURE_PROCESSING"}:
            runtime.status = "TIMEOUT"
            runtime.terminal_state = "TIMEOUT"
    enabled = [runtime for runtime in runtimes.values() if runtime.enabled]
    active_capture_classified = all(
        runtime.terminal_state == "CANDIDATE_CAPTURE_CLASSIFIED"
        for runtime in enabled
    )
    dual_capture_classified = (
        case.left_enabled and case.right_enabled and active_capture_classified
    )
    summary: dict[str, Any] = {
        "case": case.name,
        "hardware_predictive": False,
        "left_terminal_state": runtimes["left"].terminal_state,
        "right_terminal_state": runtimes["right"].terminal_state,
        "active_capture_classified": active_capture_classified,
        "dual_capture_classified": dual_capture_classified,
        "i2_handoff_ready": False,
        "i2_continuity_contract_complete": False,
        "post_contact_state_is_decoupled_a3_estimate": True,
        "final_body_x_m": samples[-1].body_x_m,
        "final_body_y_m": samples[-1].body_y_m,
        "final_body_z_m": samples[-1].body_z_m,
        "peak_body_rotation_rad": peak_rotation,
        "peak_body_angular_speed_rad_per_s": peak_angular_speed,
        "peak_left_tension_n": peak_tensions["left"],
        "peak_right_tension_n": peak_tensions["right"],
        "maximum_quaternion_norm_error": max(row.quaternion_norm_error for row in samples),
    }
    for side in ("left", "right"):
        runtime = runtimes[side]
        prefix = f"{side}_"
        summary.update({
            prefix + "contact_time_s": -1.0 if not math.isfinite(runtime.contact_time_s) else runtime.contact_time_s,
            prefix + "contact_x_m": runtime.contact_position_m[0],
            prefix + "contact_y_m": runtime.contact_position_m[1],
            prefix + "contact_z_m": runtime.contact_position_m[2],
            prefix + "impact_speed_m_per_s": norm(runtime.contact_velocity_m_per_s),
            prefix + "normal_impact_speed_m_per_s": runtime.contact_normal_speed_m_per_s,
            prefix + "incidence_deg": math.degrees(runtime.contact_incidence_rad),
            prefix + "axis_alignment_deg": math.degrees(runtime.contact_alignment_rad),
            prefix + "lateral_offset_m": runtime.contact_lateral_offset_m,
            prefix + "vertical_offset_m": runtime.contact_vertical_offset_m,
            prefix + "contact_geometry_eligible": runtime.contact_geometry_eligible,
            prefix + "contact_paid_length_m": runtime.contact_paid_length_m,
            prefix + "contact_payout_speed_m_per_s": runtime.contact_payout_speed_m_per_s,
            prefix + "contact_tension_n": runtime.contact_tension_n,
            prefix + "contact_effective_mass_kg": runtime.contact_effective_mass_kg,
            prefix + "contact_projectile_quaternion_wxyz": list(runtime.contact_projectile_quaternion),
            prefix + "contact_projectile_angular_velocity_rad_per_s": list(runtime.contact_projectile_angular_velocity_rad_per_s),
            prefix + "contact_guide_position_m": list(runtime.contact_guide_position_m),
            prefix + "contact_guide_velocity_m_per_s": list(runtime.contact_guide_velocity_m_per_s),
            prefix + "contact_projectile_momentum_magnitude_n_s": runtime.contact_projectile_momentum_magnitude_n_s,
            prefix + "peak_a3_contact_force_n": runtime.peak_a3_contact_force_n,
            prefix + "peak_a3_keeper_force_n": runtime.peak_a3_keeper_force_n,
            prefix + "estimated_post_contact_paid_length_m": runtime.final_paid_length_m,
            prefix + "estimated_post_contact_chord_m": runtime.handoff_chord_m,
            prefix + "estimated_post_contact_free_slack_m": runtime.final_free_slack_m,
            prefix + "estimated_post_contact_payout_speed_m_per_s": runtime.final_payout_speed_m_per_s,
        })
    return Result(case, tuple(samples), tuple(sorted(events, key=lambda row: float(row["time_s"]))), summary)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def planar_reduction_check(s: Scenario, results: dict[str, Result]) -> dict[str, float | bool]:
    row = results["single_right_planar_a2_a3_reduction"].summary
    a2 = s.a2_summary["cases"]["nominal_33_5_degree"]
    a3 = s.a3_summary["cases"]["nominal_engineered_receiver"]
    return {
        "contact_time_difference_s": abs(float(row["right_contact_time_s"]) - float(a2["terminal_time_s"])),
        "contact_position_difference_m": math.sqrt(
            float(row["right_contact_x_m"]) ** 2
            + (float(row["right_contact_y_m"]) - float(a2["terminal_y_m"])) ** 2
            + (float(row["right_contact_z_m"]) - float(a2["terminal_x_m"])) ** 2
        ),
        "impact_speed_difference_m_per_s": abs(float(row["right_impact_speed_m_per_s"]) - float(a2["terminal_speed_m_per_s"])),
        "a3_capture_classification_matches": str(row["right_terminal_state"]) == "CANDIDATE_CAPTURE_CLASSIFIED" and bool(a3["captured"]),
    }


def coordinate_rotation_check(results: dict[str, Result]) -> dict[str, float]:
    base = results["nominal_sequential_dual_capture_3d"].summary
    rotated = results["nominal_rotated_30deg_about_vertical"].summary
    expected_body = rotate_about_y((float(base["final_body_x_m"]), float(base["final_body_y_m"]), float(base["final_body_z_m"])), math.pi / 6.0)
    actual_body = (float(rotated["final_body_x_m"]), float(rotated["final_body_y_m"]), float(rotated["final_body_z_m"]))
    expected_right = rotate_about_y((float(base["right_contact_x_m"]), float(base["right_contact_y_m"]), float(base["right_contact_z_m"])), math.pi / 6.0)
    actual_right = (float(rotated["right_contact_x_m"]), float(rotated["right_contact_y_m"]), float(rotated["right_contact_z_m"]))
    return {
        "final_body_position_difference_m": norm(sub(actual_body, expected_body)),
        "right_contact_position_difference_m": norm(sub(actual_right, expected_right)),
        "right_impact_speed_difference_m_per_s": abs(float(base["right_impact_speed_m_per_s"]) - float(rotated["right_impact_speed_m_per_s"])),
    }


def mirror_check(results: dict[str, Result]) -> dict[str, float | bool]:
    right = results["right_yaw_error_outboard_1deg"].summary
    left = results["left_yaw_error_outboard_1deg_mirror"].summary
    return {
        "terminal_states_match": str(right["right_terminal_state"]) == str(left["left_terminal_state"]),
        "contact_lateral_sum_m": abs(float(right["right_contact_x_m"]) + float(left["left_contact_x_m"])),
        "contact_height_difference_m": abs(float(right["right_contact_y_m"]) - float(left["left_contact_y_m"])),
        "contact_forward_difference_m": abs(float(right["right_contact_z_m"]) - float(left["left_contact_z_m"])),
        "impact_speed_difference_m_per_s": abs(float(right["right_impact_speed_m_per_s"]) - float(left["left_impact_speed_m_per_s"])),
    }


def convergence_check(s: Scenario, results: dict[str, Result] | None = None) -> dict[str, float]:
    case = next(row for row in s.cases if row.name == "nominal_sequential_dual_capture_3d")
    base = simulate_case(s, case) if results is None else results[case.name]
    fine = simulate_case(s, case, dt_s=s.physics_dt_s / 2.0)
    return {
        "right_contact_position_difference_m": norm((
            float(base.summary["right_contact_x_m"]) - float(fine.summary["right_contact_x_m"]),
            float(base.summary["right_contact_y_m"]) - float(fine.summary["right_contact_y_m"]),
            float(base.summary["right_contact_z_m"]) - float(fine.summary["right_contact_z_m"]),
        )),
        "peak_tension_difference_n": max(
            abs(float(base.summary["peak_left_tension_n"]) - float(fine.summary["peak_left_tension_n"])),
            abs(float(base.summary["peak_right_tension_n"]) - float(fine.summary["peak_right_tension_n"])),
        ),
    }


def geometry_gate_activity_check(s: Scenario) -> dict[str, bool]:
    """Prove each declared 3D receiver gate changes a simulation outcome."""
    yaw_case = next(row for row in s.cases if row.name == "right_yaw_error_outboard_1deg")
    target_yaw_case = next(row for row in s.cases if row.name == "right_target_yawed_30deg")
    planar_case = next(row for row in s.cases if row.name == "single_right_planar_a2_a3_reduction")
    vertical_case = replace(
        yaw_case,
        name="gate_activity_vertical",
        right_launch_yaw_error_rad=0.0,
        right_launch_pitch_error_rad=math.radians(1.0),
    )
    width = simulate_case(s, yaw_case).summary
    height = simulate_case(s, vertical_case).summary
    incidence = simulate_case(s, target_yaw_case).summary
    alignment = simulate_case(replace(s, maximum_alignment_rad=1e-9), planar_case).summary
    rejected = "GEOMETRY_REJECTED_CONTACT_RESPONSE_UNMODELED"
    return {
        "throat_half_width_changes_outcome": str(width["right_terminal_state"]) == rejected,
        "throat_half_height_changes_outcome": str(height["right_terminal_state"]) == rejected,
        "maximum_incidence_changes_outcome": str(incidence["right_terminal_state"]) == rejected,
        "maximum_alignment_changes_outcome": str(alignment["right_terminal_state"]) == rejected,
    }


def evaluate_acceptance(
    s: Scenario,
    results: dict[str, Result],
    *,
    convergence: dict[str, float] | None = None,
) -> dict[str, bool]:
    reduction = planar_reduction_check(s, results)
    rotation = coordinate_rotation_check(results)
    mirror = mirror_check(results)
    convergence = convergence_check(s, results) if convergence is None else convergence
    geometry_activity = geometry_gate_activity_check(s)
    nominal = results["nominal_sequential_dual_capture_3d"].summary
    simultaneous = results["simultaneous_symmetric_dual_capture_3d"].summary
    dynamic = [result.summary for result in results.values()]
    return {
        "approved_a2_a3_a4_and_stage08b_dependencies_are_loaded": all(s.a2_summary["acceptance"].values()) and all(s.a3_summary["acceptance"].values()) and all(s.a4_summary["acceptance"].values()) and all(s.stage08b_summary["acceptance"].values()),
        "planar_3d_flight_reduces_to_a2": float(reduction["contact_time_difference_s"]) < s.gates["planar_a2_contact_time_difference_s"] and float(reduction["contact_position_difference_m"]) < s.gates["planar_a2_contact_position_difference_m"] and float(reduction["impact_speed_difference_m_per_s"]) < s.gates["planar_a2_impact_speed_difference_m_per_s"],
        "planar_3d_capture_classification_matches_a3": bool(reduction["a3_capture_classification_matches"]),
        "nominal_independent_dual_launch_reaches_two_candidate_capture_classifications": bool(nominal["dual_capture_classified"]),
        "i2_handoff_is_explicitly_blocked_until_a5b_continuity_closure": not bool(nominal["i2_handoff_ready"]) and not bool(nominal["i2_continuity_contract_complete"]),
        "contact_snapshot_contains_actual_3d_flight_state": all(float(nominal[f"{side}_contact_paid_length_m"]) > 0.0 and len(nominal[f"{side}_contact_projectile_quaternion_wxyz"]) == 4 and len(nominal[f"{side}_contact_guide_position_m"]) == 3 for side in ("left", "right")),
        "all_four_receiver_geometry_inputs_change_outcomes": all(geometry_activity.values()),
        "simultaneous_symmetric_recoil_has_negligible_rotation": bool(simultaneous["dual_capture_classified"]) and float(simultaneous["peak_body_rotation_rad"]) < 1e-6,
        "coordinate_rotation_preserves_the_3d_solution": rotation["final_body_position_difference_m"] < s.gates["coordinate_rotation_position_difference_m"] and rotation["right_contact_position_difference_m"] < s.gates["coordinate_rotation_position_difference_m"] and rotation["right_impact_speed_difference_m_per_s"] < 0.01,
        "left_right_out_of_plane_launch_errors_are_mirrors": bool(mirror["terminal_states_match"]) and max(float(mirror["contact_lateral_sum_m"]), float(mirror["contact_height_difference_m"]), float(mirror["contact_forward_difference_m"])) < s.gates["mirror_position_difference_m"] and float(mirror["impact_speed_difference_m_per_s"]) < 0.01,
        "angled_target_does_not_silently_capture": str(results["right_target_yawed_30deg"].summary["right_terminal_state"]) != "CANDIDATE_CAPTURE_CLASSIFIED",
        "missing_keeper_does_not_capture": str(results["right_keeper_disabled"].summary["right_terminal_state"]) != "CANDIDATE_CAPTURE_CLASSIFIED",
        "short_tether_detection_and_misfire_are_explicit": str(results["right_tether_exhausted_at_5m"].summary["right_terminal_state"]) == "TETHER_LIMIT_DETECTED_NO_STOP_LOAD_MODEL" and str(results["right_launcher_misfire"].summary["right_terminal_state"]) == "MISFIRE",
        "quaternions_remain_bounded": all(float(row["maximum_quaternion_norm_error"]) < s.gates["maximum_quaternion_norm_error"] for row in dynamic),
        "time_step_refinement_is_converged": convergence["right_contact_position_difference_m"] < s.gates["time_step_contact_position_difference_m"] and convergence["peak_tension_difference_n"] < s.gates["time_step_peak_tension_difference_N"],
    }
