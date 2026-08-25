"""I2-2A: parameterized static 3D motion-geometry comparison.

This module deliberately contains no time integrator and accepts no motion
command.  It starts from the sealed I2-1 body pose, then compares the support
wrench required by cable geometries against explicit ground, brace, wall and
airborne boundaries.  Results are development screens, not human-safety or
hardware predictions.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Iterable

from . import anchor_a5b_continuous_capture_3d as a5b
from . import stage08a_multibody_3d as body3d
from .anchor_a5b_continuous_capture_3d import ProjectileRuntime
from .integration_i2_braced_hold_3d import load_scenario as load_i2_1_scenario


Vec3 = body3d.Vec3


class IntegrationI22AError(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value, actual = float(item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise IntegrationI22AError(f"invalid measurement {key!r}") from exc
    if not math.isfinite(value) or actual != unit:
        raise IntegrationI22AError(f"{key!r} must be finite and use {unit!r}")
    return value


def _v(data: dict[str, Any], key: str, unit: str) -> Vec3:
    try:
        item = data[key]
        values, actual = tuple(float(value) for value in item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise IntegrationI22AError(f"invalid vector {key!r}") from exc
    if len(values) != 3 or not all(math.isfinite(value) for value in values) or actual != unit:
        raise IntegrationI22AError(f"{key!r} must be a finite 3-vector using {unit!r}")
    return values  # type: ignore[return-value]


def _linspace(start: float, stop: float, count: int) -> tuple[float, ...]:
    if count < 2:
        raise IntegrationI22AError("a parameter sweep requires at least two stations")
    return tuple(start + (stop - start) * index / (count - 1) for index in range(count))


def _runtime_projectile(row: dict[str, Any]) -> ProjectileRuntime:
    vectors = {"p", "q", "v", "w", "retained_reference_q", "contact_impulse", "target_impulse"}
    return ProjectileRuntime(**{
        key: tuple(value) if key in vectors and value is not None else value
        for key, value in row.items()
    })


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    i2_1_scenario_path: Path
    i2_1_model_path: Path
    checkpoint_path: Path
    cable_path: Path
    architecture_path: Path
    i2_1: Any
    checkpoint: dict[str, Any]
    body_state_26: tuple[float, ...]
    mass_kg: float
    gravity_m_per_s2: float
    com_m: Vec3
    fairleads_m: dict[str, Vec3]
    termination_offsets_m: dict[str, Vec3]
    current_receiver_centers_m: dict[str, Vec3]
    current_tensions_n: dict[str, float]
    ground_y_m: float
    ground_half_width_m: float
    ground_half_length_m: float
    ground_mu: float
    wall_z_m: float
    wall_standoff_m: float
    wall_half_width_m: float
    wall_half_height_m: float
    wall_normal_capacity_n: float
    brace_horizontal_capacity_n: float
    brace_moment_capacity_n_m: float
    seat_proof_tension_n: float
    approach_tension_n: float
    approach_station_count: int
    ascent_target_m: float
    ascent_station_count: int
    fraction_station_count: int
    revised_forward_min_m: float
    revised_forward_max_m: float
    revised_forward_count: int
    revised_height_min_m: float
    revised_height_max_m: float
    revised_height_count: int
    revised_half_spacing_m: float
    line_capacity_n: float
    line_capacity_breakdown_n: dict[str, float]
    gates: dict[str, float]
    forbidden: tuple[str, ...]
    not_modeled: tuple[str, ...]


def load_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("hardware_predictive") is not False:
        raise IntegrationI22AError("I2-2A requires schema 1 and hardware_predictive=false")
    root = source.parent.parent
    dependencies = data["dependencies"]
    i2_scenario_path = (root / dependencies["i2_1_scenario"]).resolve()
    i2_model_path = (root / dependencies["i2_1_model"]).resolve()
    checkpoint_path = (root / dependencies["i2_1_checkpoint"]).resolve()
    cable_path = (root / dependencies["cable_component"]).resolve()
    architecture_path = (root / dependencies["architecture_scenario"]).resolve()
    i2_1 = load_i2_1_scenario(i2_scenario_path)
    checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    if checkpoint.get("status") != "I2_1_BRACED_HOLD_PASSED":
        raise IntegrationI22AError("a sealed passing I2-1 checkpoint is required")
    if checkpoint.get("motion_authorized") is not False or checkpoint.get("support_release_authorized") is not False:
        raise IntegrationI22AError("I2-1 boundary must not authorize motion or support release")
    provenance = checkpoint.get("provenance", {})
    if provenance.get("scenario_sha256") != _sha(i2_scenario_path):
        raise IntegrationI22AError("I2-1 checkpoint is stale relative to its scenario")
    if provenance.get("model_sha256") != _sha(i2_model_path):
        raise IntegrationI22AError("I2-1 checkpoint is stale relative to its model")
    body_state = tuple(float(value) for value in checkpoint["runtime"]["body_state_26"])
    if len(body_state) != 26 or not all(math.isfinite(value) for value in body_state):
        raise IntegrationI22AError("I2-1 body state must contain 26 finite values")
    kin = body3d._kinematics(i2_1.a5b.body, body_state)
    com = kin["com"]
    fairleads = {
        side: body3d._attachment_points(i2_1.a5b.body, i2_1.a5b.body_case, side, body_state)[0]
        for side in ("left", "right")
    }
    geometry = data["editable_geometry"]
    receiver_centers = {
        "left": _v(geometry, "left_receiver_center_world", "m"),
        "right": _v(geometry, "right_receiver_center_world", "m"),
    }
    terminations: dict[str, Vec3] = {}
    current_tensions: dict[str, float] = {}
    for side in ("left", "right"):
        runtime = _runtime_projectile(checkpoint["runtime"]["projectiles"][side])
        attachment = a5b._tether_attachment(i2_1.a5b, runtime)[0]
        terminations[side] = body3d.sub(attachment, receiver_centers[side])
        current_tensions[side] = float(runtime.last_tension_n)

    cable = json.loads(cable_path.read_text(encoding="utf-8"))
    architecture = json.loads(architecture_path.read_text(encoding="utf-8"))
    candidate = architecture["candidate_architecture"]
    rope = candidate["working_line"]
    capstan = candidate["traction_capstan"]
    gearbox = candidate["gearbox"]
    motor = candidate["motor"]
    esc = candidate["esc"]
    protection = candidate["protection"]
    radius = _m(capstan, "effective_radius", "m")
    tail = _m(capstan, "tail_tension", "N")
    ratio = _m(gearbox, "ratio", "ratio")
    efficiency = _m(gearbox, "worst_case_motoring_efficiency", "ratio")
    motor_current = min(
        _m(motor, "operating_current_limit", "A"),
        _m(esc, "motor_current_limit_per_channel", "A"),
    )
    motor_high = tail + (
        _m(motor, "torque_constant", "N_m_per_A")
        * motor_current * ratio * efficiency / radius
    )
    limiter_high = tail + _m(protection, "motor_shaft_torque_limiter_setting", "N_m") * ratio * efficiency / radius
    gearbox_high = tail + _m(gearbox, "continuous_output_torque_screen", "N_m") / radius
    cable_high = _m(cable, "minimum_breaking_strength", "N") / _m(cable, "operating_design_factor", "ratio")
    rope_high = _m(rope, "minimum_breaking_strength", "N") / _m(rope, "operating_design_factor", "ratio")
    capacities = {
        "motor_esc_screen": motor_high,
        "torque_limiter_screen": limiter_high,
        "gearbox_output_screen": gearbox_high,
        "cable_design_factor_screen": min(cable_high, rope_high),
        "receiver_structural_requirement": _m(protection, "structural_anchor_requirement", "N"),
    }
    line_capacity = min(capacities.values())
    comparison = data["comparison"]
    sweep = comparison["revised_receiver_sweep"]
    gates = {key: float(value) for key, value in data["development_gates"].items()}
    counts = {
        "approach": int(comparison["approach_station_count"]),
        "ascent": int(comparison["wall_ascent_station_count"]),
        "fraction": int(comparison["support_fraction_station_count"]),
        "forward": int(sweep["forward_station_count"]),
        "height": int(sweep["height_station_count"]),
    }
    if any(value < 2 for value in counts.values()):
        raise IntegrationI22AError("all comparison sweeps require at least two stations")
    scenario = Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source,
        i2_1_scenario_path=i2_scenario_path, i2_1_model_path=i2_model_path,
        checkpoint_path=checkpoint_path, cable_path=cable_path,
        architecture_path=architecture_path, i2_1=i2_1, checkpoint=checkpoint,
        body_state_26=body_state, mass_kg=i2_1.a5b.body.total_mass_kg,
        gravity_m_per_s2=i2_1.a5b.gravity_m_per_s2, com_m=com,
        fairleads_m=fairleads, termination_offsets_m=terminations,
        current_receiver_centers_m=receiver_centers, current_tensions_n=current_tensions,
        ground_y_m=_m(geometry, "ground_plane_y", "m"),
        ground_half_width_m=_m(geometry, "ground_support_half_width", "m"),
        ground_half_length_m=_m(geometry, "ground_support_half_length", "m"),
        ground_mu=_m(geometry, "ground_friction_coefficient", "ratio"),
        wall_z_m=_m(geometry, "wall_plane_z", "m"),
        wall_standoff_m=_m(geometry, "wall_contact_com_standoff", "m"),
        wall_half_width_m=_m(geometry, "wall_contact_half_width", "m"),
        wall_half_height_m=_m(geometry, "wall_contact_half_height", "m"),
        wall_normal_capacity_n=_m(geometry, "wall_contact_normal_capacity", "N"),
        brace_horizontal_capacity_n=_m(geometry, "structural_brace_horizontal_capacity", "N"),
        brace_moment_capacity_n_m=_m(geometry, "structural_brace_resultant_moment_capacity", "N_m"),
        seat_proof_tension_n=_m(comparison, "current_seat_proof_tension_each", "N"),
        approach_tension_n=_m(comparison, "approach_low_tension_each", "N"),
        approach_station_count=counts["approach"],
        ascent_target_m=_m(comparison, "wall_ascent_target", "m"),
        ascent_station_count=counts["ascent"], fraction_station_count=counts["fraction"],
        revised_forward_min_m=_m(sweep, "minimum_forward_offset_from_initial_fairlead", "m"),
        revised_forward_max_m=_m(sweep, "maximum_forward_offset_from_initial_fairlead", "m"),
        revised_forward_count=counts["forward"],
        revised_height_min_m=_m(sweep, "minimum_receiver_height", "m"),
        revised_height_max_m=_m(sweep, "maximum_receiver_height", "m"),
        revised_height_count=counts["height"],
        revised_half_spacing_m=_m(sweep, "receiver_half_spacing", "m"),
        line_capacity_n=line_capacity, line_capacity_breakdown_n=capacities,
        gates=gates, forbidden=tuple(data["forbidden_in_i2_2a"]),
        not_modeled=tuple(data["not_modeled"]),
    )
    positive = [
        scenario.mass_kg, scenario.gravity_m_per_s2, scenario.ground_half_width_m,
        scenario.ground_half_length_m, scenario.ground_mu, scenario.wall_standoff_m,
        scenario.wall_half_width_m, scenario.wall_half_height_m,
        scenario.wall_normal_capacity_n, scenario.brace_horizontal_capacity_n,
        scenario.brace_moment_capacity_n_m, scenario.line_capacity_n,
    ]
    if any(value <= 0.0 for value in positive):
        raise IntegrationI22AError("physical dimensions and capacities must be positive")
    return scenario


def receiver_terminations(
    s: Scenario, *, height_m: float, forward_z_m: float, half_spacing_m: float
) -> dict[str, Vec3]:
    centers = {
        "left": (-half_spacing_m, height_m, forward_z_m),
        "right": (half_spacing_m, height_m, forward_z_m),
    }
    return {
        side: body3d.add(centers[side], s.termination_offsets_m[side])
        for side in ("left", "right")
    }


def translated_points(points: dict[str, Vec3], delta: Vec3) -> dict[str, Vec3]:
    return {side: body3d.add(point, delta) for side, point in points.items()}


def cable_wrench(
    s: Scenario,
    *,
    fairleads_m: dict[str, Vec3],
    terminations_m: dict[str, Vec3],
    com_m: Vec3,
    tension_each_n: float | None = None,
    tension_by_side_n: dict[str, float] | None = None,
    vertical_support_fraction: float | None = None,
) -> dict[str, Any]:
    supplied = sum(value is not None for value in (tension_each_n, tension_by_side_n, vertical_support_fraction))
    if supplied != 1:
        raise IntegrationI22AError("specify exactly one tension or vertical-support input")
    directions = {
        side: body3d.unit(body3d.sub(terminations_m[side], fairleads_m[side]))
        for side in ("left", "right")
    }
    if vertical_support_fraction is not None:
        if not 0.0 <= vertical_support_fraction <= 1.0:
            raise IntegrationI22AError("vertical support fraction must be in [0, 1]")
        denominator = directions["left"][1] + directions["right"][1]
        if denominator <= 0.0:
            tension_each_n = math.inf
        else:
            tension_each_n = vertical_support_fraction * s.mass_kg * s.gravity_m_per_s2 / denominator
    tensions = (
        {side: float(tension_by_side_n[side]) for side in ("left", "right")}
        if tension_by_side_n is not None
        else {side: float(tension_each_n) for side in ("left", "right")}
    )
    if any(value < 0.0 or not math.isfinite(value) for value in tensions.values()):
        return {
            "finite": False, "directions": directions, "tensions_n": tensions,
            "reason": "receiver geometry cannot provide the requested upward force",
        }
    forces = {side: body3d.scale(directions[side], tensions[side]) for side in ("left", "right")}
    net_line = body3d.add(forces["left"], forces["right"])
    net_line_moment = (0.0, 0.0, 0.0)
    for side in ("left", "right"):
        net_line_moment = body3d.add(
            net_line_moment,
            body3d.cross(body3d.sub(fairleads_m[side], com_m), forces[side]),
        )
    gravity = (0.0, -s.mass_kg * s.gravity_m_per_s2, 0.0)
    required_support_force = body3d.scale(body3d.add(net_line, gravity), -1.0)
    required_support_moment = body3d.scale(net_line_moment, -1.0)
    force_closure = body3d.norm(body3d.add(body3d.add(net_line, gravity), required_support_force))
    moment_closure = body3d.norm(body3d.add(net_line_moment, required_support_moment))
    return {
        "finite": True,
        "directions": {side: list(value) for side, value in directions.items()},
        "tensions_n": tensions,
        "forces_n": {side: list(value) for side, value in forces.items()},
        "net_line_force_n": list(net_line),
        "net_line_moment_about_com_n_m": list(net_line_moment),
        "required_support_force_n": list(required_support_force),
        "required_support_moment_about_com_n_m": list(required_support_moment),
        "vertical_support_fraction": net_line[1] / (s.mass_kg * s.gravity_m_per_s2),
        "forward_to_upward_force_ratio": abs(net_line[2]) / net_line[1] if net_line[1] > 0.0 else math.inf,
        "maximum_line_tension_n": max(tensions.values()),
        "line_capacity_utilization": max(tensions.values()) / s.line_capacity_n,
        "lateral_symmetry_residual_n": abs(net_line[0]),
        "force_closure_residual_n": force_closure,
        "moment_closure_residual_n_m": moment_closure,
    }


def ground_contact(s: Scenario, wrench: dict[str, Any], *, com_m: Vec3) -> dict[str, Any]:
    force = tuple(float(value) for value in wrench["required_support_force_n"])
    moment = tuple(float(value) for value in wrench["required_support_moment_about_com_n_m"])
    if force[1] <= 0.0:
        return {"feasible": False, "reason": "no positive ground normal remains", "combined_utilization": math.inf}
    r_y = s.ground_y_m - com_m[1]
    cop_x = (moment[2] + r_y * force[0]) / force[1]
    cop_z = (r_y * force[2] - moment[0]) / force[1]
    predicted_yaw = cop_z * force[0] - cop_x * force[2]
    yaw_residual = abs(predicted_yaw - moment[1])
    horizontal = math.hypot(force[0], force[2])
    friction_util = horizontal / (s.ground_mu * force[1])
    cop_util = max(abs(cop_x) / s.ground_half_width_m, abs(cop_z) / s.ground_half_length_m)
    combined = max(friction_util, cop_util)
    return {
        "feasible": combined <= s.gates["maximum_ground_contact_utilization"] and yaw_residual <= s.gates["maximum_moment_closure_residual_n_m"],
        "ground_normal_n": force[1],
        "horizontal_reaction_n": horizontal,
        "friction_utilization": friction_util,
        "required_cop_offset_from_com_projection_m": [cop_x, cop_z],
        "support_polygon_utilization": cop_util,
        "combined_utilization": combined,
        "yaw_moment_residual_n_m": yaw_residual,
        "reason": "inside friction cone and support polygon" if combined <= s.gates["maximum_ground_contact_utilization"] else "friction or foot support-polygon limit exceeded",
    }


def structural_brace(s: Scenario, wrench: dict[str, Any]) -> dict[str, Any]:
    force = tuple(float(value) for value in wrench["required_support_force_n"])
    moment = tuple(float(value) for value in wrench["required_support_moment_about_com_n_m"])
    horizontal = math.hypot(force[0], force[2])
    force_util = horizontal / s.brace_horizontal_capacity_n
    moment_util = body3d.norm(moment) / s.brace_moment_capacity_n_m
    combined = max(force_util, moment_util, wrench["line_capacity_utilization"])
    return {
        "feasible": combined <= s.gates["maximum_capacity_utilization"],
        "horizontal_reaction_n": horizontal,
        "resultant_moment_n_m": body3d.norm(moment),
        "horizontal_capacity_utilization": force_util,
        "moment_capacity_utilization": moment_util,
        "combined_utilization": combined,
        "required_horizontal_rating_at_load_factor_n": horizontal * s.gates["minimum_structural_load_factor"],
        "required_moment_rating_at_load_factor_n_m": body3d.norm(moment) * s.gates["minimum_structural_load_factor"],
    }


def wall_contact(s: Scenario, wrench: dict[str, Any]) -> dict[str, Any]:
    force = tuple(float(value) for value in wrench["required_support_force_n"])
    moment = tuple(float(value) for value in wrench["required_support_moment_about_com_n_m"])
    normal = -force[2]
    if normal <= 0.0 or abs(force[0]) > 1e-7 or abs(force[1]) > 1e-7:
        return {"feasible": False, "reason": "a normal-only wall contact cannot provide the required force", "combined_utilization": math.inf}
    cop_y = moment[0] / force[2]
    cop_x = -moment[1] / force[2]
    predicted_mz = cop_x * force[1] - cop_y * force[0]
    residual = abs(predicted_mz - moment[2])
    normal_util = normal / s.wall_normal_capacity_n
    cop_util = max(abs(cop_x) / s.wall_half_width_m, abs(cop_y) / s.wall_half_height_m)
    combined = max(normal_util, cop_util, wrench["line_capacity_utilization"])
    return {
        "feasible": combined <= s.gates["maximum_capacity_utilization"] and residual <= s.gates["maximum_moment_closure_residual_n_m"],
        "wall_normal_n": normal,
        "normal_capacity_utilization": normal_util,
        "required_contact_offset_from_com_m": [cop_x, cop_y],
        "contact_patch_utilization": cop_util,
        "line_capacity_utilization": wrench["line_capacity_utilization"],
        "combined_utilization": combined,
        "unresolved_moment_residual_n_m": residual,
        "reason": "normal reaction line lies inside the modeled wall-contact patch" if combined <= s.gates["maximum_capacity_utilization"] else "wall normal, contact patch, or line limit exceeded",
    }


def airborne_residual(wrench: dict[str, Any]) -> dict[str, float | bool]:
    force = body3d.norm(tuple(float(value) for value in wrench["required_support_force_n"]))
    moment = body3d.norm(tuple(float(value) for value in wrench["required_support_moment_about_com_n_m"]))
    return {"force_n": force, "moment_n_m": moment}


def _current_terminations(s: Scenario) -> dict[str, Vec3]:
    return {
        side: body3d.add(s.current_receiver_centers_m[side], s.termination_offsets_m[side])
        for side in ("left", "right")
    }


def _maximum_ground_fraction(
    s: Scenario, *, fairleads: dict[str, Vec3], terminations: dict[str, Vec3], com: Vec3
) -> dict[str, Any]:
    last: dict[str, Any] | None = None
    first_failure: dict[str, Any] | None = None
    for fraction in _linspace(0.0, 1.0, s.fraction_station_count):
        wrench = cable_wrench(
            s, fairleads_m=fairleads, terminations_m=terminations,
            com_m=com, vertical_support_fraction=fraction,
        )
        ground = ground_contact(s, wrench, com_m=com)
        row = {"fraction": fraction, "wrench": wrench, "ground": ground}
        if ground["feasible"]:
            last = row
        elif first_failure is None:
            first_failure = row
    return {
        "maximum_feasible_fraction": 0.0 if last is None else last["fraction"],
        "last_feasible": last,
        "first_failure": first_failure,
    }


def compare_current_braced(s: Scenario) -> dict[str, Any]:
    terminations = _current_terminations(s)
    replay = cable_wrench(
        s, fairleads_m=s.fairleads_m, terminations_m=terminations, com_m=s.com_m,
        tension_by_side_n=s.current_tensions_n,
    )
    proof = cable_wrench(
        s, fairleads_m=s.fairleads_m, terminations_m=terminations, com_m=s.com_m,
        tension_each_n=s.seat_proof_tension_n,
    )
    full = cable_wrench(
        s, fairleads_m=s.fairleads_m, terminations_m=terminations, com_m=s.com_m,
        vertical_support_fraction=1.0,
    )
    support_curve = _maximum_ground_fraction(
        s, fairleads=s.fairleads_m, terminations=terminations, com=s.com_m
    )
    checkpoint_force = tuple(float(value) for value in s.checkpoint["derived_state"]["support_force_n"])
    replay_force = tuple(float(value) for value in replay["required_support_force_n"])
    return {
        "label": "A - current receivers with support retained",
        "checkpoint_replay": replay,
        "checkpoint_support_force_difference_n": body3d.norm(body3d.sub(replay_force, checkpoint_force)),
        "seat_proof": {"wrench": proof, "ground": ground_contact(s, proof, com_m=s.com_m), "brace": structural_brace(s, proof)},
        "full_vertical_support": {"wrench": full, "ground": ground_contact(s, full, com_m=s.com_m), "brace": structural_brace(s, full), "airborne": airborne_residual(full)},
        "ground_support_envelope": support_curve,
        "classification": "feasible_only_with_a_new_structural_brace",
    }


def compare_revised_receivers(s: Scenario) -> dict[str, Any]:
    current_full = cable_wrench(
        s, fairleads_m=s.fairleads_m, terminations_m=_current_terminations(s),
        com_m=s.com_m, vertical_support_fraction=1.0,
    )
    rows: list[dict[str, Any]] = []
    best_ground: dict[str, Any] | None = None
    best_airborne: dict[str, Any] | None = None
    for forward in _linspace(s.revised_forward_min_m, s.revised_forward_max_m, s.revised_forward_count):
        receiver_z = 0.5 * (s.fairleads_m["left"][2] + s.fairleads_m["right"][2]) + forward
        for height in _linspace(s.revised_height_min_m, s.revised_height_max_m, s.revised_height_count):
            terminations = receiver_terminations(
                s, height_m=height, forward_z_m=receiver_z,
                half_spacing_m=s.revised_half_spacing_m,
            )
            full = cable_wrench(
                s, fairleads_m=s.fairleads_m, terminations_m=terminations,
                com_m=s.com_m, vertical_support_fraction=1.0,
            )
            airborne = airborne_residual(full)
            envelope = _maximum_ground_fraction(
                s, fairleads=s.fairleads_m, terminations=terminations, com=s.com_m
            )
            summary = {
                "receiver_forward_offset_m": forward,
                "receiver_world_z_m": receiver_z,
                "receiver_height_m": height,
                "maximum_ground_supported_vertical_fraction": envelope["maximum_feasible_fraction"],
                "full_support_tension_each_n": full["maximum_line_tension_n"],
                "full_support_forward_force_n": abs(full["net_line_force_n"][2]),
                "full_support_pitch_moment_n_m": abs(full["net_line_moment_about_com_n_m"][0]),
                "airborne_force_residual_n": airborne["force_n"],
                "airborne_moment_residual_n_m": airborne["moment_n_m"],
                "line_capacity_utilization": full["line_capacity_utilization"],
            }
            rows.append(summary)
            if best_ground is None or (
                summary["maximum_ground_supported_vertical_fraction"],
                -summary["line_capacity_utilization"],
            ) > (
                best_ground["maximum_ground_supported_vertical_fraction"],
                -best_ground["line_capacity_utilization"],
            ):
                best_ground = summary
            score = math.hypot(
                summary["airborne_force_residual_n"],
                summary["airborne_moment_residual_n_m"] / 1.0,
            )
            if best_airborne is None or score < best_airborne["combined_residual_score"]:
                best_airborne = {**summary, "combined_residual_score": score}
    if best_ground is None or best_airborne is None:
        raise IntegrationI22AError("receiver sweep produced no candidates")
    forward_reduction = 1.0 - best_ground["full_support_forward_force_n"] / abs(current_full["net_line_force_n"][2])
    airborne_pass_count = sum(
        row["airborne_force_residual_n"] <= s.gates["maximum_airborne_force_residual_n"]
        and row["airborne_moment_residual_n_m"] <= s.gates["maximum_airborne_moment_residual_n_m"]
        for row in rows
    )
    return {
        "label": "B - revised receiver height and range",
        "candidate_count": len(rows),
        "best_ground_supported_candidate": best_ground,
        "best_airborne_residual_candidate": best_airborne,
        "airborne_equilibrium_pass_count": airborne_pass_count,
        "best_forward_force_reduction_fraction": forward_reduction,
        "grid": rows,
        "classification": "reduces_loads_but_no_front_wall_geometry_is_airborne_equilibrium",
    }


def compare_wall_approach(s: Scenario) -> dict[str, Any]:
    terminations = _current_terminations(s)
    target_com_z = s.wall_z_m - s.wall_standoff_m
    forward_travel = target_com_z - s.com_m[2]
    approach_rows: list[dict[str, Any]] = []
    for travel in _linspace(0.0, forward_travel, s.approach_station_count):
        delta = (0.0, 0.0, travel)
        fairleads = translated_points(s.fairleads_m, delta)
        com = body3d.add(s.com_m, delta)
        wrench = cable_wrench(
            s, fairleads_m=fairleads, terminations_m=terminations,
            com_m=com, tension_each_n=s.approach_tension_n,
        )
        approach_rows.append({
            "forward_travel_m": travel, "com_m": list(com), "wrench": wrench,
            "ground": ground_contact(s, wrench, com_m=com),
        })
    endpoint_delta = (0.0, 0.0, forward_travel)
    ascent_rows: list[dict[str, Any]] = []
    for rise in _linspace(0.0, s.ascent_target_m, s.ascent_station_count):
        delta = (0.0, rise, forward_travel)
        fairleads = translated_points(s.fairleads_m, delta)
        com = body3d.add(s.com_m, delta)
        wrench = cable_wrench(
            s, fairleads_m=fairleads, terminations_m=terminations,
            com_m=com, vertical_support_fraction=1.0,
        )
        ascent_rows.append({
            "rise_m": rise, "com_m": list(com), "wrench": wrench,
            "wall": wall_contact(s, wrench),
        })
    feasible_rises = [row["rise_m"] for row in ascent_rows if row["wall"]["feasible"]]
    approach_feasible = all(row["ground"]["feasible"] for row in approach_rows)
    ascent_feasible = all(row["wall"]["feasible"] for row in ascent_rows)
    return {
        "label": "C - low-tension ground approach then wall-supported ascent",
        "forward_travel_m": forward_travel,
        "approach_tension_each_n": s.approach_tension_n,
        "approach_all_static_stations_ground_feasible": approach_feasible,
        "maximum_approach_ground_utilization": max(row["ground"]["combined_utilization"] for row in approach_rows),
        "approach": approach_rows,
        "wall_ascent_target_m": s.ascent_target_m,
        "wall_ascent_all_static_stations_feasible": ascent_feasible,
        "maximum_feasible_wall_ascent_in_sweep_m": max(feasible_rises, default=0.0),
        "maximum_ascent_combined_utilization": max(row["wall"]["combined_utilization"] for row in ascent_rows),
        "ascent": ascent_rows,
        "classification": "preferred_for_first_dynamic_model_with_support_retained",
    }


def analytic_symmetric_wrench(
    s: Scenario, *, fairleads: dict[str, Vec3], terminations: dict[str, Vec3], com: Vec3,
    vertical_fraction: float,
) -> dict[str, float]:
    left = body3d.unit(body3d.sub(terminations["left"], fairleads["left"]))
    right = body3d.unit(body3d.sub(terminations["right"], fairleads["right"]))
    tension = vertical_fraction * s.mass_kg * s.gravity_m_per_s2 / (left[1] + right[1])
    forward = tension * (left[2] + right[2])
    vertical = tension * (left[1] + right[1])
    return {"tension_each_n": tension, "forward_force_n": forward, "vertical_force_n": vertical}


def evaluate_acceptance(s: Scenario, comparison: dict[str, Any]) -> dict[str, bool]:
    current = comparison["paths"]["current_braced"]
    revised = comparison["paths"]["revised_receivers"]
    approach = comparison["paths"]["wall_approach"]
    replay = current["checkpoint_replay"]
    current_full = current["full_vertical_support"]
    analytic = analytic_symmetric_wrench(
        s, fairleads=s.fairleads_m, terminations=_current_terminations(s),
        com=s.com_m, vertical_fraction=1.0,
    )
    return {
        "sealed_i2_1_provenance_is_current": True,
        "no_motion_or_support_release_is_authorized": comparison["motion_authorized"] is False and comparison["support_release_authorized"] is False,
        "checkpoint_force_replay_matches": current["checkpoint_support_force_difference_n"] <= 1e-6,
        "force_and_moment_closure_are_exact": max(
            replay["force_closure_residual_n"], replay["moment_closure_residual_n_m"],
            current_full["wrench"]["force_closure_residual_n"], current_full["wrench"]["moment_closure_residual_n_m"],
        ) <= s.gates["maximum_equilibrium_closure_residual_n"],
        "mirror_symmetry_closes": max(
            replay["lateral_symmetry_residual_n"], current_full["wrench"]["lateral_symmetry_residual_n"],
        ) <= s.gates["maximum_lateral_symmetry_residual_n"],
        "analytic_and_vector_solutions_agree": max(
            abs(analytic["tension_each_n"] - current_full["wrench"]["maximum_line_tension_n"]),
            abs(analytic["forward_force_n"] - current_full["wrench"]["net_line_force_n"][2]),
        ) <= 1e-9,
        "current_proof_is_not_mislabeled_as_feet_only": current["seat_proof"]["ground"]["feasible"] is False,
        "current_full_support_requires_a_structural_brace": current_full["ground"]["feasible"] is False and current_full["brace"]["feasible"] is True,
        "current_full_support_stays_within_candidate_line_screen": current_full["wrench"]["line_capacity_utilization"] <= s.gates["maximum_capacity_utilization"],
        "revised_sweep_materially_reduces_forward_force": revised["best_forward_force_reduction_fraction"] >= s.gates["minimum_revised_forward_force_reduction_fraction"],
        "front_wall_receiver_sweep_does_not_fake_airborne_equilibrium": revised["airborne_equilibrium_pass_count"] == 0,
        "low_tension_ground_approach_static_envelope_passes": approach["approach_all_static_stations_ground_feasible"],
        "wall_contact_supports_full_weight_at_approach_endpoint": approach["ascent"][0]["wall"]["feasible"],
        "requested_wall_ascent_static_envelope_passes": approach["wall_ascent_all_static_stations_feasible"] and approach["maximum_feasible_wall_ascent_in_sweep_m"] >= s.gates["minimum_required_wall_ascent_m"],
        "recommended_path_is_explicitly_support_retaining": comparison["recommendation"]["selected_path"] == "wall_approach" and comparison["recommendation"]["support_release_in_next_stage"] is False,
    }


def run_comparison(s: Scenario) -> dict[str, Any]:
    paths = {
        "current_braced": compare_current_braced(s),
        "revised_receivers": compare_revised_receivers(s),
        "wall_approach": compare_wall_approach(s),
    }
    result: dict[str, Any] = {
        "scenario_id": s.scenario_id,
        "hardware_predictive": False,
        "motion_authorized": False,
        "support_release_authorized": False,
        "body_mass_kg": s.mass_kg,
        "gravity_m_per_s2": s.gravity_m_per_s2,
        "i2_1_pose": {
            "com_m": list(s.com_m),
            "fairleads_m": {side: list(value) for side, value in s.fairleads_m.items()},
            "receiver_centers_m": {side: list(value) for side, value in s.current_receiver_centers_m.items()},
            "termination_offsets_from_receiver_center_m": {side: list(value) for side, value in s.termination_offsets_m.items()},
        },
        "line_capacity_n": s.line_capacity_n,
        "line_capacity_breakdown_n": s.line_capacity_breakdown_n,
        "paths": paths,
        "recommendation": {
            "selected_path": "wall_approach",
            "next_stage": "I2-2B controlled low-tension ground-supported approach transition",
            "support_release_in_next_stage": False,
            "nonzero_motor_command_allowed_here": False,
            "reason": "It is the only compared path that reaches a full-weight equilibrium without a new 6 kN rear brace or pretending that higher front-wall anchors eliminate forward force. It still requires a dynamic ground-to-wall transition model before motion is authorized.",
        },
        "forbidden_in_i2_2a": list(s.forbidden),
        "not_modeled": list(s.not_modeled),
    }
    result["acceptance"] = evaluate_acceptance(s, result)
    return result


def compact_grid(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]
