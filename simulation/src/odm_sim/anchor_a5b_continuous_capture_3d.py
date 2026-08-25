"""A5B continuous 3D capture, output stop and operational seat-proof coupling.

This is a reduced development model, not a personnel-lifting safety model.  It
keeps the Stage 8 articulated body, projectile, receiver, canonical cable,
output rotor and common drivetrain states on one clock through an I2 snapshot.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from . import cable_component as cable_model
from . import stage05_control as drive_model
from . import stage08a_multibody_3d as body3d
from . import stage08b_coupled_dual_winch_3d as drive_runtime_model
from .cable_component import CableComponent, load_cable_component
from .stage05_control import Scenario as DriveScenario
from .stage05_control import _battery_state, load_stage05_scenario
from .stage08b_coupled_dual_winch_3d import AxisState, update_drive_axis


Vec3 = body3d.Vec3
Quat = body3d.Quat


class AnchorA5BError(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value, actual = float(item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AnchorA5BError(f"invalid measurement {key!r}") from exc
    if actual != unit or not math.isfinite(value):
        raise AnchorA5BError(f"{key!r} must be finite and use {unit!r}")
    return value


def _v(data: dict[str, Any], key: str, unit: str) -> Vec3:
    try:
        item = data[key]
        value, actual = tuple(float(v) for v in item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AnchorA5BError(f"invalid vector {key!r}") from exc
    if actual != unit or len(value) != 3 or not all(math.isfinite(v) for v in value):
        raise AnchorA5BError(f"{key!r} must be a finite 3-vector using {unit!r}")
    return value  # type: ignore[return-value]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _finite_or_none(value: float) -> float | None:
    return value if math.isfinite(value) else None


def _quat_from_x(direction: Vec3) -> Quat:
    target = body3d.unit(direction)
    x = (1.0, 0.0, 0.0)
    cosine = _clamp(body3d.dot(x, target), -1.0, 1.0)
    if cosine > 1.0 - 1e-12:
        return (1.0, 0.0, 0.0, 0.0)
    if cosine < -1.0 + 1e-12:
        return body3d.quat_from_axis_angle((0.0, 1.0, 0.0), math.pi)
    return body3d.quat_from_axis_angle(body3d.unit(body3d.cross(x, target)), math.acos(cosine))


@dataclass(frozen=True)
class Case:
    name: str
    left_keeper_enabled: bool = True
    right_keeper_enabled: bool = True
    left_catch_brake_enabled: bool = True
    right_catch_brake_enabled: bool = True
    left_clutch_enabled: bool = True
    right_clutch_enabled: bool = True
    support_enabled: bool = True
    left_total_cable_length_m: float | None = None
    right_total_cable_length_m: float | None = None


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    body_path: Path
    drive_path: Path
    cable_path: Path
    a5_path: Path
    a3_path: Path
    body: body3d.Scenario
    body_case: body3d.Case
    drive: DriveScenario
    cable: CableComponent
    initial_com_m: Vec3
    left_launcher_local_m: Vec3
    right_launcher_local_m: Vec3
    support_k_horizontal_n_per_m: float
    support_c_horizontal_n_s_per_m: float
    support_k_vertical_n_per_m: float
    support_c_vertical_n_s_per_m: float
    support_mu: float
    support_rotational_k_n_m_per_rad: Vec3
    support_rotational_c_n_m_s_per_rad: Vec3
    support_moment_capacity_n_m: float
    left_receiver_m: Vec3
    right_receiver_m: Vec3
    inward_normal: Vec3
    launch_elevation_rad: float
    projectile_relative_speed_m_per_s: float
    deployed_length_m: float
    exit_tension_n: float
    total_cable_length_m: float
    projectile_mass_kg: float
    projectile_inertia_kg_m2: Vec3
    projectile_area_m2: float
    projectile_cd: float
    projectile_rotational_drag_n_m_s_per_rad: float
    projectile_alignment_k_n_m_per_rad: float
    projectile_alignment_c_n_m_s_per_rad: float
    projectile_radius_m: float
    tether_attachment_local_m: Vec3
    capstan_radius_m: float
    output_equivalent_mass_kg: float
    guide_drag_n: float
    payout_damping_n_s_per_m: float
    throat_half_width_m: float
    throat_half_height_m: float
    maximum_axis_misalignment_rad: float
    pocket_depth_m: float
    keeper_depth_m: float
    contact_k_n_per_m: float
    contact_c_n_s_per_m: float
    tangent_k_n_per_m: float
    tangent_c_n_s_per_m: float
    contact_mu: float
    orientation_k_n_m_per_rad: float
    orientation_c_n_m_s_per_rad: float
    retained_pivot_c_n_m_s_per_rad: float
    retained_pivot_k_n_m_per_rad: float
    retained_pivot_friction_capacity_n_m: float
    retained_max_pivot_angle_rad: float
    retained_min_stop_margin_rad: float
    retained_max_radial_offset_m: float
    retained_min_keeper_deflection_m: float
    keeper_delay_s: float
    keeper_k_n_per_m: float
    keeper_c_n_s_per_m: float
    keeper_capacity_n: float
    impact_capacity_n: float
    catch_brake_force_n: float
    catch_brake_delay_s: float
    proof_target_n: float
    proof_min_fraction: float
    proof_max_fraction: float
    proof_max_tension_rate_n_per_s: float
    proof_max_line_speed_m_per_s: float
    proof_max_body_speed_m_per_s: float
    proof_max_body_angular_speed_rad_per_s: float
    proof_max_body_acceleration_m_per_s2: float
    proof_max_body_angular_acceleration_rad_per_s2: float
    proof_max_projectile_speed_m_per_s: float
    proof_max_projectile_angular_speed_rad_per_s: float
    proof_max_projectile_acceleration_m_per_s2: float
    proof_max_projectile_angular_acceleration_rad_per_s2: float
    proof_max_contact_speed_m_per_s: float
    proof_max_retained_alignment_rad: float
    proof_max_tension_span_n: float
    proof_max_position_excursion_m: float
    proof_max_attitude_excursion_rad: float
    proof_hold_s: float
    clutch_delay_s: float
    proof_max_speed_m_per_s: float
    proof_max_taut_speed_m_per_s: float
    proof_max_relax_speed_m_per_s: float
    proof_taut_threshold_n: float
    proof_target_ramp_n_per_s: float
    proof_control_target_fraction: float
    proof_tension_speed_gain: float
    proof_tension_rate_damping_gain_m_per_n: float
    proof_tension_filter_tau_s: float
    proof_integral_limit_a: float
    proof_brake_capture_min_fraction: float
    proof_brake_capture_max_fraction: float
    proof_brake_engage_max_body_speed_m_per_s: float
    proof_brake_engage_max_projectile_speed_m_per_s: float
    gravity_m_per_s2: float
    air_density_kg_per_m3: float
    wind_m_per_s: Vec3
    flight_dt_s: float
    contact_dt_s: float
    proof_dt_s: float
    output_interval_s: float
    duration_s: float
    cases: tuple[Case, ...]


@dataclass
class ProjectileRuntime:
    side: str
    p: Vec3
    q: Quat
    v: Vec3
    w: Vec3
    paid_length_m: float
    output_angle_rad: float
    output_omega_rad_per_s: float
    state: str = "FLIGHT"
    contact_time_s: float | None = None
    pocket_time_s: float | None = None
    keeper_close_time_s: float | None = None
    output_stop_time_s: float | None = None
    paid_length_at_clutch_m: float | None = None
    retained_reference_q: Quat | None = None
    keeper_closed: bool = False
    geometry_eligible: bool = False
    contact_lateral_m: float = math.nan
    contact_vertical_m: float = math.nan
    contact_alignment_rad: float = math.nan
    contact_incidence_rad: float = math.nan
    peak_contact_n: float = 0.0
    peak_keeper_n: float = 0.0
    last_tension_n: float = 0.0
    last_chord_m: float = 0.0
    last_payout_m_per_s: float = 0.0
    contact_impulse: Vec3 = (0.0, 0.0, 0.0)
    target_impulse: Vec3 = (0.0, 0.0, 0.0)
    contact_damping_loss_j: float = 0.0
    cable_damping_loss_j: float = 0.0
    brake_work_j: float = 0.0


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[dict[str, Any], ...]
    events: tuple[dict[str, float | str], ...]
    summary: dict[str, Any]
    snapshot: dict[str, Any] | None


@dataclass
class I2RuntimeState:
    """Runnable I2 boundary state reconstructed from an A5B snapshot."""

    case_name: str
    time_s: float
    body_state_26: tuple[float, ...]
    projectiles: dict[str, ProjectileRuntime]
    axes: dict[str, AxisState]
    battery_soc: float
    battery_temperature_deg_c: float
    bus_voltage_v: float
    proof_hold_s: float
    controller_elapsed_s: float
    supervisor_state: str
    proof_targets_n: dict[str, float]
    filtered_tensions_n: dict[str, float]
    sampled_tension_rates_n_per_s: dict[str, float]
    raw_tension_rates_n_per_s: dict[str, float]
    holding_brake_applied: bool
    settling_window: dict[str, Any]
    launch_body_impulse_n_s: Vec3
    initial_linear_momentum_n_s: Vec3
    final_linear_momentum_n_s: Vec3
    external_linear_impulse_n_s: Vec3
    linear_momentum_residual_n_s: Vec3
    initial_angular_momentum_n_m_s: Vec3
    final_angular_momentum_n_m_s: Vec3
    external_angular_impulse_n_m_s: Vec3
    angular_momentum_residual_n_m_s: Vec3


def load_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("hardware_predictive") is not False:
        raise AnchorA5BError("A5B requires schema 1 and hardware_predictive=false")
    root, dep = source.parent.parent, data["dependencies"]
    body_path = (root / dep["stage_08a_scenario"]).resolve()
    drive_path = (root / dep["stage_05_scenario"]).resolve()
    cable_path = (root / dep["cable_component"]).resolve()
    a5_path = (root / dep["anchor_a5_scenario"]).resolve()
    a3_path = (root / dep["anchor_a3_scenario"]).resolve()
    body = body3d.load_stage08a_scenario(body_path)
    drive = load_stage05_scenario(drive_path)
    cable = load_cable_component(cable_path)
    scene, deployment, receiver = data["body_scene"], data["deployment"], data["receiver"]
    proof, env, solver = data["seat_proof"], data["environment"], data["solver"]
    named = next((case for case in body.cases if case.name == scene["stage_08a_case"]), None)
    if named is None:
        raise AnchorA5BError("unknown Stage 8A body case")
    initial_com = _v(scene, "initial_whole_body_com", "m")
    body_case = replace(named, initial_com_m=initial_com, target_com_m=initial_com)
    cases = tuple(Case(name=name, **row) for name, row in data["cases"].items())
    for case in cases:
        for value in (case.left_total_cable_length_m, case.right_total_cable_length_m):
            if value is not None and (not math.isfinite(value) or value <= _m(deployment, "deployed_length_at_muzzle_exit", "m")):
                raise AnchorA5BError("case cable length must exceed the muzzle-exit deployed length")
    scenario = Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source,
        body_path=body_path, drive_path=drive_path, cable_path=cable_path,
        a5_path=a5_path, a3_path=a3_path, body=body, body_case=body_case,
        drive=drive, cable=cable, initial_com_m=initial_com,
        left_launcher_local_m=_v(scene, "left_launcher_point_upper_local", "m"),
        right_launcher_local_m=_v(scene, "right_launcher_point_upper_local", "m"),
        support_k_horizontal_n_per_m=_m(scene, "standing_support_horizontal_stiffness", "N_per_m"),
        support_c_horizontal_n_s_per_m=_m(scene, "standing_support_horizontal_damping", "N_s_per_m"),
        support_k_vertical_n_per_m=_m(scene, "standing_support_vertical_stiffness", "N_per_m"),
        support_c_vertical_n_s_per_m=_m(scene, "standing_support_vertical_damping", "N_s_per_m"),
        support_mu=_m(scene, "standing_support_friction_coefficient", "ratio"),
        support_rotational_k_n_m_per_rad=_v(scene, "provisional_support_rotational_stiffness", "N_m_per_rad"),
        support_rotational_c_n_m_s_per_rad=_v(scene, "provisional_support_rotational_damping", "N_m_s_per_rad"),
        support_moment_capacity_n_m=_m(scene, "provisional_support_moment_capacity", "N_m"),
        left_receiver_m=_v(deployment, "left_receiver_center_world", "m"),
        right_receiver_m=_v(deployment, "right_receiver_center_world", "m"),
        inward_normal=body3d.unit(_v(deployment, "receiver_inward_normal", "ratio")),
        launch_elevation_rad=math.radians(_m(deployment, "launch_elevation", "deg")),
        projectile_relative_speed_m_per_s=_m(deployment, "projectile_speed_relative_to_guide", "m_per_s"),
        deployed_length_m=_m(deployment, "deployed_length_at_muzzle_exit", "m"),
        exit_tension_n=_m(deployment, "tension_at_muzzle_exit", "N"),
        total_cable_length_m=_m(deployment, "total_cable_length_each", "m"),
        projectile_mass_kg=_m(deployment, "projectile_mass", "kg"),
        projectile_inertia_kg_m2=_v(deployment, "projectile_principal_inertia", "kg_m2"),
        projectile_area_m2=_m(deployment, "projectile_reference_area", "m2"),
        projectile_cd=_m(deployment, "projectile_drag_coefficient", "ratio"),
        projectile_rotational_drag_n_m_s_per_rad=_m(deployment, "projectile_rotational_drag", "N_m_s_per_rad"),
        projectile_alignment_k_n_m_per_rad=_m(deployment, "projectile_aerodynamic_alignment_stiffness", "N_m_per_rad"),
        projectile_alignment_c_n_m_s_per_rad=_m(deployment, "projectile_aerodynamic_alignment_damping", "N_m_s_per_rad"),
        projectile_radius_m=_m(deployment, "projectile_radius", "m"),
        tether_attachment_local_m=_v(deployment, "projectile_tether_attachment_local", "m"),
        capstan_radius_m=_m(deployment, "capstan_radius", "m"),
        output_equivalent_mass_kg=_m(deployment, "open_output_equivalent_mass", "kg"),
        guide_drag_n=_m(deployment, "guide_drag", "N"),
        payout_damping_n_s_per_m=_m(deployment, "payout_damping", "N_s_per_m"),
        throat_half_width_m=_m(receiver, "throat_half_width", "m"),
        throat_half_height_m=_m(receiver, "throat_half_height", "m"),
        maximum_axis_misalignment_rad=math.radians(_m(receiver, "maximum_axis_misalignment", "deg")),
        pocket_depth_m=_m(receiver, "pocket_depth", "m"), keeper_depth_m=_m(receiver, "keeper_depth", "m"),
        contact_k_n_per_m=_m(receiver, "normal_stiffness", "N_per_m"),
        contact_c_n_s_per_m=_m(receiver, "normal_damping", "N_s_per_m"),
        tangent_k_n_per_m=_m(receiver, "tangential_stiffness", "N_per_m"),
        tangent_c_n_s_per_m=_m(receiver, "tangential_damping", "N_s_per_m"),
        contact_mu=_m(receiver, "friction_coefficient", "ratio"),
        orientation_k_n_m_per_rad=_m(receiver, "orientation_stiffness", "N_m_per_rad"),
        orientation_c_n_m_s_per_rad=_m(receiver, "orientation_damping", "N_m_s_per_rad"),
        retained_pivot_c_n_m_s_per_rad=_m(receiver, "retained_pocket_pivot_damping", "N_m_s_per_rad"),
        retained_pivot_k_n_m_per_rad=_m(receiver, "retained_pocket_pivot_bushing_stiffness", "N_m_per_rad"),
        retained_pivot_friction_capacity_n_m=_m(receiver, "retained_pocket_pivot_friction_capacity", "N_m"),
        retained_max_pivot_angle_rad=math.radians(_m(receiver, "retained_pocket_maximum_pivot_angle", "deg")),
        retained_min_stop_margin_rad=math.radians(_m(receiver, "retained_pocket_minimum_stop_margin", "deg")),
        retained_max_radial_offset_m=_m(receiver, "retained_pocket_maximum_seated_radial_offset", "m"),
        retained_min_keeper_deflection_m=_m(receiver, "retained_pocket_minimum_keeper_bearing_deflection", "m"),
        keeper_delay_s=_m(receiver, "keeper_close_delay", "s"),
        keeper_k_n_per_m=_m(receiver, "keeper_stiffness", "N_per_m"),
        keeper_c_n_s_per_m=_m(receiver, "keeper_damping", "N_s_per_m"),
        keeper_capacity_n=_m(receiver, "keeper_capacity", "N"),
        impact_capacity_n=_m(receiver, "receiver_impact_capacity", "N"),
        catch_brake_force_n=_m(receiver, "catch_brake_force", "N"),
        catch_brake_delay_s=_m(receiver, "catch_brake_delay", "s"),
        proof_target_n=_m(proof, "target_tension_each", "N"),
        proof_min_fraction=_m(proof, "minimum_fraction", "ratio"),
        proof_max_fraction=_m(proof, "maximum_fraction", "ratio"),
        proof_max_tension_rate_n_per_s=_m(proof, "maximum_tension_rate", "N_per_s"),
        proof_max_line_speed_m_per_s=_m(proof, "maximum_line_speed_during_hold", "m_per_s"),
        proof_max_body_speed_m_per_s=_m(proof, "maximum_body_speed_during_hold", "m_per_s"),
        proof_max_body_angular_speed_rad_per_s=_m(proof, "maximum_body_angular_speed_during_hold", "rad_per_s"),
        proof_max_body_acceleration_m_per_s2=_m(proof, "maximum_body_linear_acceleration_during_hold", "m_per_s2"),
        proof_max_body_angular_acceleration_rad_per_s2=_m(proof, "maximum_body_angular_acceleration_during_hold", "rad_per_s2"),
        proof_max_projectile_speed_m_per_s=_m(proof, "maximum_projectile_speed_during_hold", "m_per_s"),
        proof_max_projectile_angular_speed_rad_per_s=_m(proof, "maximum_projectile_angular_speed_during_hold", "rad_per_s"),
        proof_max_projectile_acceleration_m_per_s2=_m(proof, "maximum_projectile_linear_acceleration_during_hold", "m_per_s2"),
        proof_max_projectile_angular_acceleration_rad_per_s2=_m(proof, "maximum_projectile_angular_acceleration_during_hold", "rad_per_s2"),
        proof_max_contact_speed_m_per_s=_m(proof, "maximum_retained_contact_speed_during_hold", "m_per_s"),
        proof_max_retained_alignment_rad=math.radians(_m(proof, "maximum_retained_axis_misalignment", "deg")),
        proof_max_tension_span_n=_m(proof, "maximum_hold_tension_span", "N"),
        proof_max_position_excursion_m=_m(proof, "maximum_hold_position_excursion", "m"),
        proof_max_attitude_excursion_rad=math.radians(_m(proof, "maximum_hold_attitude_excursion", "deg")),
        proof_hold_s=_m(proof, "hold_duration", "s"),
        clutch_delay_s=_m(proof, "clutch_delay_after_output_stop", "s"),
        proof_max_speed_m_per_s=_m(proof, "maximum_retrieval_speed", "m_per_s"),
        proof_max_taut_speed_m_per_s=_m(proof, "maximum_taut_retrieval_speed", "m_per_s"),
        proof_max_relax_speed_m_per_s=_m(proof, "maximum_taut_relaxation_speed", "m_per_s"),
        proof_taut_threshold_n=_m(proof, "taut_detection_tension", "N"),
        proof_target_ramp_n_per_s=_m(proof, "target_tension_ramp_rate", "N_per_s"),
        proof_control_target_fraction=_m(proof, "motor_capture_target_fraction", "ratio"),
        proof_tension_speed_gain=_m(proof, "tension_to_speed_gain", "m_per_s_per_N"),
        proof_tension_rate_damping_gain_m_per_n=_m(proof, "tension_rate_damping_gain", "m_per_N"),
        proof_tension_filter_tau_s=_m(proof, "proof_tension_filter_time_constant", "s"),
        proof_integral_limit_a=_m(proof, "seat_proof_integral_current_limit", "A"),
        proof_brake_capture_min_fraction=_m(proof, "holding_brake_capture_minimum_fraction", "ratio"),
        proof_brake_capture_max_fraction=_m(proof, "holding_brake_capture_maximum_fraction", "ratio"),
        proof_brake_engage_max_body_speed_m_per_s=_m(proof, "holding_brake_engage_max_body_speed", "m_per_s"),
        proof_brake_engage_max_projectile_speed_m_per_s=_m(proof, "holding_brake_engage_max_projectile_speed", "m_per_s"),
        gravity_m_per_s2=_m(env, "gravity", "m_per_s2"),
        air_density_kg_per_m3=_m(env, "air_density", "kg_per_m3"),
        wind_m_per_s=_v(env, "wind_world", "m_per_s"),
        flight_dt_s=_m(solver, "flight_time_step", "s"),
        contact_dt_s=_m(solver, "contact_time_step", "s"),
        proof_dt_s=_m(solver, "proof_time_step", "s"),
        output_interval_s=_m(solver, "output_interval", "s"),
        duration_s=_m(solver, "maximum_duration", "s"), cases=cases,
    )
    if abs(drive.capstan_radius_m - scenario.capstan_radius_m) > 1e-12:
        raise AnchorA5BError("A5B and Stage 5 capstan radii differ")
    if abs(scenario.total_cable_length_m - cable.reference_length_m) > 1e-12:
        raise AnchorA5BError("A5B total cable length differs from canonical component")
    if cable.diameter_m != 0.005:
        raise AnchorA5BError("A5B rejects the legacy 3 mm A5 cable identity")
    positive_proof_values = (
        scenario.proof_target_n, scenario.proof_max_taut_speed_m_per_s,
        scenario.proof_max_relax_speed_m_per_s, scenario.proof_taut_threshold_n,
        scenario.proof_target_ramp_n_per_s, scenario.proof_control_target_fraction,
        scenario.proof_tension_speed_gain, scenario.proof_tension_rate_damping_gain_m_per_n,
        scenario.proof_tension_filter_tau_s, scenario.proof_integral_limit_a,
        scenario.proof_brake_engage_max_body_speed_m_per_s,
        scenario.proof_brake_engage_max_projectile_speed_m_per_s,
        scenario.proof_max_body_angular_speed_rad_per_s,
        scenario.proof_max_body_acceleration_m_per_s2,
        scenario.proof_max_body_angular_acceleration_rad_per_s2,
        scenario.proof_max_projectile_angular_speed_rad_per_s,
        scenario.proof_max_projectile_acceleration_m_per_s2,
        scenario.proof_max_projectile_angular_acceleration_rad_per_s2,
        scenario.proof_max_contact_speed_m_per_s,
        scenario.proof_max_retained_alignment_rad,
        scenario.retained_pivot_c_n_m_s_per_rad,
        scenario.retained_pivot_k_n_m_per_rad,
        scenario.retained_pivot_friction_capacity_n_m,
        scenario.retained_max_pivot_angle_rad,
        scenario.retained_min_stop_margin_rad,
        scenario.retained_max_radial_offset_m,
        scenario.retained_min_keeper_deflection_m,
        scenario.proof_max_tension_span_n,
        scenario.proof_max_position_excursion_m,
        scenario.proof_max_attitude_excursion_rad,
    )
    if not all(math.isfinite(value) and value > 0.0 for value in positive_proof_values):
        raise AnchorA5BError("A5B seat-proof controller values must be finite and positive")
    if scenario.proof_max_taut_speed_m_per_s > scenario.proof_max_speed_m_per_s:
        raise AnchorA5BError("taut retrieval speed cannot exceed slack-pickup speed")
    if not 0.0 < scenario.proof_brake_capture_min_fraction <= scenario.proof_brake_capture_max_fraction:
        raise AnchorA5BError("holding-brake capture fractions are invalid")
    if scenario.proof_integral_limit_a > scenario.drive.integral_limit_a:
        raise AnchorA5BError("seat-proof integral limit cannot exceed the Stage 5 limit")
    return scenario


def anchor_geometry_report(s: Scenario) -> dict[str, Any]:
    y = body3d.initial_state(s.body, s.body_case)
    rows: dict[str, Any] = {}
    forward_total = upward_total = 0.0
    required: list[float] = []
    for side, receiver in (("left", s.left_receiver_m), ("right", s.right_receiver_m)):
        endpoint = body3d._attachment_points(s.body, s.body_case, side, y)[0]
        direction = body3d.unit(body3d.sub(receiver, endpoint))
        rows[side] = {"fairlead_m": list(endpoint), "receiver_m": list(receiver), "unit_direction": list(direction)}
        required.append(s.body.total_mass_kg * s.gravity_m_per_s2 / (2.0 * direction[1]))
    for side, tension in zip(("left", "right"), required):
        direction = rows[side]["unit_direction"]
        forward_total += tension * direction[2]
        upward_total += tension * direction[1]
    return {
        "lines": rows,
        "vertical_support_tension_each_n": required,
        "net_forward_force_at_vertical_support_n": forward_total,
        "net_upward_force_at_vertical_support_n": upward_total,
        "seat_proof_forward_force_n": s.proof_target_n * sum(rows[x]["unit_direction"][2] for x in rows),
        "seat_proof_upward_force_n": s.proof_target_n * sum(rows[x]["unit_direction"][1] for x in rows),
        "unsupported_vertical_equilibrium_valid": False,
        "reason": "two wall-directed lines do not cancel forward force",
    }


def _launcher_point(s: Scenario, side: str, y: tuple[float, ...]) -> tuple[Vec3, Vec3]:
    kin = body3d._kinematics(s.body, y)
    local = s.left_launcher_local_m if side == "left" else s.right_launcher_local_m
    arm = body3d.rotate(kin["qu"], local)
    return body3d.add(kin["pu"], arm), body3d.add(kin["vu"], body3d.cross(kin["wu"], arm))


def _receiver(s: Scenario, side: str) -> Vec3:
    return s.left_receiver_m if side == "left" else s.right_receiver_m


def _case_total_length(s: Scenario, case: Case, side: str) -> float:
    override = case.left_total_cable_length_m if side == "left" else case.right_total_cable_length_m
    return s.total_cable_length_m if override is None else float(override)


def _launch_axis(s: Scenario, side: str, guide: Vec3) -> Vec3:
    receiver = _receiver(s, side)
    yaw = math.atan2(receiver[0] - guide[0], receiver[2] - guide[2])
    horizontal = math.cos(s.launch_elevation_rad)
    return body3d.unit((math.sin(yaw) * horizontal, math.sin(s.launch_elevation_rad), math.cos(yaw) * horizontal))


def _initial_runtime(s: Scenario) -> tuple[tuple[float, ...], dict[str, ProjectileRuntime], Vec3]:
    y0 = body3d.initial_state(s.body, s.body_case)
    launch: dict[str, tuple[Vec3, Vec3, Vec3]] = {}
    impulse_by_side: dict[str, Vec3] = {}
    reaction_point_by_side: dict[str, Vec3] = {}
    for side in ("left", "right"):
        guide, _ = _launcher_point(s, side, y0)
        axis = _launch_axis(s, side, guide)
        fairlead = body3d._attachment_points(s.body, s.body_case, side, y0)[0]
        q = _quat_from_x(axis)
        tether_offset = body3d.rotate(q, s.tether_attachment_local_m)
        base = body3d.add(body3d.sub(guide, fairlead), tether_offset)
        parallel = body3d.dot(base, axis)
        perpendicular_squared = max(0.0, body3d.dot(base, base) - parallel * parallel)
        if perpendicular_squared >= s.deployed_length_m * s.deployed_length_m:
            raise AnchorA5BError("launcher/fairlead geometry cannot realize the A1 exit chord")
        projectile_distance = -parallel + math.sqrt(s.deployed_length_m ** 2 - perpendicular_squared)
        reaction_point_by_side[side] = body3d.add(guide, body3d.scale(axis, projectile_distance))
        impulse_by_side[side] = body3d.scale(
            axis, -s.projectile_mass_kg * s.projectile_relative_speed_m_per_s
        )
        launch[side] = guide, axis, impulse_by_side[side]

    # Solve the simultaneous launcher/body impulse coupling.  The projectile
    # exit speed is specified relative to each moving guide, while every body
    # reaction must be exactly opposite the corresponding projectile momentum.
    for _ in range(20):
        y_trial = body3d.apply_segment_impulses(
            s.body, y0,
            upper_impulses=tuple((reaction_point_by_side[side], impulse_by_side[side]) for side in ("left", "right")),
        )
        updated: dict[str, Vec3] = {}
        residual = 0.0
        for side in ("left", "right"):
            _guide, guide_v = _launcher_point(s, side, y_trial)
            projectile_v = body3d.add(
                guide_v,
                body3d.scale(launch[side][1], s.projectile_relative_speed_m_per_s),
            )
            updated[side] = body3d.scale(projectile_v, -s.projectile_mass_kg)
            residual = max(residual, body3d.norm(body3d.sub(updated[side], impulse_by_side[side])))
        impulse_by_side = updated
        if residual < 1e-13:
            break
    y = body3d.apply_segment_impulses(
        s.body, y0,
        upper_impulses=tuple((reaction_point_by_side[side], impulse_by_side[side]) for side in ("left", "right")),
    )
    total_launch_impulse = body3d.add(impulse_by_side["left"], impulse_by_side["right"])
    runtimes: dict[str, ProjectileRuntime] = {}
    for side in ("left", "right"):
        guide, guide_v = _launcher_point(s, side, y)
        axis = launch[side][1]
        fairlead, fairlead_v = body3d._attachment_points(s.body, s.body_case, side, y)[0:2]
        q = _quat_from_x(axis)
        tether_offset = body3d.rotate(q, s.tether_attachment_local_m)
        base = body3d.add(body3d.sub(guide, fairlead), tether_offset)
        parallel = body3d.dot(base, axis)
        perpendicular_squared = max(0.0, body3d.dot(base, base) - parallel * parallel)
        if perpendicular_squared >= s.deployed_length_m * s.deployed_length_m:
            raise AnchorA5BError("launcher/fairlead geometry cannot realize the A1 exit chord")
        projectile_distance = -parallel + math.sqrt(s.deployed_length_m * s.deployed_length_m - perpendicular_squared)
        p = body3d.add(guide, body3d.scale(axis, projectile_distance))
        v = body3d.add(guide_v, body3d.scale(axis, s.projectile_relative_speed_m_per_s))
        attachment = body3d.add(p, tether_offset)
        line_direction = body3d.unit(body3d.sub(attachment, fairlead))
        radial_speed = body3d.dot(body3d.sub(v, fairlead_v), line_direction)
        # At this length the canonical law is k=EA/L.  Solving
        # T=EA*(chord-paid)/paid gives an exact paid length with zero damping
        # contribution because output payout is initialized to radial speed.
        paid = s.deployed_length_m / (1.0 + s.exit_tension_n / s.cable.axial_rigidity_ea_n)
        runtimes[side] = ProjectileRuntime(
            side=side,
            p=p,
            q=q,
            v=v,
            w=(0.0, 0.0, 0.0),
            paid_length_m=paid,
            output_angle_rad=paid / s.capstan_radius_m,
            output_omega_rad_per_s=radial_speed / s.capstan_radius_m,
        )
    return y, runtimes, total_launch_impulse


def initial_handoff_report(s: Scenario) -> dict[str, dict[str, float]]:
    y, runtimes, _impulse = _initial_runtime(s)
    report: dict[str, dict[str, float]] = {}
    for side in ("left", "right"):
        line = _line_state(s, side, y, runtimes[side])
        report[side] = {
            "chord_m": line["chord"], "paid_length_m": runtimes[side].paid_length_m,
            "radial_speed_m_per_s": line["radial"], "payout_speed_m_per_s": line["payout"],
            "tension_n": line["tension"],
        }
    return report


def initial_launch_momentum_report(s: Scenario) -> dict[str, float]:
    y, runtimes, _impulse = _initial_runtime(s)
    linear, angular = _system_momenta(s, y, runtimes)
    return {
        "linear_momentum_residual_n_s": body3d.norm(linear),
        "angular_momentum_residual_n_m_s": body3d.norm(angular),
    }


def _tether_attachment(s: Scenario, runtime: ProjectileRuntime) -> tuple[Vec3, Vec3, Vec3]:
    arm = body3d.rotate(runtime.q, s.tether_attachment_local_m)
    return body3d.add(runtime.p, arm), body3d.add(runtime.v, body3d.cross(runtime.w, arm)), arm


def _line_state(
    s: Scenario,
    side: str,
    y: tuple[float, ...],
    runtime: ProjectileRuntime,
) -> dict[str, Any]:
    fairlead, fairlead_v, lower_data, upper_data = body3d._attachment_points(s.body, s.body_case, side, y)
    attachment, attachment_v, projectile_arm = _tether_attachment(s, runtime)
    delta = body3d.sub(attachment, fairlead)
    chord = body3d.norm(delta)
    direction = body3d.unit(delta)
    radial = body3d.dot(body3d.sub(attachment_v, fairlead_v), direction)
    payout = runtime.output_omega_rad_per_s * s.capstan_radius_m
    tension = s.cable.tension_n(
        paid_length_m=runtime.paid_length_m,
        chord_length_m=chord,
        radial_speed_m_per_s=radial,
        payout_speed_m_per_s=payout,
    )
    force_body = body3d.scale(direction, tension)
    force_projectile = body3d.scale(force_body, -1.0)
    f = s.body.upper_load_fraction
    lower_force, upper_force = body3d.scale(force_body, 1.0 - f), body3d.scale(force_body, f)
    return {
        "fairlead": fairlead, "fairlead_v": fairlead_v,
        "attachment": attachment, "attachment_v": attachment_v,
        "projectile_arm": projectile_arm, "direction": direction,
        "chord": chord, "radial": radial, "payout": payout, "tension": tension,
        "force_projectile": force_projectile,
        "lower_force": lower_force,
        "upper_force": upper_force,
        "lower_torque": body3d.cross(lower_data[1], lower_force),
        "upper_torque": body3d.cross(upper_data[1], upper_force),
    }


def _contact_state(s: Scenario, runtime: ProjectileRuntime) -> dict[str, Any]:
    center, inward = _receiver(s, runtime.side), s.inward_normal
    axis = body3d.rotate(runtime.q, (1.0, 0.0, 0.0))
    capture_arm = body3d.scale(axis, s.projectile_radius_m)
    capture_point = body3d.add(runtime.p, capture_arm)
    capture_velocity = body3d.add(runtime.v, body3d.cross(runtime.w, capture_arm))
    relative_capture = body3d.sub(capture_point, center)
    penetration = body3d.dot(relative_capture, inward)
    normal_speed = body3d.dot(capture_velocity, inward)
    tangent = body3d.sub(relative_capture, body3d.scale(inward, penetration))
    tangent_v = body3d.sub(capture_velocity, body3d.scale(inward, normal_speed))
    alignment = math.acos(_clamp(body3d.dot(axis, inward), -1.0, 1.0))
    fn = 0.0
    contact_force = (0.0, 0.0, 0.0)
    tangent_force = (0.0, 0.0, 0.0)
    orientation_torque = (0.0, 0.0, 0.0)
    if penetration > 0.0:
        fn = max(0.0, s.contact_k_n_per_m * penetration + s.contact_c_n_s_per_m * normal_speed)
        raw_t = body3d.add(body3d.scale(tangent, -s.tangent_k_n_per_m), body3d.scale(tangent_v, -s.tangent_c_n_s_per_m))
        raw_mag = body3d.norm(raw_t)
        tangent_force = raw_t if raw_mag <= s.contact_mu * fn or raw_mag <= 1e-12 else body3d.scale(raw_t, s.contact_mu * fn / raw_mag)
        contact_force = body3d.add(body3d.scale(inward, -fn), tangent_force)
        align_axis = body3d.cross(axis, inward)
        if runtime.keeper_closed:
            if runtime.retained_reference_q is None:
                raise AnchorA5BError("retained projectile is missing its pivot reference pose")
            rotation_error = body3d.quat_rotation_vector(
                body3d.quat_mul(runtime.q, body3d.quat_conjugate(runtime.retained_reference_q))
            )
            raw_tau = body3d.add(
                body3d.scale(rotation_error, -s.retained_pivot_k_n_m_per_rad),
                body3d.scale(runtime.w, -s.retained_pivot_c_n_m_s_per_rad),
            )
            tau_cap = s.retained_pivot_friction_capacity_n_m
        else:
            raw_tau = body3d.add(
                body3d.scale(align_axis, s.orientation_k_n_m_per_rad),
                body3d.scale(runtime.w, -s.orientation_c_n_m_s_per_rad),
            )
            tau_cap = s.contact_mu * fn * s.projectile_radius_m
        tau_mag = body3d.norm(raw_tau)
        orientation_torque = raw_tau if tau_mag <= tau_cap or tau_mag <= 1e-12 else body3d.scale(raw_tau, tau_cap / tau_mag)
    keeper = 0.0
    if runtime.keeper_closed:
        keeper = max(0.0, s.keeper_k_n_per_m * max(0.0, s.keeper_depth_m - penetration) - s.keeper_c_n_s_per_m * normal_speed)
        contact_force = body3d.add(contact_force, body3d.scale(inward, keeper))
    return {
        "penetration": penetration, "normal_speed": normal_speed,
        "tangent": tangent, "tangent_v": tangent_v, "axis": axis,
        "capture_point": capture_point, "capture_velocity": capture_velocity,
        "capture_arm": capture_arm,
        "alignment": alignment, "normal_force": fn, "keeper_force": keeper,
        "force": contact_force, "orientation_torque": orientation_torque,
    }


def _support_wrench(s: Scenario, case: Case, y: tuple[float, ...]) -> tuple[Vec3, Vec3]:
    if not case.support_enabled:
        return (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    kin = body3d._kinematics(s.body, y)
    dx = body3d.sub(kin["com"], s.initial_com_m)
    v = kin["com_v"]
    normal = max(
        0.0,
        s.body.total_mass_kg * s.gravity_m_per_s2
        - s.support_k_vertical_n_per_m * dx[1]
        - s.support_c_vertical_n_s_per_m * v[1],
    )
    horizontal = (
        -s.support_k_horizontal_n_per_m * dx[0] - s.support_c_horizontal_n_s_per_m * v[0],
        0.0,
        -s.support_k_horizontal_n_per_m * dx[2] - s.support_c_horizontal_n_s_per_m * v[2],
    )
    magnitude = math.hypot(horizontal[0], horizontal[2])
    capacity = s.support_mu * normal
    if magnitude > capacity and magnitude > 1e-12:
        horizontal = body3d.scale(horizontal, capacity / magnitude)
    reference_q = body3d.quat_from_axis_angle((0.0, 1.0, 0.0), s.body_case.world_yaw_rad)
    rotation_error = body3d.quat_rotation_vector(
        body3d.quat_mul(kin["ql"], body3d.quat_conjugate(reference_q))
    )
    torque = tuple(
        -s.support_rotational_k_n_m_per_rad[index] * rotation_error[index]
        -s.support_rotational_c_n_m_s_per_rad[index] * kin["wl"][index]
        for index in range(3)
    )
    torque_magnitude = body3d.norm(torque)
    if torque_magnitude > s.support_moment_capacity_n_m:
        torque = body3d.scale(torque, s.support_moment_capacity_n_m / torque_magnitude)
    return (horizontal[0], normal, horizontal[2]), torque


def _projectile_acceleration(
    s: Scenario,
    runtime: ProjectileRuntime,
    line: dict[str, Any],
    contact: dict[str, Any],
) -> tuple[Vec3, Vec3, float, Vec3, Vec3]:
    relative_air = body3d.sub(runtime.v, s.wind_m_per_s)
    speed = body3d.norm(relative_air)
    drag = body3d.scale(
        relative_air,
        -0.5 * s.air_density_kg_per_m3 * s.projectile_cd * s.projectile_area_m2 * speed,
    )
    # This reduced stage treats the cable as a massless axial element.  Cable
    # density remains serialized for later distributed-cable I2 work, but is
    # not silently added as a variable projectile mass.
    mass = s.projectile_mass_kg
    external_force = body3d.add(contact["force"], drag)
    external_force = body3d.add(external_force, (0.0, -mass * s.gravity_m_per_s2, 0.0))
    force = body3d.add(line["force_projectile"], external_force)
    line_torque = body3d.cross(line["projectile_arm"], line["force_projectile"])
    external_torque = body3d.add(
        contact["orientation_torque"],
        body3d.cross(contact["capture_arm"], contact["force"]),
    )
    axis = body3d.rotate(runtime.q, (1.0, 0.0, 0.0))
    # The reduced aerodynamic alignment law belongs to free flight.  Applying
    # a unit-velocity-direction torque after capture makes its direction
    # undefined as speed tends to zero and injects a non-physical limit cycle.
    if speed > 1e-9 and not runtime.keeper_closed:
        external_torque = body3d.add(
            external_torque,
            body3d.scale(body3d.cross(axis, body3d.unit(relative_air)), s.projectile_alignment_k_n_m_per_rad),
        )
    external_torque = body3d.add(
        external_torque,
        body3d.scale(
            runtime.w,
            -(s.projectile_rotational_drag_n_m_s_per_rad + s.projectile_alignment_c_n_m_s_per_rad),
        ),
    )
    torque = body3d.add(line_torque, external_torque)
    inertia = body3d.diagonal_world(runtime.q, s.projectile_inertia_kg_m2)
    alpha = body3d.mat_vec(
        body3d.diagonal_world_inverse(runtime.q, s.projectile_inertia_kg_m2),
        body3d.sub(torque, body3d.cross(runtime.w, body3d.mat_vec(inertia, runtime.w))),
    )
    return body3d.scale(force, 1.0 / mass), alpha, mass, external_force, external_torque


def _settling_metrics(
    s: Scenario,
    case: Case,
    y: tuple[float, ...],
    runtimes: dict[str, ProjectileRuntime],
) -> dict[str, Any]:
    """Recompute current motion and force-balance residuals at the I2 boundary."""
    kin = body3d._kinematics(s.body, y)
    lines = {side: _line_state(s, side, y, runtimes[side]) for side in ("left", "right")}
    support, support_torque = _support_wrench(s, case, y)
    lower_force = body3d.add(lines["left"]["lower_force"], lines["right"]["lower_force"])
    upper_force = body3d.add(lines["left"]["upper_force"], lines["right"]["upper_force"])
    lower_torque = body3d.add(lines["left"]["lower_torque"], lines["right"]["lower_torque"])
    upper_torque = body3d.add(lines["left"]["upper_torque"], lines["right"]["upper_torque"])
    kernel = body3d.body_derivative(
        s.body,
        y,
        lower_force_n=body3d.add(lower_force, support),
        lower_torque_n_m=body3d.add(lower_torque, support_torque),
        upper_force_n=upper_force,
        upper_torque_n_m=upper_torque,
    )
    derivative = kernel.derivative
    body_metrics = {
        "maximum_segment_speed_m_per_s": max(body3d.norm(kin["vl"]), body3d.norm(kin["vu"])),
        "maximum_segment_angular_speed_rad_per_s": max(body3d.norm(kin["wl"]), body3d.norm(kin["wu"])),
        "maximum_segment_acceleration_m_per_s2": max(
            body3d.norm(tuple(derivative[7:10])), body3d.norm(tuple(derivative[20:23]))
        ),
        "maximum_segment_angular_acceleration_rad_per_s2": max(
            body3d.norm(tuple(derivative[10:13])), body3d.norm(tuple(derivative[23:26]))
        ),
    }
    projectile_metrics: dict[str, dict[str, float]] = {}
    for side in ("left", "right"):
        runtime = runtimes[side]
        contact = _contact_state(s, runtime)
        acceleration, alpha, _mass, _force, external_torque = _projectile_acceleration(
            s, runtime, lines[side], contact
        )
        line_torque = body3d.cross(lines[side]["projectile_arm"], lines[side]["force_projectile"])
        contact_tangent_velocity = contact["tangent_v"]
        projectile_metrics[side] = {
            "speed_m_per_s": body3d.norm(runtime.v),
            "angular_speed_rad_per_s": body3d.norm(runtime.w),
            "acceleration_m_per_s2": body3d.norm(acceleration),
            "angular_acceleration_rad_per_s2": body3d.norm(alpha),
            "retained_contact_speed_m_per_s": body3d.norm(contact_tangent_velocity),
            "current_axis_misalignment_rad": float(contact["alignment"]),
            "seated_radial_offset_m": body3d.norm(contact["tangent"]),
            "keeper_bearing_deflection_m": max(0.0, s.keeper_depth_m - contact["penetration"]),
            "angular_stop_margin_rad": s.retained_max_pivot_angle_rad - float(contact["alignment"]),
            "velocity_vector_m_per_s": list(runtime.v),
            "angular_velocity_vector_rad_per_s": list(runtime.w),
            "acceleration_vector_m_per_s2": list(acceleration),
            "angular_acceleration_vector_rad_per_s2": list(alpha),
            "line_torque_n_m": list(line_torque),
            "external_torque_n_m": list(external_torque),
            "net_applied_torque_n_m": list(body3d.add(line_torque, external_torque)),
        }
    return {"body": body_metrics, "projectiles": projectile_metrics}


def _projectile_rk4_step(
    s: Scenario,
    side: str,
    y: tuple[float, ...],
    runtime: ProjectileRuntime,
    dt: float,
) -> None:
    """Advance one projectile without resetting any capture state."""

    def derivative(candidate: ProjectileRuntime) -> tuple[float, ...]:
        line = _line_state(s, side, y, candidate)
        contact = _contact_state(s, candidate)
        acceleration, alpha, _mass, _force, _torque = _projectile_acceleration(
            s, candidate, line, contact
        )
        qdot = body3d.quat_derivative_world(candidate.q, candidate.w)
        return (*candidate.v, *qdot, *acceleration, *alpha)

    def shifted(base: ProjectileRuntime, values: tuple[float, ...], factor: float) -> ProjectileRuntime:
        return replace(
            base,
            p=tuple(base.p[i] + factor * values[i] for i in range(3)),
            q=body3d.quat_normalize(tuple(base.q[i] + factor * values[3 + i] for i in range(4))),
            v=tuple(base.v[i] + factor * values[7 + i] for i in range(3)),
            w=tuple(base.w[i] + factor * values[10 + i] for i in range(3)),
        )

    d1 = derivative(runtime)
    d2 = derivative(shifted(runtime, d1, 0.5 * dt))
    d3 = derivative(shifted(runtime, d2, 0.5 * dt))
    d4 = derivative(shifted(runtime, d3, dt))
    combined = tuple((d1[i] + 2.0 * d2[i] + 2.0 * d3[i] + d4[i]) / 6.0 for i in range(13))
    updated = shifted(runtime, combined, dt)
    runtime.p, runtime.q, runtime.v, runtime.w = updated.p, updated.q, updated.v, updated.w


def _settling_gate_passes(s: Scenario, metrics: dict[str, Any]) -> bool:
    body = metrics["body"]
    if not (
        body["maximum_segment_speed_m_per_s"] <= s.proof_max_body_speed_m_per_s
        and body["maximum_segment_angular_speed_rad_per_s"] <= s.proof_max_body_angular_speed_rad_per_s
        and body["maximum_segment_acceleration_m_per_s2"] <= s.proof_max_body_acceleration_m_per_s2
        and body["maximum_segment_angular_acceleration_rad_per_s2"] <= s.proof_max_body_angular_acceleration_rad_per_s2
    ):
        return False
    return all(
        row["speed_m_per_s"] <= s.proof_max_projectile_speed_m_per_s
        and row["angular_speed_rad_per_s"] <= s.proof_max_projectile_angular_speed_rad_per_s
        and row["acceleration_m_per_s2"] <= s.proof_max_projectile_acceleration_m_per_s2
        and row["angular_acceleration_rad_per_s2"] <= s.proof_max_projectile_angular_acceleration_rad_per_s2
        and row["retained_contact_speed_m_per_s"] <= s.proof_max_contact_speed_m_per_s
        and row["current_axis_misalignment_rad"] <= s.proof_max_retained_alignment_rad
        and row["seated_radial_offset_m"] <= s.retained_max_radial_offset_m
        and row["keeper_bearing_deflection_m"] >= s.retained_min_keeper_deflection_m
        and row["angular_stop_margin_rad"] >= s.retained_min_stop_margin_rad
        for row in metrics["projectiles"].values()
    )


def _system_momenta(
    s: Scenario,
    y: tuple[float, ...],
    runtimes: dict[str, ProjectileRuntime],
) -> tuple[Vec3, Vec3]:
    linear, angular = body3d._momenta(s.body, y)
    for runtime in runtimes.values():
        projectile_linear = body3d.scale(runtime.v, s.projectile_mass_kg)
        spin = body3d.mat_vec(
            body3d.diagonal_world(runtime.q, s.projectile_inertia_kg_m2),
            runtime.w,
        )
        linear = body3d.add(linear, projectile_linear)
        angular = body3d.add(
            angular,
            body3d.add(body3d.cross(runtime.p, projectile_linear), spin),
        )
    return linear, angular


def _axis_initial(s: Scenario) -> AxisState:
    return AxisState(
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
        s.drive.ambient_deg_c, s.drive.ambient_deg_c,
    )


def _record_sample(
    s: Scenario,
    time_s: float,
    y: tuple[float, ...],
    runtimes: dict[str, ProjectileRuntime],
    support_force: Vec3,
    support_torque: Vec3,
    supervisor: str,
    soc: float,
    bus_voltage: float,
    axes: dict[str, AxisState],
    proof_targets: dict[str, float],
    proof_tension_rates: dict[str, float],
    holding_brake_applied: bool,
) -> dict[str, Any]:
    kin = body3d._kinematics(s.body, y)
    row: dict[str, Any] = {
        "time_s": time_s, "supervisor": supervisor,
        "body_com_m": list(kin["com"]), "body_com_velocity_m_per_s": list(kin["com_v"]),
        "support_force_n": list(support_force), "support_torque_n_m": list(support_torque),
        "battery_soc": soc, "bus_voltage_v": bus_voltage,
    }
    for side in ("left", "right"):
        runtime = runtimes[side]
        line, contact = _line_state(s, side, y, runtime), _contact_state(s, runtime)
        row[side] = {
            "state": runtime.state, "position_m": list(runtime.p), "velocity_m_per_s": list(runtime.v),
            "paid_length_m": runtime.paid_length_m, "chord_m": line["chord"],
            "tension_n": line["tension"], "payout_speed_m_per_s": line["payout"],
            "command_retrieval_speed_m_per_s": axes[side].command_speed_m_per_s,
            "axis_surface_speed_m_per_s": axes[side].omega_rad_per_s * s.capstan_radius_m,
            "phase_current_a": axes[side].phase_current_a,
            "phase_command_a": axes[side].phase_command_a,
            "target_tension_n": proof_targets[side],
            "sampled_tension_rate_n_per_s": proof_tension_rates[side],
            "holding_brake_applied": holding_brake_applied,
            "penetration_m": contact["penetration"], "normal_contact_n": contact["normal_force"],
            "keeper_force_n": contact["keeper_force"], "keeper_closed": runtime.keeper_closed,
        }
    return row


def simulate_case(
    s: Scenario,
    case: Case,
    *,
    flight_dt_s: float | None = None,
    contact_dt_s: float | None = None,
    proof_dt_s: float | None = None,
) -> Result:
    flight_dt = s.flight_dt_s if flight_dt_s is None else flight_dt_s
    contact_dt = s.contact_dt_s if contact_dt_s is None else contact_dt_s
    proof_dt = s.proof_dt_s if proof_dt_s is None else proof_dt_s
    if min(flight_dt, contact_dt, proof_dt) <= 0.0:
        raise AnchorA5BError("A5B time steps must be positive")
    y, runtimes, launch_body_impulse = _initial_runtime(s)
    initial_linear_momentum, initial_angular_momentum = _system_momenta(s, y, runtimes)
    external_linear_impulse = (0.0, 0.0, 0.0)
    external_angular_impulse = (0.0, 0.0, 0.0)
    axes = {"left": _axis_initial(s), "right": _axis_initial(s)}
    events: list[dict[str, float | str]] = [
        {"event": "simultaneous_a1_muzzle_exit_handoff", "time_s": 0.0},
        {"event": "standing_support_active" if case.support_enabled else "standing_support_absent", "time_s": 0.0},
    ]
    supervisor, fault = "FLIGHT", "NONE"
    time_s = 0.0
    next_output = 0.0
    samples: list[dict[str, Any]] = []
    soc = 0.80
    battery_temp = s.drive.ambient_deg_c
    bus_voltage = s.drive.ocv_v(soc)
    proof_hold = 0.0
    proof_window: dict[str, Any] | None = None
    proof_controller_elapsed = 0.0
    proof_targets = {"left": 0.0, "right": 0.0}
    proof_taut = {"left": False, "right": False}
    proof_last_control_tensions = {"left": s.exit_tension_n, "right": s.exit_tension_n}
    proof_filtered_tensions = {"left": s.exit_tension_n, "right": s.exit_tension_n}
    proof_raw_tension_rates = {"left": 0.0, "right": 0.0}
    proof_tension_rates = {"left": 0.0, "right": 0.0}
    holding_brake_applied = False
    clutch_time: float | None = None
    clutch_event = False
    structural_proof = False
    maximum_joint_gap = maximum_joint_vgap = 0.0
    maximum_support = 0.0
    line_force_closure = 0.0
    terminal = "TIMEOUT"
    if not case.support_enabled:
        fault = "SUPPORT_INTERLOCK_OPEN"
        terminal = "FAULT_BLOCKED_I2"
        events.append({"event": "fault_SUPPORT_INTERLOCK_OPEN", "time_s": 0.0})

    while fault == "NONE" and time_s < s.duration_s - 1e-12:
        # Resolve the stiff bumper/keeper transient at A3's 10 us scale.  Once
        # 50 ms has elapsed after first contact, the retained contact is in its
        # quasi-static bearing phase and can return to the 0.2 ms system step.
        contact_phase = any(
            r.contact_time_s is not None and time_s <= r.contact_time_s + 0.050
            for r in runtimes.values()
        )
        proof_phase = clutch_time is not None and time_s >= clutch_time
        dt = proof_dt if proof_phase else (contact_dt if contact_phase else flight_dt)
        dt = min(dt, s.duration_s - time_s)

        line_states = {side: _line_state(s, side, y, runtimes[side]) for side in ("left", "right")}
        contact_states = {side: _contact_state(s, runtimes[side]) for side in ("left", "right")}

        for side in ("left", "right"):
            runtime, contact = runtimes[side], contact_states[side]
            if runtime.contact_time_s is None and contact["penetration"] >= 0.0:
                runtime.contact_time_s = time_s
                lateral, vertical = abs(contact["tangent"][0]), abs(contact["tangent"][1])
                incidence = math.acos(_clamp(body3d.dot(body3d.unit(runtime.v), s.inward_normal), -1.0, 1.0))
                runtime.contact_lateral_m = lateral
                runtime.contact_vertical_m = vertical
                runtime.contact_alignment_rad = contact["alignment"]
                runtime.contact_incidence_rad = incidence
                runtime.geometry_eligible = (
                    lateral <= s.throat_half_width_m
                    and vertical <= s.throat_half_height_m
                    and contact["alignment"] <= s.maximum_axis_misalignment_rad
                    and incidence <= s.maximum_axis_misalignment_rad
                )
                runtime.state = "RECEIVER_CONTACT" if runtime.geometry_eligible else "GEOMETRY_REJECTED"
                events.append({"event": f"{side}_receiver_first_contact", "time_s": time_s})
            if runtime.contact_time_s is not None and runtime.pocket_time_s is None and contact["penetration"] >= s.keeper_depth_m:
                runtime.pocket_time_s = time_s
                events.append({"event": f"{side}_keeper_depth_crossed", "time_s": time_s})
            keeper_enabled = case.left_keeper_enabled if side == "left" else case.right_keeper_enabled
            if (
                keeper_enabled and runtime.geometry_eligible and runtime.pocket_time_s is not None
                and not runtime.keeper_closed and time_s >= runtime.pocket_time_s + s.keeper_delay_s
                and contact["penetration"] >= s.keeper_depth_m
            ):
                runtime.keeper_closed = True
                runtime.keeper_close_time_s = time_s
                runtime.retained_reference_q = runtime.q
                runtime.state = "KEEPER_CLOSED"
                events.append({"event": f"{side}_positive_keeper_closed", "time_s": time_s})

        all_keeper = all(r.keeper_closed for r in runtimes.values())
        all_stopped = all(r.output_stop_time_s is not None for r in runtimes.values())
        catch_enabled = {
            "left": case.left_catch_brake_enabled,
            "right": case.right_catch_brake_enabled,
        }
        if all_keeper and any(not enabled for enabled in catch_enabled.values()):
            latest_close = max(r.keeper_close_time_s or 0.0 for r in runtimes.values())
            if time_s >= latest_close + 0.100:
                moving = any(abs(r.output_omega_rad_per_s) > 1e-3 for r in runtimes.values())
                fault = "CATCH_BRAKE_FAILED_OUTPUT_MOVING" if moving else "CATCH_BRAKE_NOT_VERIFIED"

        if all_keeper and all_stopped and clutch_time is None:
            clutch_time = max(r.output_stop_time_s or 0.0 for r in runtimes.values()) + s.clutch_delay_s
            supervisor = "KEEPER_LOAD_BEARING_OUTPUT_STOPPED"
        if clutch_time is not None and time_s >= clutch_time and not clutch_event:
            if not all(catch_enabled.values()):
                fault = "CATCH_BRAKE_NOT_VERIFIED"
            else:
                for side in ("left", "right"):
                    enabled = case.left_clutch_enabled if side == "left" else case.right_clutch_enabled
                    if enabled and abs(runtimes[side].output_omega_rad_per_s) <= s.drive.clutch_engagement_speed_limit_rad_per_s:
                        axes[side].clutch_locked = True
                        runtimes[side].paid_length_at_clutch_m = runtimes[side].paid_length_m
                    else:
                        fault = f"{side.upper()}_CLUTCH_INTERLOCK"
                if fault == "NONE":
                    supervisor = "OPERATIONAL_SEAT_PROOF"
                    events.append({"event": "both_common_drivetrain_clutches_locked", "time_s": time_s})
                    events.append({"event": "catch_brakes_released_after_clutch_lock", "time_s": time_s})
            clutch_event = True

        controller_update = False
        if all(axis.clutch_locked for axis in axes.values()) and fault == "NONE":
            proof_controller_elapsed += dt
            if proof_controller_elapsed + 1e-12 >= s.drive.controller_period_s:
                controller_update = True
                proof_controller_elapsed -= s.drive.controller_period_s

        dc_power = 0.0
        for side in ("left", "right"):
            runtime, line = runtimes[side], line_states[side]
            old_omega = runtime.output_omega_rad_per_s
            if axes[side].clutch_locked and fault == "NONE":
                if controller_update:
                    period = s.drive.controller_period_s
                    proof_raw_tension_rates[side] = (
                        line["tension"] - proof_last_control_tensions[side]
                    ) / period
                    proof_last_control_tensions[side] = line["tension"]
                    previous_filtered_tension = proof_filtered_tensions[side]
                    filter_fraction = period / (s.proof_tension_filter_tau_s + period)
                    proof_filtered_tensions[side] += filter_fraction * (
                        line["tension"] - proof_filtered_tensions[side]
                    )
                    proof_tension_rates[side] = (
                        proof_filtered_tensions[side] - previous_filtered_tension
                    ) / period
                    if not proof_taut[side] and line["tension"] >= s.proof_taut_threshold_n:
                        proof_taut[side] = True
                        proof_targets[side] = min(line["tension"], s.proof_target_n)
                        proof_filtered_tensions[side] = line["tension"]
                        proof_tension_rates[side] = 0.0
                        axes[side].integral_a = 0.0
                        events.append({"event": f"{side}_tether_taut_controlled_ramp_started", "time_s": time_s})

                    if proof_taut[side]:
                        control_target = s.proof_control_target_fraction * s.proof_target_n
                        proof_targets[side] = min(
                            control_target,
                            proof_targets[side] + s.proof_target_ramp_n_per_s * period,
                        )
                        tension_error = proof_targets[side] - line["tension"]
                        requested = _clamp(
                            s.proof_tension_speed_gain * tension_error
                            - s.proof_tension_rate_damping_gain_m_per_n * proof_raw_tension_rates[side],
                            -s.proof_max_relax_speed_m_per_s,
                            s.proof_max_taut_speed_m_per_s,
                        )
                    else:
                        requested = s.proof_max_speed_m_per_s
                        axes[side].integral_a = 0.0

                    change = s.drive.speed_slew_m_per_s2 * period
                    axes[side].command_speed_m_per_s += _clamp(
                        requested - axes[side].command_speed_m_per_s,
                        -change,
                        change,
                    )
                    surface = axes[side].omega_rad_per_s * s.capstan_radius_m
                    speed_error = axes[side].command_speed_m_per_s - surface
                    if proof_taut[side]:
                        axes[side].integral_a = _clamp(
                            axes[side].integral_a + s.drive.speed_ki_a_per_m * speed_error * period,
                            -s.proof_integral_limit_a,
                            s.proof_integral_limit_a,
                        )
                    feed = line["tension"] * s.capstan_radius_m / (
                        s.drive.motor_kt_n_m_per_a * s.drive.total_ratio * s.drive.gearbox_motoring_efficiency
                    ) + s.drive.motor_no_load_current_a
                    axes[side].phase_command_a = (
                        feed
                        + s.drive.speed_kp_a_per_m_per_s * speed_error
                        + axes[side].integral_a
                    )
                if holding_brake_applied:
                    axes[side].command_speed_m_per_s = 0.0
                    axes[side].phase_command_a = 0.0
                    axes[side].integral_a = 0.0
                axis_diag = update_drive_axis(
                    s.drive, axes[side], line["tension"],
                    1.0 if holding_brake_applied else 0.0,
                    bus_voltage, dt,
                )
                dc_power += float(axis_diag["dc_power"])
                axes[side].retrieved_m += 0.5 * (
                    -old_omega + axes[side].omega_rad_per_s
                ) * s.capstan_radius_m * dt
                runtime.output_omega_rad_per_s = -axes[side].omega_rad_per_s
                runtime.state = "OPERATIONAL_SEAT_PROOF"
            else:
                payout_speed = max(0.0, runtime.output_omega_rad_per_s * s.capstan_radius_m)
                brake_active = (
                    runtime.keeper_close_time_s is not None
                    and time_s >= runtime.keeper_close_time_s + s.catch_brake_delay_s
                    and catch_enabled[side]
                )
                resistance = s.guide_drag_n + s.payout_damping_n_s_per_m * payout_speed
                if brake_active:
                    resistance += s.catch_brake_force_n
                acceleration = (line["tension"] - resistance) / s.output_equivalent_mass_kg if payout_speed > 0.0 else 0.0
                next_speed = max(0.0, payout_speed + acceleration * dt)
                runtime.output_omega_rad_per_s = next_speed / s.capstan_radius_m
                if brake_active:
                    runtime.brake_work_j += s.catch_brake_force_n * 0.5 * (payout_speed + next_speed) * dt
                if brake_active and payout_speed > 0.0 and next_speed == 0.0 and runtime.output_stop_time_s is None:
                    runtime.output_stop_time_s = time_s + dt
                    runtime.state = "KEEPER_LOAD_BEARING_OUTPUT_STOPPED"
                    events.append({"event": f"{side}_catch_brake_output_stopped", "time_s": time_s + dt})
            average_omega = 0.5 * (old_omega + runtime.output_omega_rad_per_s)
            runtime.output_angle_rad += average_omega * dt
            runtime.paid_length_m += average_omega * s.capstan_radius_m * dt
            runtime.last_tension_n = line["tension"]
            runtime.last_chord_m = line["chord"]
            runtime.last_payout_m_per_s = line["payout"]
            if runtime.paid_length_m >= _case_total_length(s, case, side):
                fault = f"{side.upper()}_TETHER_END_STOP"

        if dc_power != 0.0:
            battery_current, bus_voltage, _regen_limit, _limited = _battery_state(s.drive, soc, dc_power)
            soc -= battery_current * dt / (s.drive.battery_pack_capacity_a_h * 3600.0)
            battery_loss = battery_current * battery_current * s.drive.battery_resistance_ohm
            battery_temp += (
                battery_loss - (battery_temp - s.drive.ambient_deg_c) / s.drive.battery_thermal_resistance_k_per_w
            ) / s.drive.battery_thermal_capacitance_j_per_k * dt

        # Use one set of line forces for both ends during the step.  Receiver
        # reaction is external and therefore is not applied directly to body.
        support, support_torque = _support_wrench(s, case, y)
        pre_body_kin = body3d._kinematics(s.body, y)
        lower_external = body3d.add(
            support,
            (0.0, -s.body.lower_mass_kg * s.gravity_m_per_s2, 0.0),
        )
        lower_external = body3d.add(
            lower_external,
            body3d.scale(pre_body_kin["vl"], -s.body.air_drag_each_n_s_per_m),
        )
        upper_external = body3d.add(
            (0.0, -s.body.upper_mass_kg * s.gravity_m_per_s2, 0.0),
            body3d.scale(pre_body_kin["vu"], -s.body.air_drag_each_n_s_per_m),
        )
        body_external = body3d.add(lower_external, upper_external)
        body_external_torque = body3d.add(
            support_torque,
            body3d.add(
                body3d.cross(pre_body_kin["pl"], lower_external),
                body3d.cross(pre_body_kin["pu"], upper_external),
            ),
        )
        external_linear_impulse = body3d.add(
            external_linear_impulse, body3d.scale(body_external, dt)
        )
        external_angular_impulse = body3d.add(
            external_angular_impulse, body3d.scale(body_external_torque, dt)
        )
        lf = body3d.add(line_states["left"]["lower_force"], line_states["right"]["lower_force"])
        uf = body3d.add(line_states["left"]["upper_force"], line_states["right"]["upper_force"])
        lt = body3d.add(line_states["left"]["lower_torque"], line_states["right"]["lower_torque"])
        ut = body3d.add(line_states["left"]["upper_torque"], line_states["right"]["upper_torque"])
        lf = body3d.add(lf, support)
        y = body3d.body_rk4_step_external(
            s.body, y, dt,
            lambda _state, lf=lf, lt=lt, uf=uf, ut=ut, st=support_torque: (
                lf, body3d.add(lt, st), uf, ut
            ),
        )

        for side in ("left", "right"):
            runtime = runtimes[side]
            retained = runtime.contact_time_s is not None
            impact_transient = (
                retained
                and runtime.contact_time_s is not None
                and time_s <= runtime.contact_time_s + 0.050
            )
            substeps = max(1, math.ceil(dt / contact_dt)) if impact_transient else 1
            sub_dt = dt / substeps
            for _ in range(substeps):
                line = _line_state(s, side, y, runtime)
                contact = _contact_state(s, runtime)
                _acceleration, _alpha, _mass, external_force, external_torque = _projectile_acceleration(
                    s, runtime, line, contact
                )
                external_linear_impulse = body3d.add(
                    external_linear_impulse, body3d.scale(external_force, sub_dt)
                )
                external_angular_impulse = body3d.add(
                    external_angular_impulse,
                    body3d.scale(
                        body3d.add(body3d.cross(runtime.p, external_force), external_torque),
                        sub_dt,
                    ),
                )
                _projectile_rk4_step(s, side, y, runtime, sub_dt)
                runtime.contact_impulse = body3d.add(runtime.contact_impulse, body3d.scale(contact["force"], sub_dt))
                runtime.target_impulse = body3d.sub(runtime.target_impulse, body3d.scale(contact["force"], sub_dt))
                if contact["normal_force"] > 0.0:
                    runtime.contact_damping_loss_j += (
                        s.contact_c_n_s_per_m * contact["normal_speed"] ** 2
                        + s.tangent_c_n_s_per_m * body3d.dot(contact["tangent_v"], contact["tangent_v"])
                    ) * sub_dt
                if line["tension"] > 0.0:
                    runtime.cable_damping_loss_j += (
                        s.cable.reduced_axial_damping_n_s_per_m
                        * (line["radial"] - line["payout"]) ** 2 * sub_dt
                    )
                runtime.peak_contact_n = max(runtime.peak_contact_n, contact["normal_force"])
                runtime.peak_keeper_n = max(runtime.peak_keeper_n, contact["keeper_force"])
                if contact["normal_force"] > s.impact_capacity_n:
                    fault = f"{side.upper()}_RECEIVER_OVERLOAD"
                if contact["keeper_force"] > s.keeper_capacity_n:
                    runtime.keeper_closed = False
                    fault = f"{side.upper()}_KEEPER_OVERLOAD"
                if runtime.contact_time_s is not None and not runtime.keeper_closed and contact["penetration"] < -0.002 and contact["normal_speed"] < 0.0:
                    fault = f"{side.upper()}_NOT_RETAINED"

        kernel = body3d.body_derivative(s.body, y, lower_force_n=support)
        maximum_joint_gap = max(maximum_joint_gap, kernel.joint_position_gap_m)
        maximum_joint_vgap = max(maximum_joint_vgap, kernel.joint_velocity_gap_m_per_s)
        maximum_support = max(maximum_support, body3d.norm(support))
        for side in ("left", "right"):
            line = line_states[side]
            line_force_closure = max(
                line_force_closure,
                body3d.norm(body3d.add(line["force_projectile"], body3d.add(line["lower_force"], line["upper_force"]))),
            )

        time_s += dt
        if time_s + 1e-12 >= next_output:
            samples.append(_record_sample(
                s, time_s, y, runtimes, support, support_torque, supervisor, soc, bus_voltage,
                axes, proof_targets, proof_tension_rates, holding_brake_applied,
            ))
            next_output += s.output_interval_s

        if fault != "NONE":
            terminal = "FAULT_BLOCKED_I2"
            events.append({"event": f"fault_{fault}", "time_s": time_s})
            break

        current_lines = {side: _line_state(s, side, y, runtimes[side]) for side in ("left", "right")}
        body_speed = body3d.norm(body3d._kinematics(s.body, y)["com_v"])
        brake_capture_ready = (
            not holding_brake_applied
            and supervisor == "OPERATIONAL_SEAT_PROOF"
            and all(
                proof_targets[side] >= s.proof_control_target_fraction * s.proof_target_n - 1e-9
                for side in ("left", "right")
            )
            and all(
                s.proof_brake_capture_min_fraction * s.proof_target_n
                <= current_lines[side]["tension"]
                <= s.proof_brake_capture_max_fraction * s.proof_target_n
                and body3d.norm(runtimes[side].v) <= s.proof_brake_engage_max_projectile_speed_m_per_s
                for side in ("left", "right")
            )
            and body_speed <= s.proof_brake_engage_max_body_speed_m_per_s
        )
        if brake_capture_ready:
            holding_brake_applied = True
            for side in ("left", "right"):
                axes[side].command_speed_m_per_s = 0.0
                axes[side].phase_command_a = 0.0
                axes[side].integral_a = 0.0
            events.append({"event": "both_spring_applied_holding_brakes_engaged", "time_s": time_s})
        settling_metrics = _settling_metrics(s, case, y, runtimes)
        both_proof = all(
            s.proof_min_fraction * s.proof_target_n <= current_lines[side]["tension"] <= s.proof_max_fraction * s.proof_target_n
            and proof_targets[side] >= s.proof_control_target_fraction * s.proof_target_n - 1e-9
            and abs(proof_tension_rates[side]) <= s.proof_max_tension_rate_n_per_s
            and abs(proof_raw_tension_rates[side]) <= s.proof_max_tension_rate_n_per_s
            and abs(current_lines[side]["payout"]) <= s.proof_max_line_speed_m_per_s
            for side in ("left", "right")
        ) and _settling_gate_passes(s, settling_metrics)
        keepers_bearing = all(_contact_state(s, r)["keeper_force"] > 0.0 for r in runtimes.values())
        proof_candidate = (
            supervisor == "OPERATIONAL_SEAT_PROOF"
            and holding_brake_applied
            and both_proof
            and keepers_bearing
        )
        window_ok = False
        if proof_candidate:
            if proof_window is None:
                proof_window = {
                    "start_p": {side: runtimes[side].p for side in ("left", "right")},
                    "start_q": {side: runtimes[side].q for side in ("left", "right")},
                    "minimum_tension_n": {side: current_lines[side]["tension"] for side in ("left", "right")},
                    "maximum_tension_n": {side: current_lines[side]["tension"] for side in ("left", "right")},
                    "maximum_position_excursion_m": {"left": 0.0, "right": 0.0},
                    "maximum_attitude_excursion_rad": {"left": 0.0, "right": 0.0},
                }
            for side in ("left", "right"):
                proof_window["minimum_tension_n"][side] = min(
                    proof_window["minimum_tension_n"][side], current_lines[side]["tension"]
                )
                proof_window["maximum_tension_n"][side] = max(
                    proof_window["maximum_tension_n"][side], current_lines[side]["tension"]
                )
                proof_window["maximum_position_excursion_m"][side] = max(
                    proof_window["maximum_position_excursion_m"][side],
                    body3d.norm(body3d.sub(runtimes[side].p, proof_window["start_p"][side])),
                )
                attitude_delta = body3d.quat_mul(
                    runtimes[side].q,
                    body3d.quat_conjugate(proof_window["start_q"][side]),
                )
                proof_window["maximum_attitude_excursion_rad"][side] = max(
                    proof_window["maximum_attitude_excursion_rad"][side],
                    body3d.norm(body3d.quat_rotation_vector(attitude_delta)),
                )
            window_ok = all(
                proof_window["maximum_tension_n"][side] - proof_window["minimum_tension_n"][side]
                <= s.proof_max_tension_span_n
                and proof_window["maximum_position_excursion_m"][side]
                <= s.proof_max_position_excursion_m
                and proof_window["maximum_attitude_excursion_rad"][side]
                <= s.proof_max_attitude_excursion_rad
                for side in ("left", "right")
            )
        if proof_candidate and window_ok:
            proof_hold += dt
            if proof_hold >= s.proof_hold_s:
                terminal = "READY_FOR_I2_SNAPSHOT" if case.support_enabled else "UNSUPPORTED_GEOMETRY_REJECTED"
                supervisor = "OPERATIONAL_SEAT_PROOF_PASSED"
                events.append({"event": "motor_generated_operational_seat_proof_passed", "time_s": time_s})
                break
        else:
            proof_hold = 0.0
            proof_window = None

    support, support_torque = _support_wrench(s, case, y)
    final_lines = {side: _line_state(s, side, y, runtimes[side]) for side in ("left", "right")}
    final_contacts = {side: _contact_state(s, runtimes[side]) for side in ("left", "right")}
    final_settling_metrics = _settling_metrics(s, case, y, runtimes)
    final_linear_momentum, final_angular_momentum = _system_momenta(s, y, runtimes)
    linear_momentum_residual = body3d.sub(
        body3d.sub(final_linear_momentum, initial_linear_momentum), external_linear_impulse
    )
    angular_momentum_residual = body3d.sub(
        body3d.sub(final_angular_momentum, initial_angular_momentum), external_angular_impulse
    )
    snapshot = None
    if terminal == "READY_FOR_I2_SNAPSHOT":
        snapshot = _build_snapshot(
            s, case, time_s, y, runtimes, axes, support, support_torque, supervisor,
            soc, battery_temp, bus_voltage, proof_hold,
            proof_controller_elapsed, proof_targets, proof_filtered_tensions,
            proof_tension_rates, proof_raw_tension_rates,
            holding_brake_applied,
            proof_window,
            launch_body_impulse, initial_linear_momentum, final_linear_momentum,
            external_linear_impulse, linear_momentum_residual,
            initial_angular_momentum, final_angular_momentum,
            external_angular_impulse, angular_momentum_residual,
            final_lines, final_contacts,
        )
    summary = {
        "case": case.name, "terminal_state": terminal, "fault_code": fault,
        "ready_for_i2_snapshot": snapshot is not None,
        "operational_seat_proof_passed": snapshot is not None,
        "structural_proof_passed": structural_proof,
        "support_active_at_handoff": bool(snapshot is not None and case.support_enabled),
        "terminal_time_s": time_s,
        "left_tension_n": final_lines["left"]["tension"],
        "right_tension_n": final_lines["right"]["tension"],
        "left_peak_contact_n": runtimes["left"].peak_contact_n,
        "right_peak_contact_n": runtimes["right"].peak_contact_n,
        "left_peak_keeper_n": runtimes["left"].peak_keeper_n,
        "right_peak_keeper_n": runtimes["right"].peak_keeper_n,
        "left_contact_geometry": {
            "eligible": runtimes["left"].geometry_eligible,
            "lateral_m": _finite_or_none(runtimes["left"].contact_lateral_m),
            "vertical_m": _finite_or_none(runtimes["left"].contact_vertical_m),
            "alignment_deg": _finite_or_none(math.degrees(runtimes["left"].contact_alignment_rad)),
            "incidence_deg": _finite_or_none(math.degrees(runtimes["left"].contact_incidence_rad)),
        },
        "right_contact_geometry": {
            "eligible": runtimes["right"].geometry_eligible,
            "lateral_m": _finite_or_none(runtimes["right"].contact_lateral_m),
            "vertical_m": _finite_or_none(runtimes["right"].contact_vertical_m),
            "alignment_deg": _finite_or_none(math.degrees(runtimes["right"].contact_alignment_rad)),
            "incidence_deg": _finite_or_none(math.degrees(runtimes["right"].contact_incidence_rad)),
        },
        "maximum_joint_position_gap_m": maximum_joint_gap,
        "maximum_joint_velocity_gap_m_per_s": maximum_joint_vgap,
        "maximum_support_force_n": maximum_support,
        "final_support_torque_n_m": list(support_torque),
        "maximum_internal_line_force_closure_n": line_force_closure,
        "receiver_contact_reaction_closure_n_s": max(
            body3d.norm(body3d.add(r.contact_impulse, r.target_impulse)) for r in runtimes.values()
        ),
        "global_linear_momentum_residual_n_s": body3d.norm(linear_momentum_residual),
        "global_angular_momentum_residual_n_m_s": body3d.norm(angular_momentum_residual),
        "battery_soc": soc, "battery_temperature_deg_c": battery_temp,
        "proof_target_tension_n": dict(proof_targets),
        "proof_tension_rate_n_per_s": dict(proof_tension_rates),
        "proof_filtered_tension_n": dict(proof_filtered_tensions),
        "proof_raw_tension_rate_n_per_s": dict(proof_raw_tension_rates),
        "holding_brake_applied": holding_brake_applied,
        "settling_metrics": final_settling_metrics,
        "settling_window": None if proof_window is None else {
            "tension_span_n": {
                side: proof_window["maximum_tension_n"][side] - proof_window["minimum_tension_n"][side]
                for side in ("left", "right")
            },
            "maximum_position_excursion_m": dict(proof_window["maximum_position_excursion_m"]),
            "maximum_attitude_excursion_deg": {
                side: math.degrees(proof_window["maximum_attitude_excursion_rad"][side])
                for side in ("left", "right")
            },
        },
        "cable_component_id": s.cable.component_id,
    }
    return Result(case, tuple(samples), tuple(events), summary, snapshot)


def run_all_cases(s: Scenario) -> dict[str, Result]:
    return {case.name: simulate_case(s, case) for case in s.cases}


def _axis_dict(axis: AxisState) -> dict[str, Any]:
    return asdict(axis)


def _build_snapshot(
    s: Scenario,
    case: Case,
    time_s: float,
    y: tuple[float, ...],
    runtimes: dict[str, ProjectileRuntime],
    axes: dict[str, AxisState],
    support: Vec3,
    support_torque: Vec3,
    supervisor: str,
    soc: float,
    battery_temp: float,
    bus_voltage: float,
    proof_hold: float,
    proof_controller_elapsed: float,
    proof_targets: dict[str, float],
    proof_filtered_tensions: dict[str, float],
    proof_tension_rates: dict[str, float],
    proof_raw_tension_rates: dict[str, float],
    holding_brake_applied: bool,
    proof_window: dict[str, Any] | None,
    launch_body_impulse: Vec3,
    initial_linear_momentum: Vec3,
    final_linear_momentum: Vec3,
    external_linear_impulse: Vec3,
    linear_momentum_residual: Vec3,
    initial_angular_momentum: Vec3,
    final_angular_momentum: Vec3,
    external_angular_impulse: Vec3,
    angular_momentum_residual: Vec3,
    lines: dict[str, dict[str, Any]],
    contacts: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    kin = body3d._kinematics(s.body, y)
    snapshot: dict[str, Any] = {
        "schema_version": 1,
        "status": "READY_FOR_I2_SNAPSHOT",
        "hardware_predictive": False,
        "integrity_scope": "self_consistency_checksum_not_authentication_or_proof_of_history",
        "time_s": time_s,
        "coordinate_system": {
            "axes": {"x": "right_lateral", "y": "up_vertical", "z": "forward_toward_receiver_wall"},
            "handedness": "right_handed", "quaternion_order": "w_x_y_z", "units": "SI",
        },
        "provenance": {
            "scenario_id": s.scenario_id,
            "case": case.name,
            "scenario_sha256": _sha(s.source_path),
            "model_sha256": _sha(Path(__file__).resolve()),
            "body_scenario_sha256": _sha(s.body_path),
            "body_model_sha256": _sha(Path(body3d.__file__).resolve()),
            "drive_scenario_sha256": _sha(s.drive_path),
            "drive_model_sha256": _sha(Path(drive_model.__file__).resolve()),
            "drive_runtime_model_sha256": _sha(Path(drive_runtime_model.__file__).resolve()),
            "cable_component_sha256": _sha(s.cable_path),
            "cable_model_sha256": _sha(Path(cable_model.__file__).resolve()),
            "cable_component_id": s.cable.component_id,
            "legacy_a5_scenario_sha256": _sha(s.a5_path),
            "legacy_a3_scenario_sha256": _sha(s.a3_path),
        },
        "body": {
            "full_state_26": list(y),
            "lower": {"p_m": list(kin["pl"]), "q": list(kin["ql"]), "v_m_per_s": list(kin["vl"]), "omega_rad_per_s": list(kin["wl"])},
            "upper": {"p_m": list(kin["pu"]), "q": list(kin["qu"]), "v_m_per_s": list(kin["vu"]), "omega_rad_per_s": list(kin["wu"])},
            "whole_com_m": list(kin["com"]), "whole_com_velocity_m_per_s": list(kin["com_v"]),
            "ball_joint_position_gap_m": body3d.norm(body3d.sub(kin["pjl"], kin["pju"])),
            "ball_joint_velocity_gap_m_per_s": body3d.norm(body3d.sub(kin["vjl"], kin["vju"])),
        },
        "support": {
            "active": case.support_enabled,
            "force_on_lower_n": list(support),
            "torque_on_lower_n_m": list(support_torque),
            "horizontal_stiffness_n_per_m": s.support_k_horizontal_n_per_m,
            "horizontal_damping_n_s_per_m": s.support_c_horizontal_n_s_per_m,
            "vertical_stiffness_n_per_m": s.support_k_vertical_n_per_m,
            "vertical_damping_n_s_per_m": s.support_c_vertical_n_s_per_m,
            "friction_coefficient": s.support_mu,
            "rotational_stiffness_n_m_per_rad": list(s.support_rotational_k_n_m_per_rad),
            "rotational_damping_n_m_s_per_rad": list(s.support_rotational_c_n_m_s_per_rad),
            "moment_capacity_n_m": s.support_moment_capacity_n_m,
            "physical_interpretation": "provisional_braced_test_fixture_not_unrestrained_human_feet",
            "release_authorized": False,
        },
        "battery": {
            "soc": soc, "temperature_deg_c": battery_temp,
            "ocv_v": s.drive.ocv_v(soc), "bus_voltage_v": bus_voltage,
        },
        "supervisor": {
            "state": supervisor, "fault_code": "NONE", "proof_hold_accumulator_s": proof_hold,
            "controller_elapsed_s": proof_controller_elapsed,
            "target_tension_n": dict(proof_targets),
            "filtered_tension_n": dict(proof_filtered_tensions),
            "sampled_tension_rate_n_per_s": dict(proof_tension_rates),
            "raw_sampled_tension_rate_n_per_s": dict(proof_raw_tension_rates),
            "structural_proof_passed": False,
            "operational_seat_proof_passed": True,
            "unsupported_lift_authorized": False,
            "settling_window": None if proof_window is None else {
                "tension_span_n": {
                    side: proof_window["maximum_tension_n"][side] - proof_window["minimum_tension_n"][side]
                    for side in ("left", "right")
                },
                "maximum_position_excursion_m": dict(proof_window["maximum_position_excursion_m"]),
                "maximum_attitude_excursion_deg": {
                    side: math.degrees(proof_window["maximum_attitude_excursion_rad"][side])
                    for side in ("left", "right")
                },
            },
        },
        "geometry_decision": anchor_geometry_report(s),
        "sides": {},
        "ledgers": {
            "launch_body_impulse_n_s": list(launch_body_impulse),
            "initial_system_linear_momentum_n_s": list(initial_linear_momentum),
            "final_system_linear_momentum_n_s": list(final_linear_momentum),
            "external_linear_impulse_n_s": list(external_linear_impulse),
            "global_linear_momentum_residual_n_s": list(linear_momentum_residual),
            "initial_system_angular_momentum_n_m_s": list(initial_angular_momentum),
            "final_system_angular_momentum_n_m_s": list(final_angular_momentum),
            "external_angular_impulse_n_m_s": list(external_angular_impulse),
            "global_angular_momentum_residual_n_m_s": list(angular_momentum_residual),
            "receiver_projectile_contact_impulse_n_s": {},
            "receiver_target_reaction_impulse_n_s": {},
            "contact_pair_impulse_residual_n_s": {},
        },
    }
    for side in ("left", "right"):
        runtime, line, contact = runtimes[side], lines[side], contacts[side]
        endpoint, endpoint_v, lower_data, upper_data = body3d._attachment_points(s.body, s.body_case, side, y)
        attachment, attachment_v, _arm = _tether_attachment(s, runtime)
        snapshot["sides"][side] = {
            "projectile": {
                "p_m": list(runtime.p), "q": list(runtime.q), "v_m_per_s": list(runtime.v),
                "omega_rad_per_s": list(runtime.w), "tether_attachment_m": list(attachment),
                "tether_attachment_velocity_m_per_s": list(attachment_v), "state": runtime.state,
            },
            "receiver": {
                "center_m": list(_receiver(s, side)), "inward_normal": list(s.inward_normal),
                "keeper_closed": runtime.keeper_closed,
                "retained_reference_q": list(runtime.retained_reference_q) if runtime.retained_reference_q is not None else None,
                "entry_geometry_eligible": runtime.geometry_eligible,
                "currently_seated": bool(
                    runtime.keeper_closed
                    and contact["penetration"] > 0.0
                    and body3d.norm(contact["tangent"]) <= s.retained_max_radial_offset_m
                    and max(0.0, s.keeper_depth_m - contact["penetration"])
                    >= s.retained_min_keeper_deflection_m
                    and s.retained_max_pivot_angle_rad - contact["alignment"]
                    >= s.retained_min_stop_margin_rad
                ),
                "capture_point_m": list(contact["capture_point"]),
                "capture_point_velocity_m_per_s": list(contact["capture_velocity"]),
                "current_axis_misalignment_deg": math.degrees(contact["alignment"]),
                "seated_radial_offset_m": body3d.norm(contact["tangent"]),
                "keeper_bearing_deflection_m": max(0.0, s.keeper_depth_m - contact["penetration"]),
                "angular_stop_margin_deg": math.degrees(s.retained_max_pivot_angle_rad - contact["alignment"]),
                "penetration_m": contact["penetration"], "normal_contact_force_n": contact["normal_force"],
                "keeper_force_n": contact["keeper_force"], "peak_normal_contact_force_n": runtime.peak_contact_n,
                "peak_keeper_force_n": runtime.peak_keeper_n,
                "contact_time_s": runtime.contact_time_s, "pocket_time_s": runtime.pocket_time_s,
                "keeper_close_time_s": runtime.keeper_close_time_s,
                "contact_damping_loss_j": runtime.contact_damping_loss_j,
            },
            "harness": {
                "fairlead_m": list(endpoint), "fairlead_velocity_m_per_s": list(endpoint_v),
                "lower_attachment_m": list(lower_data[0]), "upper_attachment_m": list(upper_data[0]),
                "upper_load_fraction": s.body.upper_load_fraction,
            },
            "cable": {
                "component_id": s.cable.component_id, "total_unstretched_length_m": s.total_cable_length_m,
                "paid_unstretched_length_m": runtime.paid_length_m,
                "stored_unstretched_length_m": s.total_cable_length_m - runtime.paid_length_m,
                "geometric_path_length_m": line["chord"],
                "extension_m": max(0.0, line["chord"] - runtime.paid_length_m),
                "strain": max(0.0, line["chord"] - runtime.paid_length_m) / runtime.paid_length_m,
                "stiffness_n_per_m": s.cable.stiffness_n_per_m(runtime.paid_length_m),
                "tension_n": line["tension"], "radial_speed_m_per_s": line["radial"],
                "payout_speed_m_per_s": line["payout"],
                "informational_deployed_cable_mass_not_in_dynamics_kg": (
                    s.cable.linear_density_kg_per_m * runtime.paid_length_m
                ),
                "damping_loss_j": runtime.cable_damping_loss_j,
            },
            "output": {
                "angle_rad_payout_positive": runtime.output_angle_rad,
                "omega_rad_per_s_payout_positive": runtime.output_omega_rad_per_s,
                "catch_brake_applied": False, "catch_brake_verified_stop": runtime.output_stop_time_s is not None,
                "catch_brake_stop_time_s": runtime.output_stop_time_s,
                "paid_length_at_clutch_engagement_m": runtime.paid_length_at_clutch_m,
                "catch_brake_work_j": runtime.brake_work_j,
                "holding_brake_fraction": 1.0 if holding_brake_applied else 0.0,
                "clutch_relative_speed_rad_per_s": runtime.output_omega_rad_per_s + axes[side].omega_rad_per_s,
            },
            "drive_axis": _axis_dict(axes[side]),
        }
        snapshot["ledgers"]["receiver_projectile_contact_impulse_n_s"][side] = list(runtime.contact_impulse)
        snapshot["ledgers"]["receiver_target_reaction_impulse_n_s"][side] = list(runtime.target_impulse)
        snapshot["ledgers"]["contact_pair_impulse_residual_n_s"][side] = body3d.norm(body3d.add(runtime.contact_impulse, runtime.target_impulse))
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    snapshot["integrity_sha256"] = hashlib.sha256(encoded).hexdigest()
    validate_i2_snapshot(s, snapshot)
    return snapshot


def _close(a: float, b: float, tolerance: float = 1e-8) -> bool:
    return math.isfinite(a) and math.isfinite(b) and abs(a - b) <= tolerance


def validate_i2_snapshot(s: Scenario, snapshot: dict[str, Any]) -> None:
    """Recompute coupled invariants and reject any reset or stale component."""
    try:
        integrity = snapshot.get("integrity_sha256")
        unsigned = deepcopy(snapshot)
        unsigned.pop("integrity_sha256", None)
        encoded = json.dumps(unsigned, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
        if integrity != hashlib.sha256(encoded).hexdigest():
            raise AnchorA5BError("snapshot integrity mismatch")
        provenance = snapshot["provenance"]
        if (
            snapshot["schema_version"] != 1
            or snapshot["status"] != "READY_FOR_I2_SNAPSHOT"
            or snapshot["hardware_predictive"] is not False
            or snapshot.get("integrity_scope") != "self_consistency_checksum_not_authentication_or_proof_of_history"
        ):
            raise AnchorA5BError("snapshot status/schema invalid")
        expected_coordinate_system = {
            "axes": {"x": "right_lateral", "y": "up_vertical", "z": "forward_toward_receiver_wall"},
            "handedness": "right_handed", "quaternion_order": "w_x_y_z", "units": "SI",
        }
        if snapshot["coordinate_system"] != expected_coordinate_system:
            raise AnchorA5BError("snapshot coordinate system changed")
        expected_hashes = {
            "scenario_sha256": _sha(s.source_path), "model_sha256": _sha(Path(__file__).resolve()),
            "body_scenario_sha256": _sha(s.body_path), "body_model_sha256": _sha(Path(body3d.__file__).resolve()),
            "drive_scenario_sha256": _sha(s.drive_path),
            "drive_model_sha256": _sha(Path(drive_model.__file__).resolve()),
            "drive_runtime_model_sha256": _sha(Path(drive_runtime_model.__file__).resolve()),
            "cable_component_sha256": _sha(s.cable_path),
            "cable_model_sha256": _sha(Path(cable_model.__file__).resolve()),
            "legacy_a5_scenario_sha256": _sha(s.a5_path),
            "legacy_a3_scenario_sha256": _sha(s.a3_path),
        }
        if any(provenance.get(key) != value for key, value in expected_hashes.items()):
            raise AnchorA5BError("snapshot provenance hash mismatch")
        if provenance["cable_component_id"] != s.cable.component_id:
            raise AnchorA5BError("snapshot cable identity mismatch")
        if provenance.get("scenario_id") != s.scenario_id or provenance.get("case") != "nominal_supported_dual":
            raise AnchorA5BError("snapshot scenario/case semantics changed")
        if not math.isfinite(float(snapshot["time_s"])) or float(snapshot["time_s"]) <= 0.0:
            raise AnchorA5BError("snapshot time is invalid")
        y = tuple(float(v) for v in snapshot["body"]["full_state_26"])
        if len(y) != 26:
            raise AnchorA5BError("snapshot body state must have 26 values")
        kin = body3d._kinematics(s.body, y)
        if abs(sum(v * v for v in kin["ql"]) - 1.0) > 1e-10 or abs(sum(v * v for v in kin["qu"]) - 1.0) > 1e-10:
            raise AnchorA5BError("snapshot body quaternion is not normalized")
        for segment, prefix in (("lower", "l"), ("upper", "u")):
            row = snapshot["body"][segment]
            for key, expected in (
                ("p_m", kin[f"p{prefix}"]),
                ("q", kin[f"q{prefix}"]),
                ("v_m_per_s", kin[f"v{prefix}"]),
                ("omega_rad_per_s", kin[f"w{prefix}"]),
            ):
                if body3d.norm(body3d.sub(tuple(float(v) for v in row[key]), expected)) > 1e-9:
                    raise AnchorA5BError(f"snapshot derived {segment} {key} changed")
        if body3d.norm(body3d.sub(tuple(float(v) for v in snapshot["body"]["whole_com_m"]), kin["com"])) > 1e-9:
            raise AnchorA5BError("snapshot derived whole-body COM changed")
        if body3d.norm(body3d.sub(tuple(float(v) for v in snapshot["body"]["whole_com_velocity_m_per_s"]), kin["com_v"])) > 1e-9:
            raise AnchorA5BError("snapshot derived whole-body COM velocity changed")
        if not _close(
            float(snapshot["body"]["ball_joint_position_gap_m"]),
            body3d.norm(body3d.sub(kin["pjl"], kin["pju"])), 1e-9,
        ) or not _close(
            float(snapshot["body"]["ball_joint_velocity_gap_m_per_s"]),
            body3d.norm(body3d.sub(kin["vjl"], kin["vju"])), 1e-9,
        ):
            raise AnchorA5BError("snapshot derived body constraint state changed")
        case = next((candidate for candidate in s.cases if candidate.name == provenance["case"]), None)
        if case is None:
            raise AnchorA5BError("snapshot case is unknown")
        support_row = snapshot["support"]
        if not support_row["active"] or support_row["release_authorized"]:
            raise AnchorA5BError("A5B snapshot must retain the standing support")
        if support_row.get("physical_interpretation") != "provisional_braced_test_fixture_not_unrestrained_human_feet":
            raise AnchorA5BError("snapshot support interpretation changed")
        expected_support_force, expected_support_torque = _support_wrench(s, case, y)
        if body3d.norm(body3d.sub(expected_support_force, tuple(float(v) for v in support_row["force_on_lower_n"]))) > 1e-7:
            raise AnchorA5BError("snapshot support force is not recomputable")
        if body3d.norm(body3d.sub(expected_support_torque, tuple(float(v) for v in support_row["torque_on_lower_n_m"]))) > 1e-7:
            raise AnchorA5BError("snapshot support torque is not recomputable")
        expected_support_parameters = {
            "horizontal_stiffness_n_per_m": s.support_k_horizontal_n_per_m,
            "horizontal_damping_n_s_per_m": s.support_c_horizontal_n_s_per_m,
            "vertical_stiffness_n_per_m": s.support_k_vertical_n_per_m,
            "vertical_damping_n_s_per_m": s.support_c_vertical_n_s_per_m,
            "friction_coefficient": s.support_mu,
            "moment_capacity_n_m": s.support_moment_capacity_n_m,
        }
        if any(not _close(float(support_row[key]), value) for key, value in expected_support_parameters.items()):
            raise AnchorA5BError("snapshot support parameters changed")
        if tuple(float(v) for v in support_row["rotational_stiffness_n_m_per_rad"]) != s.support_rotational_k_n_m_per_rad:
            raise AnchorA5BError("snapshot support rotational stiffness changed")
        if tuple(float(v) for v in support_row["rotational_damping_n_m_s_per_rad"]) != s.support_rotational_c_n_m_s_per_rad:
            raise AnchorA5BError("snapshot support rotational damping changed")
        if snapshot["geometry_decision"] != anchor_geometry_report(s):
            raise AnchorA5BError("snapshot geometry decision changed")
        if (
            snapshot["supervisor"].get("state") != "OPERATIONAL_SEAT_PROOF_PASSED"
            or snapshot["supervisor"].get("fault_code") != "NONE"
            or snapshot["supervisor"]["structural_proof_passed"]
            or not snapshot["supervisor"]["operational_seat_proof_passed"]
        ):
            raise AnchorA5BError("snapshot proof semantics are invalid")
        if snapshot["supervisor"]["unsupported_lift_authorized"]:
            raise AnchorA5BError("A5B cannot authorize unsupported lift")
        if float(snapshot["supervisor"]["proof_hold_accumulator_s"]) < s.proof_hold_s:
            raise AnchorA5BError("snapshot proof hold duration is incomplete")
        settling_window = snapshot["supervisor"].get("settling_window")
        if settling_window is None or not all(
            float(settling_window["tension_span_n"][side]) <= s.proof_max_tension_span_n
            and float(settling_window["maximum_position_excursion_m"][side]) <= s.proof_max_position_excursion_m
            and math.radians(float(settling_window["maximum_attitude_excursion_deg"][side]))
            <= s.proof_max_attitude_excursion_rad
            for side in ("left", "right")
        ):
            raise AnchorA5BError("snapshot stationary-window history is invalid")
        if not 0.0 <= float(snapshot["supervisor"]["controller_elapsed_s"]) < s.drive.controller_period_s:
            raise AnchorA5BError("snapshot controller phase is invalid")
        control_target = s.proof_control_target_fraction * s.proof_target_n
        for side in ("left", "right"):
            if not _close(float(snapshot["supervisor"]["target_tension_n"][side]), control_target):
                raise AnchorA5BError(f"{side} proof control target is incomplete")
            filtered = float(snapshot["supervisor"]["filtered_tension_n"][side])
            filtered_rate = float(snapshot["supervisor"]["sampled_tension_rate_n_per_s"][side])
            raw_rate = float(snapshot["supervisor"]["raw_sampled_tension_rate_n_per_s"][side])
            if not s.proof_min_fraction * s.proof_target_n <= filtered <= s.proof_max_fraction * s.proof_target_n:
                raise AnchorA5BError(f"{side} filtered proof tension is invalid")
            if (
                abs(filtered_rate) > s.proof_max_tension_rate_n_per_s
                or abs(raw_rate) > s.proof_max_tension_rate_n_per_s
            ):
                raise AnchorA5BError(f"{side} proof filter state is invalid")
        runtime_states: dict[str, ProjectileRuntime] = {}
        for side in ("left", "right"):
            row = snapshot["sides"][side]
            p = tuple(float(v) for v in row["projectile"]["p_m"])
            q = tuple(float(v) for v in row["projectile"]["q"])
            v = tuple(float(v) for v in row["projectile"]["v_m_per_s"])
            w = tuple(float(v) for v in row["projectile"]["omega_rad_per_s"])
            if abs(sum(value * value for value in q) - 1.0) > 1e-10:
                raise AnchorA5BError(f"{side} projectile quaternion invalid")
            cable, output, axis = row["cable"], row["output"], row["drive_axis"]
            paid, stored = float(cable["paid_unstretched_length_m"]), float(cable["stored_unstretched_length_m"])
            if not _close(paid + stored, s.total_cable_length_m):
                raise AnchorA5BError(f"{side} total cable length does not close")
            runtime = ProjectileRuntime(
                side=side, p=p, q=q, v=v, w=w, paid_length_m=paid,
                output_angle_rad=float(output["angle_rad_payout_positive"]),
                output_omega_rad_per_s=float(output["omega_rad_per_s_payout_positive"]),
                keeper_closed=bool(row["receiver"]["keeper_closed"]),
                retained_reference_q=tuple(float(value) for value in row["receiver"]["retained_reference_q"]),
            )
            runtime_states[side] = runtime
            receiver = row["receiver"]
            if (
                not bool(receiver["keeper_closed"])
                or not bool(receiver["entry_geometry_eligible"])
                or not bool(receiver["currently_seated"])
            ):
                raise AnchorA5BError(f"{side} receiver is not load-bearing and eligible")
            retained_reference_q = tuple(float(value) for value in receiver["retained_reference_q"])
            if abs(sum(value * value for value in retained_reference_q) - 1.0) > 1e-10:
                raise AnchorA5BError(f"{side} retained pivot reference quaternion is invalid")
            if body3d.norm(body3d.sub(tuple(float(x) for x in receiver["center_m"]), _receiver(s, side))) > 1e-10:
                raise AnchorA5BError(f"{side} receiver center changed")
            if body3d.norm(body3d.sub(tuple(float(x) for x in receiver["inward_normal"]), s.inward_normal)) > 1e-10:
                raise AnchorA5BError(f"{side} receiver frame changed")
            contact = _contact_state(s, runtime)
            currently_seated = bool(
                runtime.keeper_closed
                and contact["penetration"] > 0.0
                and body3d.norm(contact["tangent"]) <= s.retained_max_radial_offset_m
                and max(0.0, s.keeper_depth_m - contact["penetration"])
                >= s.retained_min_keeper_deflection_m
                and s.retained_max_pivot_angle_rad - contact["alignment"]
                >= s.retained_min_stop_margin_rad
            )
            if bool(receiver["currently_seated"]) != currently_seated:
                raise AnchorA5BError(f"{side} current receiver seating is not recomputable")
            for key, expected in (
                ("penetration_m", contact["penetration"]),
                ("normal_contact_force_n", contact["normal_force"]),
                ("keeper_force_n", contact["keeper_force"]),
                ("seated_radial_offset_m", body3d.norm(contact["tangent"])),
                ("keeper_bearing_deflection_m", max(0.0, s.keeper_depth_m - contact["penetration"])),
                ("current_axis_misalignment_deg", math.degrees(contact["alignment"])),
                ("angular_stop_margin_deg", math.degrees(s.retained_max_pivot_angle_rad - contact["alignment"])),
            ):
                if not _close(float(receiver[key]), float(expected), 1e-6):
                    raise AnchorA5BError(f"{side} receiver state is not recomputable")
            if (
                float(receiver["peak_normal_contact_force_n"]) + 1e-9 < float(receiver["normal_contact_force_n"])
                or float(receiver["peak_keeper_force_n"]) + 1e-9 < float(receiver["keeper_force_n"])
                or float(receiver["contact_damping_loss_j"]) < 0.0
            ):
                raise AnchorA5BError(f"{side} receiver history fields are invalid")
            if body3d.norm(body3d.sub(tuple(float(v) for v in receiver["capture_point_m"]), contact["capture_point"])) > 1e-8:
                raise AnchorA5BError(f"{side} capture point changed")
            if body3d.norm(body3d.sub(tuple(float(v) for v in receiver["capture_point_velocity_m_per_s"]), contact["capture_velocity"])) > 1e-8:
                raise AnchorA5BError(f"{side} capture-point velocity changed")
            attachment, attachment_v, _arm = _tether_attachment(s, runtime)
            if body3d.norm(body3d.sub(attachment, tuple(float(x) for x in row["projectile"]["tether_attachment_m"]))) > 1e-8:
                raise AnchorA5BError(f"{side} projectile tether point changed")
            if body3d.norm(body3d.sub(attachment_v, tuple(float(x) for x in row["projectile"]["tether_attachment_velocity_m_per_s"]))) > 1e-8:
                raise AnchorA5BError(f"{side} projectile tether velocity changed")
            line = _line_state(s, side, y, runtime)
            fairlead = row["harness"]["fairlead_m"]
            if body3d.norm(body3d.sub(line["fairlead"], tuple(float(x) for x in fairlead))) > 1e-8:
                raise AnchorA5BError(f"{side} fairlead reset detected")
            _endpoint, _endpoint_v, lower_data, upper_data = body3d._attachment_points(s.body, s.body_case, side, y)
            if body3d.norm(body3d.sub(lower_data[0], tuple(float(x) for x in row["harness"]["lower_attachment_m"]))) > 1e-8:
                raise AnchorA5BError(f"{side} lower harness attachment changed")
            if body3d.norm(body3d.sub(upper_data[0], tuple(float(x) for x in row["harness"]["upper_attachment_m"]))) > 1e-8:
                raise AnchorA5BError(f"{side} upper harness attachment changed")
            if not _close(line["chord"], float(cable["geometric_path_length_m"])):
                raise AnchorA5BError(f"{side} path length reset detected")
            if not _close(line["tension"], float(cable["tension_n"]), 1e-6):
                raise AnchorA5BError(f"{side} tension is not recomputable")
            if not _close(s.cable.stiffness_n_per_m(paid), float(cable["stiffness_n_per_m"]), 1e-6):
                raise AnchorA5BError(f"{side} EA/L stiffness mismatch")
            if not _close(paid, float(output["angle_rad_payout_positive"]) * s.capstan_radius_m, 1e-6):
                raise AnchorA5BError(f"{side} rotor angle/cable transport mismatch")
            if not _close(
                float(output["omega_rad_per_s_payout_positive"]) + float(axis["omega_rad_per_s"]),
                float(output["clutch_relative_speed_rad_per_s"]), 1e-8,
            ) or abs(float(output["clutch_relative_speed_rad_per_s"])) > 1e-5:
                raise AnchorA5BError(f"{side} clutch speed continuity mismatch")
            if not bool(axis["clutch_locked"]) or not bool(output["catch_brake_verified_stop"]):
                raise AnchorA5BError(f"{side} output/clutch state is not handoff-ready")
            if bool(output["catch_brake_applied"]) or not _close(float(output["holding_brake_fraction"]), 1.0):
                raise AnchorA5BError(f"{side} spring-applied holding brake is not sustaining the settled proof")
            if not s.proof_min_fraction * s.proof_target_n <= float(cable["tension_n"]) <= s.proof_max_fraction * s.proof_target_n:
                raise AnchorA5BError(f"{side} operational proof tension missing")
            if abs(float(cable["payout_speed_m_per_s"])) > s.proof_max_line_speed_m_per_s:
                raise AnchorA5BError(f"{side} line has not settled for proof")
            if body3d.norm(v) > s.proof_max_projectile_speed_m_per_s:
                raise AnchorA5BError(f"{side} projectile has not settled for proof")
            if bool(axis["limiter_tripped"]) or axis["fault_code"] != "NONE":
                raise AnchorA5BError(f"{side} drive axis contains a fault")
            if (
                abs(float(axis["omega_rad_per_s"])) > 1e-5
                or abs(float(axis["phase_command_a"])) > 1e-8
                or abs(float(axis["command_speed_m_per_s"])) > 1e-10
                or abs(float(axis["integral_a"])) > 1e-10
            ):
                raise AnchorA5BError(f"{side} drive axis is not brake-held and stationary")
            paid_at_clutch = float(output["paid_length_at_clutch_engagement_m"])
            if not _close(float(axis["retrieved_m"]), paid_at_clutch - paid, 1e-7):
                raise AnchorA5BError(f"{side} retrieved length is inconsistent with cable transport")
            if abs(float(axis["phase_current_a"])) > 0.1:
                raise AnchorA5BError(f"{side} motor current did not decay before proof")
            if not (
                float(axis["motor_temperature_deg_c"]) < s.drive.motor_shutdown_deg_c
                and float(axis["esc_temperature_deg_c"]) < s.drive.esc_shutdown_deg_c
            ):
                raise AnchorA5BError(f"{side} thermal state is invalid")
        settling_metrics = _settling_metrics(s, case, y, runtime_states)
        if not _settling_gate_passes(s, settling_metrics):
            raise AnchorA5BError("snapshot does not satisfy the current-state settling gate")
        battery = snapshot["battery"]
        if not (0.0 < float(battery["soc"]) <= 1.0):
            raise AnchorA5BError("snapshot battery SOC invalid")
        if not _close(float(battery["ocv_v"]), s.drive.ocv_v(float(battery["soc"])), 1e-8):
            raise AnchorA5BError("snapshot battery OCV is not recomputable")
        _current, expected_bus, _regen, _limited = _battery_state(s.drive, float(battery["soc"]), 2.0 * s.drive.esc_idle_power_w)
        if not _close(float(battery["bus_voltage_v"]), expected_bus, 1e-4):
            raise AnchorA5BError("snapshot battery bus voltage is not recomputable")
        if not s.drive.ambient_deg_c <= float(battery["temperature_deg_c"]) < s.drive.battery_shutdown_deg_c:
            raise AnchorA5BError("snapshot battery temperature is invalid")
        ledgers = snapshot["ledgers"]
        for prefix, unit_key in (("linear", "n_s"), ("angular", "n_m_s")):
            initial = tuple(float(v) for v in ledgers[f"initial_system_{prefix}_momentum_{unit_key}"])
            final = tuple(float(v) for v in ledgers[f"final_system_{prefix}_momentum_{unit_key}"])
            external = tuple(float(v) for v in ledgers[f"external_{prefix}_impulse_{unit_key}"])
            residual = tuple(float(v) for v in ledgers[f"global_{prefix}_momentum_residual_{unit_key}"])
            expected = body3d.sub(body3d.sub(final, initial), external)
            if body3d.norm(body3d.sub(residual, expected)) > 1e-8:
                raise AnchorA5BError(f"snapshot {prefix} momentum ledger does not close algebraically")
        for side in ("left", "right"):
            contact_impulse = tuple(float(v) for v in ledgers["receiver_projectile_contact_impulse_n_s"][side])
            target_impulse = tuple(float(v) for v in ledgers["receiver_target_reaction_impulse_n_s"][side])
            residual = body3d.norm(body3d.add(contact_impulse, target_impulse))
            if not _close(float(ledgers["contact_pair_impulse_residual_n_s"][side]), residual, 1e-10):
                raise AnchorA5BError(f"{side} contact impulse ledger is inconsistent")
    except (KeyError, TypeError, ValueError) as exc:
        if isinstance(exc, AnchorA5BError):
            raise
        raise AnchorA5BError("malformed A5B snapshot") from exc


def load_i2_runtime_state(s: Scenario, snapshot: dict[str, Any]) -> I2RuntimeState:
    """Validate and reconstruct the dynamic objects that an I2 solver advances."""
    validate_i2_snapshot(s, snapshot)
    projectiles: dict[str, ProjectileRuntime] = {}
    axes: dict[str, AxisState] = {}
    for side in ("left", "right"):
        row = snapshot["sides"][side]
        projectile, cable, output, receiver = (
            row["projectile"], row["cable"], row["output"], row["receiver"]
        )
        projectiles[side] = ProjectileRuntime(
            side=side,
            p=tuple(float(v) for v in projectile["p_m"]),
            q=tuple(float(v) for v in projectile["q"]),
            v=tuple(float(v) for v in projectile["v_m_per_s"]),
            w=tuple(float(v) for v in projectile["omega_rad_per_s"]),
            paid_length_m=float(cable["paid_unstretched_length_m"]),
            output_angle_rad=float(output["angle_rad_payout_positive"]),
            output_omega_rad_per_s=float(output["omega_rad_per_s_payout_positive"]),
            state=str(projectile["state"]),
            contact_time_s=float(receiver["contact_time_s"]),
            pocket_time_s=float(receiver["pocket_time_s"]),
            keeper_close_time_s=float(receiver["keeper_close_time_s"]),
            output_stop_time_s=float(output["catch_brake_stop_time_s"]),
            paid_length_at_clutch_m=float(output["paid_length_at_clutch_engagement_m"]),
            keeper_closed=bool(receiver["keeper_closed"]),
            geometry_eligible=bool(receiver["entry_geometry_eligible"]),
            retained_reference_q=tuple(float(v) for v in receiver["retained_reference_q"]),
            peak_contact_n=float(receiver["peak_normal_contact_force_n"]),
            peak_keeper_n=float(receiver["peak_keeper_force_n"]),
            last_tension_n=float(cable["tension_n"]),
            last_chord_m=float(cable["geometric_path_length_m"]),
            last_payout_m_per_s=float(cable["payout_speed_m_per_s"]),
            contact_impulse=tuple(float(v) for v in snapshot["ledgers"]["receiver_projectile_contact_impulse_n_s"][side]),
            target_impulse=tuple(float(v) for v in snapshot["ledgers"]["receiver_target_reaction_impulse_n_s"][side]),
            contact_damping_loss_j=float(receiver["contact_damping_loss_j"]),
            cable_damping_loss_j=float(cable["damping_loss_j"]),
            brake_work_j=float(output["catch_brake_work_j"]),
        )
        axes[side] = AxisState(**row["drive_axis"])
    ledgers = snapshot["ledgers"]
    supervisor = snapshot["supervisor"]
    return I2RuntimeState(
        case_name=str(snapshot["provenance"]["case"]),
        time_s=float(snapshot["time_s"]),
        body_state_26=tuple(float(v) for v in snapshot["body"]["full_state_26"]),
        projectiles=projectiles,
        axes=axes,
        battery_soc=float(snapshot["battery"]["soc"]),
        battery_temperature_deg_c=float(snapshot["battery"]["temperature_deg_c"]),
        bus_voltage_v=float(snapshot["battery"]["bus_voltage_v"]),
        proof_hold_s=float(supervisor["proof_hold_accumulator_s"]),
        controller_elapsed_s=float(supervisor["controller_elapsed_s"]),
        supervisor_state=str(supervisor["state"]),
        proof_targets_n={side: float(supervisor["target_tension_n"][side]) for side in ("left", "right")},
        filtered_tensions_n={side: float(supervisor["filtered_tension_n"][side]) for side in ("left", "right")},
        sampled_tension_rates_n_per_s={side: float(supervisor["sampled_tension_rate_n_per_s"][side]) for side in ("left", "right")},
        raw_tension_rates_n_per_s={side: float(supervisor["raw_sampled_tension_rate_n_per_s"][side]) for side in ("left", "right")},
        holding_brake_applied=all(
            _close(float(snapshot["sides"][side]["output"]["holding_brake_fraction"]), 1.0)
            for side in ("left", "right")
        ),
        settling_window=deepcopy(supervisor["settling_window"]),
        launch_body_impulse_n_s=tuple(float(v) for v in ledgers["launch_body_impulse_n_s"]),
        initial_linear_momentum_n_s=tuple(float(v) for v in ledgers["initial_system_linear_momentum_n_s"]),
        final_linear_momentum_n_s=tuple(float(v) for v in ledgers["final_system_linear_momentum_n_s"]),
        external_linear_impulse_n_s=tuple(float(v) for v in ledgers["external_linear_impulse_n_s"]),
        linear_momentum_residual_n_s=tuple(float(v) for v in ledgers["global_linear_momentum_residual_n_s"]),
        initial_angular_momentum_n_m_s=tuple(float(v) for v in ledgers["initial_system_angular_momentum_n_m_s"]),
        final_angular_momentum_n_m_s=tuple(float(v) for v in ledgers["final_system_angular_momentum_n_m_s"]),
        external_angular_impulse_n_m_s=tuple(float(v) for v in ledgers["external_angular_impulse_n_m_s"]),
        angular_momentum_residual_n_m_s=tuple(float(v) for v in ledgers["global_angular_momentum_residual_n_m_s"]),
    )


def export_i2_zero_duration(s: Scenario, state: I2RuntimeState) -> dict[str, Any]:
    """Re-serialize reconstructed state without taking a physics step."""
    case = next((candidate for candidate in s.cases if candidate.name == state.case_name), None)
    if case is None:
        raise AnchorA5BError("I2 runtime case is unknown")
    support, support_torque = _support_wrench(s, case, state.body_state_26)
    lines = {
        side: _line_state(s, side, state.body_state_26, state.projectiles[side])
        for side in ("left", "right")
    }
    contacts = {
        side: _contact_state(s, state.projectiles[side])
        for side in ("left", "right")
    }
    return _build_snapshot(
        s, case, state.time_s, state.body_state_26, state.projectiles, state.axes,
        support, support_torque, state.supervisor_state,
        state.battery_soc, state.battery_temperature_deg_c, state.bus_voltage_v,
        state.proof_hold_s, state.controller_elapsed_s,
        state.proof_targets_n, state.filtered_tensions_n,
        state.sampled_tension_rates_n_per_s, state.raw_tension_rates_n_per_s,
        state.holding_brake_applied,
        {
            "minimum_tension_n": {side: 0.0 for side in ("left", "right")},
            "maximum_tension_n": {
                side: float(state.settling_window["tension_span_n"][side])
                for side in ("left", "right")
            },
            "maximum_position_excursion_m": dict(state.settling_window["maximum_position_excursion_m"]),
            "maximum_attitude_excursion_rad": {
                side: math.radians(float(state.settling_window["maximum_attitude_excursion_deg"][side]))
                for side in ("left", "right")
            },
        },
        state.launch_body_impulse_n_s,
        state.initial_linear_momentum_n_s, state.final_linear_momentum_n_s,
        state.external_linear_impulse_n_s, state.linear_momentum_residual_n_s,
        state.initial_angular_momentum_n_m_s, state.final_angular_momentum_n_m_s,
        state.external_angular_impulse_n_m_s, state.angular_momentum_residual_n_m_s,
        lines, contacts,
    )


def initialize_i2_zero_duration(s: Scenario, snapshot: dict[str, Any]) -> dict[str, Any]:
    """Import runnable I2 state and export it again at exactly t=0."""
    return export_i2_zero_duration(s, load_i2_runtime_state(s, snapshot))


def snapshot_differences(expected: Any, actual: Any, path: str = "$") -> list[str]:
    differences: list[str] = []
    if type(expected) is not type(actual):
        return [f"{path}: type {type(expected).__name__} != {type(actual).__name__}"]
    if isinstance(expected, dict):
        for key in sorted(set(expected) | set(actual)):
            if key not in expected or key not in actual:
                differences.append(f"{path}.{key}: missing")
            else:
                differences.extend(snapshot_differences(expected[key], actual[key], f"{path}.{key}"))
    elif isinstance(expected, list):
        if len(expected) != len(actual):
            differences.append(f"{path}: length {len(expected)} != {len(actual)}")
        else:
            for index, (left, right) in enumerate(zip(expected, actual)):
                differences.extend(snapshot_differences(left, right, f"{path}[{index}]"))
    elif isinstance(expected, float):
        if not _close(expected, actual, 0.0):
            differences.append(f"{path}: {expected!r} != {actual!r}")
    elif expected != actual:
        differences.append(f"{path}: {expected!r} != {actual!r}")
    return differences


def evaluate_acceptance(
    s: Scenario,
    results: dict[str, Result],
    fine_nominal: Result,
) -> dict[str, bool]:
    nominal = results["nominal_supported_dual"]
    geometry = anchor_geometry_report(s)
    initial = initial_handoff_report(s)
    launch_momentum = initial_launch_momentum_report(s)
    def event_time(result: Result, name: str) -> float:
        return float(next(event["time_s"] for event in result.events if event["event"] == name))
    return {
        "a1_3d_handoff_is_state_continuous": all(
            abs(initial[side]["chord_m"] - s.deployed_length_m) < 1e-10
            and abs(initial[side]["radial_speed_m_per_s"] - initial[side]["payout_speed_m_per_s"]) < 1e-10
            and abs(initial[side]["tension_n"] - s.exit_tension_n) < 1e-8
            for side in ("left", "right")
        ),
        "a1_launch_linear_and_angular_momentum_close": (
            launch_momentum["linear_momentum_residual_n_s"] < 1e-10
            and launch_momentum["angular_momentum_residual_n_m_s"] < 1e-10
        ),
        "nominal_ready_for_i2_snapshot": nominal.summary["ready_for_i2_snapshot"] is True,
        "operational_seat_proof_motor_generated": bool(
            nominal.snapshot
            and all(
                nominal.snapshot["sides"][side]["drive_axis"]["retrieved_m"] > 0.15
                and nominal.snapshot["sides"][side]["drive_axis"]["motor_loss_j"] > 0.0
                for side in ("left", "right")
            )
        ),
        "settled_proof_is_spring_brake_held_with_motor_current_decayed": bool(
            nominal.snapshot
            and all(
                nominal.snapshot["sides"][side]["output"]["holding_brake_fraction"] == 1.0
                and abs(nominal.snapshot["sides"][side]["drive_axis"]["phase_current_a"]) < 0.1
                for side in ("left", "right")
            )
        ),
        "structural_proof_not_claimed": nominal.summary["structural_proof_passed"] is False,
        "canonical_cable_is_5mm_and_ea_over_l": s.cable.diameter_m == 0.005 and abs(s.cable.stiffness_n_per_m(8.0) - 312500.0) < 1e-9,
        "contact_reaction_closure": nominal.summary["receiver_contact_reaction_closure_n_s"] < 1e-12,
        "tether_internal_force_closure": nominal.summary["maximum_internal_line_force_closure_n"] < 1e-9,
        "stationary_current_state_and_one_second_window_pass": bool(
            nominal.snapshot
            and nominal.summary["settling_window"] is not None
            and all(
                nominal.summary["settling_window"]["tension_span_n"][side]
                <= s.proof_max_tension_span_n
                for side in ("left", "right")
            )
        ),
        "stage8_joint_constraint_closed": nominal.summary["maximum_joint_position_gap_m"] < 1e-8,
        "orientation_gate_has_two_degree_margin": max(
            nominal.summary["left_contact_geometry"]["alignment_deg"],
            nominal.summary["right_contact_geometry"]["alignment_deg"],
        ) <= 18.0,
        "all_declared_faults_block_snapshot": all(
            not result.summary["ready_for_i2_snapshot"]
            for name, result in results.items() if name != "nominal_supported_dual"
        ),
        "standing_support_is_serialized_and_not_released": bool(
            nominal.snapshot
            and nominal.snapshot["support"]["active"]
            and not nominal.snapshot["support"]["release_authorized"]
        ),
        "wall_geometry_forward_force_is_exposed": geometry["net_forward_force_at_vertical_support_n"] > 3700.0,
        "zero_duration_i2_is_field_exact": bool(
            nominal.snapshot
            and not snapshot_differences(nominal.snapshot, initialize_i2_zero_duration(s, nominal.snapshot))
        ),
        "flight_contact_and_proof_refinement_converges": (
            fine_nominal.summary["ready_for_i2_snapshot"] is True
            and abs(
                event_time(fine_nominal, "left_receiver_first_contact")
                - event_time(nominal, "left_receiver_first_contact")
            ) < 0.002
            and abs(
                fine_nominal.summary["left_peak_contact_n"] - nominal.summary["left_peak_contact_n"]
            ) / nominal.summary["left_peak_contact_n"] < 0.02
            and abs(fine_nominal.summary["left_tension_n"] - nominal.summary["left_tension_n"]) < 1.0
            and abs(
                fine_nominal.summary["settling_metrics"]["projectiles"]["left"]["current_axis_misalignment_rad"]
                - nominal.summary["settling_metrics"]["projectiles"]["left"]["current_axis_misalignment_rad"]
            ) < math.radians(0.5)
        ),
    }
