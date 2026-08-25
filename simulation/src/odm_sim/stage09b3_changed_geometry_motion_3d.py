"""Stage 9B-3: changed-yoke-geometry motion reintegration.

This stage reconstructs a new supported state at the pre-ascent I2-2B pose.
It does not field-exactly continue the old motion after moving the cable eyes.
The Stage 9B-2 yoke mass replaces part of the existing 40 kg equipment budget,
and its resolved mass distribution is attached to the lower/pelvic body.  The
result is still a reduced, simulation-only development model.
"""

from __future__ import annotations

from copy import deepcopy
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from . import anchor_a5b_continuous_capture_3d as a5b
from . import integration_i2_supported_ascent_3d as i22c
from . import integration_i2_supported_transition_3d as i22b
from . import stage08a_multibody_3d as body3d
from . import stage09b2_static_yoke_hardware_3d as s09b2
from .anchor_a5b_continuous_capture_3d import I2RuntimeState


Vec3 = body3d.Vec3
Mat3 = tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]


class Stage09B3Error(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _integrity(document: dict[str, Any]) -> str:
    clean = deepcopy(document)
    clean.pop("integrity_sha256", None)
    encoded = json.dumps(clean, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _resolve(root: Path, entry: str) -> Path:
    candidate = Path(entry)
    return candidate.resolve() if candidate.is_absolute() else (root / candidate).resolve()


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value, actual = float(item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage09B3Error(f"invalid measurement {key!r}") from exc
    if not math.isfinite(value) or actual != unit:
        raise Stage09B3Error(f"{key!r} must be finite and use {unit!r}")
    return value


@dataclass(frozen=True)
class SensitivityCase:
    name: str
    halfspan_m: float
    yoke_mass_scale: float
    yoke_inertia_scale: float


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    stage09b2_scenario_path: Path
    stage09b2_model_path: Path
    stage09b2_checkpoint_path: Path
    baseline_scenario_path: Path
    baseline_model_path: Path
    baseline_checkpoint_path: Path
    baseline_summary_path: Path
    stage09b2: s09b2.Scenario
    stage09b2_checkpoint: dict[str, Any]
    baseline: i22c.Scenario
    baseline_checkpoint: dict[str, Any]
    baseline_summary: dict[str, Any]
    maximum_person_mass_kg: float
    carried_system_mass_kg: float
    person_lower_kg: float
    person_upper_kg: float
    carried_lower_kg: float
    carried_upper_kg: float
    settle_duration_s: float
    settle_dt_s: float
    infinitesimal_dt_s: float
    main_initial_verify_s: float
    main_duration_s: float
    nominal_halfspan_m: float
    sensitivities: tuple[SensitivityCase, ...]
    gates: dict[str, float]
    not_modeled: tuple[str, ...]


@dataclass(frozen=True)
class DynamicBundle:
    dynamic: i22c.Scenario
    reconstructed_state: I2RuntimeState
    settled_state: I2RuntimeState
    reconstruction: dict[str, Any]
    settle: dict[str, Any]
    mass_properties: dict[str, Any]
    geometry_local: dict[str, Any]
    cable_eyes_lower_local_m: tuple[Vec3, Vec3]


def _physical_line_state(
    scenario: a5b.Scenario, eyes: tuple[Vec3, Vec3], side: str,
    body_state: tuple[float, ...], runtime: a5b.ProjectileRuntime,
) -> dict[str, Any]:
    """Stage-local physical-eye replacement for the old virtual connector.

    This is installed only inside a scoped context.  The sealed A5B source is
    deliberately not edited, because doing so would invalidate every upstream
    checkpoint provenance hash.
    """

    kin = body3d._kinematics(scenario.body, body_state)
    local_eye = eyes[0 if side == "left" else 1]
    lower_arm = body3d.rotate(kin["ql"], local_eye)
    fairlead = body3d.add(kin["pl"], lower_arm)
    fairlead_v = body3d.add(kin["vl"], body3d.cross(kin["wl"], lower_arm))
    attachment, attachment_v, projectile_arm = a5b._tether_attachment(scenario, runtime)
    delta = body3d.sub(attachment, fairlead)
    chord = body3d.norm(delta)
    direction = body3d.unit(delta)
    radial = body3d.dot(body3d.sub(attachment_v, fairlead_v), direction)
    payout = runtime.output_omega_rad_per_s * scenario.capstan_radius_m
    tension = scenario.cable.tension_n(
        paid_length_m=runtime.paid_length_m, chord_length_m=chord,
        radial_speed_m_per_s=radial, payout_speed_m_per_s=payout,
    )
    force_body = body3d.scale(direction, tension)
    force_projectile = body3d.scale(force_body, -1.0)
    return {
        "fairlead": fairlead, "fairlead_v": fairlead_v,
        "attachment": attachment, "attachment_v": attachment_v,
        "projectile_arm": projectile_arm, "direction": direction,
        "chord": chord, "radial": radial, "payout": payout, "tension": tension,
        "force_projectile": force_projectile,
        "lower_force": force_body, "upper_force": (0.0, 0.0, 0.0),
        "lower_torque": body3d.cross(lower_arm, force_body),
        "upper_torque": (0.0, 0.0, 0.0),
        "harness_boundary": "stage09_physical_pelvic_yoke_eye",
    }


@contextmanager
def _physical_boundary(
    dynamic: i22c.Scenario, eyes: tuple[Vec3, Vec3],
    initial_state: I2RuntimeState | None = None,
):
    original = a5b._line_state
    original_loader = i22c._load_checkpoint_runtime
    target = dynamic.i22b.i21.a5b

    def dispatch(
        scenario: a5b.Scenario, side: str, body_state: tuple[float, ...],
        runtime: a5b.ProjectileRuntime,
    ) -> dict[str, Any]:
        if scenario is target:
            return _physical_line_state(scenario, eyes, side, body_state, runtime)
        return original(scenario, side, body_state, runtime)

    a5b._line_state = dispatch
    if initial_state is not None:
        def load_dispatch(scenario: i22c.Scenario) -> tuple[I2RuntimeState, float]:
            if scenario.i22b.i21.a5b is target:
                state = deepcopy(initial_state)
                expected = scenario.checkpoint["runtime"]
                mismatch = i22c._numeric_mismatch(_serialize_runtime(state), expected)
                return state, mismatch
            return original_loader(scenario)

        i22c._load_checkpoint_runtime = load_dispatch
    try:
        yield
    finally:
        a5b._line_state = original
        i22c._load_checkpoint_runtime = original_loader


def load_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("hardware_predictive") is not False:
        raise Stage09B3Error("Stage 9B-3 requires schema 1 and hardware_predictive=false")
    if data.get("motion_authorized") is not False or data.get("support_release_authorized") is not False:
        raise Stage09B3Error("Stage 9B-3 cannot authorize physical motion or support release")
    root, dep = source.parent.parent, data["dependencies"]
    b2_scenario = _resolve(root, dep["stage_09b2_scenario"])
    b2_model = _resolve(root, dep["stage_09b2_model"])
    b2_checkpoint_path = _resolve(root, dep["stage_09b2_checkpoint"])
    baseline_scenario = _resolve(root, dep["baseline_motion_scenario"])
    baseline_model = _resolve(root, dep["baseline_motion_model"])
    baseline_checkpoint_path = _resolve(root, dep["baseline_motion_checkpoint"])
    baseline_summary_path = _resolve(root, dep["baseline_motion_summary"])

    stage09b2 = s09b2.load_scenario(b2_scenario)
    b2_checkpoint = json.loads(b2_checkpoint_path.read_text(encoding="utf-8"))
    if b2_checkpoint.get("status") != "STAGE_09B2_STATIC_YOKE_HARDWARE_SCREEN_PASSED":
        raise Stage09B3Error("Stage 9B-2 checkpoint is not passed")
    if b2_checkpoint.get("integrity_sha256") != s09b2._integrity(b2_checkpoint):
        raise Stage09B3Error("Stage 9B-2 checkpoint integrity mismatch")
    if not b2_checkpoint.get("acceptance_evaluated") or not all(b2_checkpoint.get("acceptance", {}).values()):
        raise Stage09B3Error("Stage 9B-2 acceptance is incomplete")
    provenance = b2_checkpoint.get("provenance", {})
    if provenance.get("scenario_sha256") != _sha(b2_scenario) or provenance.get("model_sha256") != _sha(b2_model):
        raise Stage09B3Error("Stage 9B-2 provenance is stale")

    baseline = i22c.load_scenario(baseline_scenario)
    baseline_checkpoint = json.loads(baseline_checkpoint_path.read_text(encoding="utf-8"))
    baseline_summary = json.loads(baseline_summary_path.read_text(encoding="utf-8"))
    if baseline_checkpoint.get("status") != "I2_2C_SHORT_SUPPORTED_ASCENT_PASSED":
        raise Stage09B3Error("baseline I2-2C checkpoint is not passed")
    if baseline_checkpoint.get("integrity_sha256") != i22c._checkpoint_integrity(baseline_checkpoint):
        raise Stage09B3Error("baseline I2-2C checkpoint integrity mismatch")
    if not baseline_checkpoint.get("acceptance_evaluated") or not all(baseline_checkpoint.get("acceptance", {}).values()):
        raise Stage09B3Error("baseline I2-2C acceptance is incomplete")
    if baseline_summary.get("scenario_sha256") != _sha(baseline_scenario):
        raise Stage09B3Error("baseline summary scenario hash is stale")
    if baseline_summary.get("model_sha256") != _sha(baseline_model):
        raise Stage09B3Error("baseline summary model hash is stale")
    if not all(baseline_summary.get("acceptance", {}).values()):
        raise Stage09B3Error("baseline summary acceptance is incomplete")

    mass = data["mass_accounting"]
    reconstruction = data["reconstruction"]
    sensitivities = tuple(
        SensitivityCase(
            name=str(name), halfspan_m=float(row["halfspan_m"]),
            yoke_mass_scale=float(row["yoke_mass_scale"]),
            yoke_inertia_scale=float(row["yoke_inertia_scale"]),
        )
        for name, row in data["sensitivity_cases"].items()
    )
    scenario = Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source,
        stage09b2_scenario_path=b2_scenario, stage09b2_model_path=b2_model,
        stage09b2_checkpoint_path=b2_checkpoint_path,
        baseline_scenario_path=baseline_scenario, baseline_model_path=baseline_model,
        baseline_checkpoint_path=baseline_checkpoint_path, baseline_summary_path=baseline_summary_path,
        stage09b2=stage09b2, stage09b2_checkpoint=b2_checkpoint,
        baseline=baseline, baseline_checkpoint=baseline_checkpoint, baseline_summary=baseline_summary,
        maximum_person_mass_kg=_m(mass, "maximum_person_mass", "kg"),
        carried_system_mass_kg=_m(mass, "total_carried_system_allowance", "kg"),
        person_lower_kg=_m(mass, "person_lower_allocation", "kg"),
        person_upper_kg=_m(mass, "person_upper_allocation", "kg"),
        carried_lower_kg=_m(mass, "carried_lower_allocation", "kg"),
        carried_upper_kg=_m(mass, "carried_upper_allocation", "kg"),
        settle_duration_s=_m(reconstruction, "supported_settle_duration", "s"),
        settle_dt_s=_m(reconstruction, "supported_settle_time_step", "s"),
        infinitesimal_dt_s=_m(reconstruction, "infinitesimal_step", "s"),
        main_initial_verify_s=_m(reconstruction, "main_initial_verify_duration", "s"),
        main_duration_s=_m(reconstruction, "main_maximum_duration", "s"),
        nominal_halfspan_m=float(b2_checkpoint["hardware_summary"]["cable_eye_halfspan_m"]),
        sensitivities=sensitivities,
        gates={str(key): float(value) for key, value in data["development_gates"].items()},
        not_modeled=tuple(str(value) for value in data["not_modeled"]),
    )
    values = (
        scenario.maximum_person_mass_kg, scenario.carried_system_mass_kg,
        scenario.person_lower_kg, scenario.person_upper_kg,
        scenario.carried_lower_kg, scenario.carried_upper_kg,
        scenario.settle_duration_s, scenario.settle_dt_s,
        scenario.infinitesimal_dt_s, scenario.main_initial_verify_s,
        scenario.main_duration_s,
        scenario.nominal_halfspan_m, *scenario.gates.values(),
        *(value for row in scenario.sensitivities for value in (row.halfspan_m, row.yoke_mass_scale, row.yoke_inertia_scale)),
    )
    if not all(math.isfinite(value) and value > 0.0 for value in values):
        raise Stage09B3Error("Stage 9B-3 scalar inputs must be finite and positive")
    if abs((scenario.person_lower_kg + scenario.person_upper_kg) - scenario.maximum_person_mass_kg) > 1e-9:
        raise Stage09B3Error("person mass allocations do not close")
    if abs((scenario.carried_lower_kg + scenario.carried_upper_kg) - scenario.carried_system_mass_kg) > 1e-9:
        raise Stage09B3Error("carried-system mass allocations do not close")
    if abs(scenario.settle_duration_s / scenario.settle_dt_s - round(scenario.settle_duration_s / scenario.settle_dt_s)) > 1e-10:
        raise Stage09B3Error("settle time step must divide settle duration")
    return scenario


def _zero3() -> Mat3:
    return ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))


def _mat_add(a: Mat3, b: Mat3) -> Mat3:
    return tuple(tuple(a[i][j] + b[i][j] for j in range(3)) for i in range(3))  # type: ignore[return-value]


def _parallel_axis(mass: float, offset: Vec3) -> Mat3:
    radius2 = body3d.dot(offset, offset)
    return tuple(
        tuple(mass * ((radius2 if i == j else 0.0) - offset[i] * offset[j]) for j in range(3))
        for i in range(3)
    )  # type: ignore[return-value]


def _rod_inertia(mass: float, start: Vec3, end: Vec3) -> Mat3:
    delta = body3d.sub(end, start)
    length = body3d.norm(delta)
    direction = body3d.scale(delta, 1.0 / length)
    factor = mass * length * length / 12.0
    return tuple(
        tuple(factor * ((1.0 if i == j else 0.0) - direction[i] * direction[j]) for j in range(3))
        for i in range(3)
    )  # type: ignore[return-value]


def _world_to_local(point: Vec3, origin: Vec3, orientation: body3d.Quat) -> Vec3:
    return body3d.rotate(body3d.quat_conjugate(orientation), body3d.sub(point, origin))


def _geometry_and_mass_properties(
    s: Scenario, *, halfspan_m: float, mass_scale: float, inertia_scale: float
) -> tuple[dict[str, Any], dict[str, Any]]:
    parent_a = s.stage09b2.parent.stage09a
    _audit, scene, _acceptance = s09b2.s09b1.s09a.analyze(parent_a)
    pose_state, error = s09b2.s09b1.s09a._load_checkpoint_runtime(parent_a)
    if error > s.gates["maximum_dependency_import_error"]:
        raise Stage09B3Error("Stage 9A pose reconstruction is not field exact")
    old_body = s.baseline.i22b.i21.a5b.body
    kin = body3d._kinematics(old_body, pose_state.body_state_26)
    geometry_world = s09b2._hardware_geometry(s.stage09b2, scene, halfspan_m=halfspan_m)
    nodes_local = {
        name: _world_to_local(tuple(point), kin["pl"], kin["ql"])
        for name, point in geometry_world["nodes_world_m"].items()
    }
    section = s09b2.square_hollow_section(
        s.stage09b2.tube_width_m, s.stage09b2.tube_wall_m,
        s.stage09b2.young_pa, s.stage09b2.poisson, s.stage09b2.density_kg_m3,
    )
    components: list[dict[str, Any]] = []
    for member in geometry_world["members"]:
        start, end = nodes_local[member["start"]], nodes_local[member["end"]]
        length = body3d.norm(body3d.sub(end, start))
        mass = length * section["mass_per_length_kg_m"] * mass_scale
        components.append({
            "name": member["name"], "kind": "tube_rod", "mass_kg": mass,
            "center_local_m": body3d.scale(body3d.add(start, end), 0.5),
            "intrinsic_inertia_kg_m2": _rod_inertia(mass, start, end),
        })

    density = s.stage09b2.density_kg_m3
    flange_total = 4.0 * s.stage09b2.flange["plate_side_m"] ** 2 * s.stage09b2.flange["plate_thickness_m"] * density * mass_scale
    cable_lug_total = 4.0 * s.stage09b2.cable_eye["lug_width_m"] * (2.0 * s.stage09b2.cable_eye["edge_distance_m"]) * s.stage09b2.cable_eye["lug_plate_m"] * density * mass_scale
    web_lug_total = 16.0 * s.stage09b2.webbing_eye["lug_width_m"] * (2.0 * s.stage09b2.webbing_eye["edge_distance_m"]) * s.stage09b2.webbing_eye["lug_plate_m"] * density * mass_scale
    cable_pin_total = 2.0 * math.pi * (s.stage09b2.cable_eye["pin_diameter_m"] / 2.0) ** 2 * (s.stage09b2.cable_eye["gap_m"] + 2.0 * s.stage09b2.cable_eye["lug_plate_m"]) * density * mass_scale
    web_pin_total = 8.0 * math.pi * (s.stage09b2.webbing_eye["pin_diameter_m"] / 2.0) ** 2 * (s.stage09b2.webbing_eye["gap_m"] + 2.0 * s.stage09b2.webbing_eye["lug_plate_m"]) * density * mass_scale

    def add_points(prefix: str, names: tuple[str, ...], total_mass: float) -> None:
        each = total_mass / len(names)
        for name in names:
            components.append({
                "name": f"{prefix}_{name}", "kind": "interface_point_mass", "mass_kg": each,
                "center_local_m": nodes_local[name], "intrinsic_inertia_kg_m2": _zero3(),
            })

    crossbar_nodes = ("left_front_crossbar", "right_front_crossbar", "left_rear_crossbar", "right_rear_crossbar")
    cable_nodes = ("left_cable_eye", "right_cable_eye")
    web_nodes = tuple(
        f"{side}_{eye}" for side in ("left", "right")
        for eye in ("waist_front", "waist_back", "leg_front", "leg_back")
    )
    add_points("flange", crossbar_nodes, flange_total)
    add_points("cable_lug", cable_nodes, cable_lug_total)
    add_points("web_lug", web_nodes, web_lug_total)
    add_points("cable_pin", cable_nodes, cable_pin_total)
    add_points("web_pin", web_nodes, web_pin_total)

    total_mass = sum(row["mass_kg"] for row in components)
    com = body3d.scale(
        tuple(sum(row["mass_kg"] * row["center_local_m"][i] for row in components) for i in range(3)),
        1.0 / total_mass,
    )
    inertia = _zero3()
    for row in components:
        offset = body3d.sub(row["center_local_m"], com)
        intrinsic = tuple(
            tuple(inertia_scale * value for value in axis)
            for axis in row["intrinsic_inertia_kg_m2"]
        )
        inertia = _mat_add(inertia, _mat_add(intrinsic, _parallel_axis(row["mass_kg"], offset)))
    diagonal = tuple(inertia[i][i] for i in range(3))
    product_max = max(abs(inertia[i][j]) for i in range(3) for j in range(3) if i != j)
    mass_target = float(s.stage09b2_checkpoint["hardware_summary"]["estimated_modeled_hardware_mass_kg"])
    return (
        {
            "nodes_lower_local_m": {name: list(point) for name, point in nodes_local.items()},
            "members": [dict(row) for row in geometry_world["members"]],
            "halfspan_m": halfspan_m,
        },
        {
            "mass_kg": total_mass, "nominal_checkpoint_mass_kg": mass_target,
            "mass_error_from_scaled_nominal_kg": total_mass - mass_target * mass_scale,
            "center_of_mass_old_lower_local_m": list(com),
            "inertia_about_yoke_com_lower_axes_kg_m2": [list(row) for row in inertia],
            "diagonal_inertia_kg_m2": list(diagonal),
            "maximum_product_of_inertia_kg_m2": product_max,
            "discarded_product_inertia_ratio": product_max / max(diagonal),
            "component_count": len(components),
            "reduction": "tube centerlines are uniform slender rods; interfaces are point masses; off-diagonal products are reported and omitted by the inherited diagonal-inertia body kernel",
        },
    )


def _serialize_runtime(state: I2RuntimeState) -> dict[str, Any]:
    runtime = {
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
    return json.loads(json.dumps(runtime, allow_nan=False))


def _retension(
    scenario: i22c.Scenario, state: I2RuntimeState, eyes: tuple[Vec3, Vec3]
) -> dict[str, float]:
    cable = scenario.i22b.i21.a5b.cable
    with _physical_boundary(scenario, eyes):
        lines = i22c._line_states(scenario, state)
    vertical_sum = sum(float(lines[side]["direction"][1]) for side in ("left", "right"))
    target = scenario.i22b.i21.a5b.body.total_mass_kg * scenario.i22b.i21.a5b.gravity_m_per_s2 / vertical_sum
    for side in ("left", "right"):
        runtime = state.projectiles[side]
        chord = float(lines[side]["chord"])
        paid = cable.axial_rigidity_ea_n * chord / (cable.axial_rigidity_ea_n + target)
        runtime.paid_length_m = paid
        runtime.output_angle_rad = paid / scenario.i22b.i21.a5b.capstan_radius_m
        runtime.output_omega_rad_per_s = 0.0
        runtime.paid_length_at_clutch_m = paid + state.axes[side].retrieved_m
        state.axes[side].omega_rad_per_s = 0.0
        state.axes[side].phase_command_a = 0.0
        state.axes[side].phase_current_a = 0.0
    with _physical_boundary(scenario, eyes):
        refreshed = i22c._line_states(scenario, state)
    for side in ("left", "right"):
        state.projectiles[side].last_tension_n = float(refreshed[side]["tension"])
    return {side: float(refreshed[side]["tension"]) for side in ("left", "right")}


def _infinitesimal_audit(
    dynamic: i22c.Scenario, state: I2RuntimeState, dt: float, eyes: tuple[Vec3, Vec3]
) -> dict[str, float]:
    with _physical_boundary(dynamic, eyes):
        tensions = {side: float(row["tension"]) for side, row in i22c._line_states(dynamic, state).items()}
        context = i22c._context("STAGE_09B3_REBUILT_HOLD", tensions)
        full = deepcopy(state)
        values, _stages = i22b._rk4_step(dynamic.i22b, full, context, dt)
        i22b._assign(full, values)
        half = deepcopy(state)
        values, _stages = i22b._rk4_step(dynamic.i22b, half, context, dt / 2.0)
        i22b._assign(half, values)
        values, _stages = i22b._rk4_step(dynamic.i22b, half, context, dt / 2.0)
        i22b._assign(half, values)
        packed_full, packed_half = i22b._pack(full), i22b._pack(half)
        evaluation = i22b._evaluate(dynamic.i22b, state, i22b._pack(state), context)
    derivative = evaluation.derivative
    return {
        "full_vs_two_half_step_max_state_difference": max(abs(a - b) for a, b in zip(packed_full, packed_half, strict=True)),
        "maximum_initial_segment_linear_acceleration_m_per_s2": max(
            body3d.norm(tuple(derivative[7:10])), body3d.norm(tuple(derivative[20:23]))
        ),
        "maximum_initial_segment_angular_acceleration_rad_per_s2": max(
            body3d.norm(tuple(derivative[10:13])), body3d.norm(tuple(derivative[23:26]))
        ),
        "initial_joint_position_gap_m": evaluation.body_kernel.joint_position_gap_m,
        "initial_joint_velocity_gap_m_per_s": evaluation.body_kernel.joint_velocity_gap_m_per_s,
    }


def _settle(
    dynamic: i22c.Scenario, initial: I2RuntimeState, duration: float, dt: float,
    eyes: tuple[Vec3, Vec3],
) -> tuple[I2RuntimeState, dict[str, Any]]:
    state = deepcopy(initial)
    initial_kin = body3d._kinematics(dynamic.i22b.i21.a5b.body, state.body_state_26)
    initial_com = initial_kin["com"]
    steps = int(round(duration / dt))
    maximum_joint_gap = 0.0
    maximum_speed = 0.0
    maximum_angular_speed = 0.0
    samples: list[dict[str, Any]] = []
    output_stride = max(1, int(round(0.02 / dt)))
    with _physical_boundary(dynamic, eyes):
        for index in range(steps + 1):
            lines = i22c._line_states(dynamic, state)
            tensions = {side: float(lines[side]["tension"]) for side in ("left", "right")}
            context = i22c._context("STAGE_09B3_REBUILT_HOLD", tensions)
            evaluation = i22b._evaluate(dynamic.i22b, state, i22b._pack(state), context)
            kin = body3d._kinematics(dynamic.i22b.i21.a5b.body, state.body_state_26)
            speed = body3d.norm(kin["com_v"])
            angular = max(body3d.norm(kin["wl"]), body3d.norm(kin["wu"]))
            maximum_speed = max(maximum_speed, speed)
            maximum_angular_speed = max(maximum_angular_speed, angular)
            maximum_joint_gap = max(maximum_joint_gap, evaluation.body_kernel.joint_position_gap_m)
            if index % output_stride == 0 or index == steps:
                samples.append({
                    "elapsed_settle_s": index * dt, "com_m": list(kin["com"]),
                    "com_speed_m_per_s": speed, "maximum_segment_angular_speed_rad_per_s": angular,
                    "left_tension_n": tensions["left"], "right_tension_n": tensions["right"],
                    "wall_normal_n": evaluation.wall.normal_n,
                    "joint_position_gap_m": evaluation.body_kernel.joint_position_gap_m,
                })
            if index == steps:
                break
            updated, _stages = i22b._rk4_step(dynamic.i22b, state, context, dt)
            i22b._assign(state, updated)
            state.time_s += dt
    final_kin = body3d._kinematics(dynamic.i22b.i21.a5b.body, state.body_state_26)
    with _physical_boundary(dynamic, eyes):
        final_lines = i22c._line_states(dynamic, state)
    for side in ("left", "right"):
        state.projectiles[side].last_tension_n = float(final_lines[side]["tension"])
    state.supervisor_state = "STAGE_09B3_REBUILT_HOLD"
    state.holding_brake_applied = True
    return state, {
        "duration_s": duration, "time_step_s": dt,
        "com_displacement_m": body3d.norm(body3d.sub(final_kin["com"], initial_com)),
        "final_com_speed_m_per_s": body3d.norm(final_kin["com_v"]),
        "final_maximum_segment_angular_speed_rad_per_s": max(body3d.norm(final_kin["wl"]), body3d.norm(final_kin["wu"])),
        "maximum_com_speed_m_per_s": maximum_speed,
        "maximum_segment_angular_speed_rad_per_s": maximum_angular_speed,
        "maximum_joint_position_gap_m": maximum_joint_gap,
        "final_left_tension_n": float(final_lines["left"]["tension"]),
        "final_right_tension_n": float(final_lines["right"]["tension"]),
        "samples": samples,
    }


def build_dynamic_bundle(
    s: Scenario, *, halfspan_m: float | None = None,
    yoke_mass_scale: float = 1.0, yoke_inertia_scale: float = 1.0,
) -> DynamicBundle:
    halfspan = s.nominal_halfspan_m if halfspan_m is None else float(halfspan_m)
    geometry, mass = _geometry_and_mass_properties(
        s, halfspan_m=halfspan, mass_scale=yoke_mass_scale, inertia_scale=yoke_inertia_scale
    )
    old_body = s.baseline.i22b.i21.a5b.body
    expected_total = s.maximum_person_mass_kg + s.carried_system_mass_kg
    if abs(old_body.total_mass_kg - expected_total) > 1e-9:
        raise Stage09B3Error("baseline body mass does not match the declared 160 kg ledger")
    yoke_mass = float(mass["mass_kg"])
    if yoke_mass > s.carried_lower_kg:
        raise Stage09B3Error("yoke mass exceeds the lower carried-system allocation")
    yoke_com = tuple(float(value) for value in mass["center_of_mass_old_lower_local_m"])
    lower_mass = old_body.lower_mass_kg
    lower_base_mass = lower_mass - yoke_mass
    lower_com_shift = body3d.scale(yoke_com, yoke_mass / lower_mass)
    yoke_inertia = tuple(tuple(float(value) for value in row) for row in mass["inertia_about_yoke_com_lower_axes_kg_m2"])
    base_inertia = tuple(float(value) for value in old_body.lower_inertia_local_kg_m2)
    aggregate = _mat_add(
        _mat_add(
            tuple(tuple(base_inertia[i] if i == j else 0.0 for j in range(3)) for i in range(3)),  # type: ignore[arg-type]
            _parallel_axis(lower_base_mass, body3d.scale(lower_com_shift, -1.0)),
        ),
        _mat_add(yoke_inertia, _parallel_axis(yoke_mass, body3d.sub(yoke_com, lower_com_shift))),
    )
    new_body = replace(
        old_body,
        lower_inertia_local_kg_m2=tuple(aggregate[i][i] for i in range(3)),
        lower_com_to_joint_local_m=body3d.sub(old_body.lower_com_to_joint_local_m, lower_com_shift),
    )

    state, import_error = i22c._load_checkpoint_runtime(s.baseline)
    pl, ql, vl, wl, pu, qu, vu, wu = body3d._unpack(state.body_state_26)
    shift_world = body3d.rotate(ql, lower_com_shift)
    new_pl = body3d.add(pl, shift_world)
    new_vl = body3d.add(vl, body3d.cross(wl, shift_world))
    state.body_state_26 = body3d._normalize_state(body3d._pack(new_pl, ql, new_vl, wl, pu, qu, vu, wu))
    eyes_old_lower = (
        tuple(float(value) for value in geometry["nodes_lower_local_m"]["left_cable_eye"]),
        tuple(float(value) for value in geometry["nodes_lower_local_m"]["right_cable_eye"]),
    )
    eyes_new_lower = tuple(body3d.sub(eye, lower_com_shift) for eye in eyes_old_lower)
    new_a5b = replace(s.baseline.i22b.i21.a5b, body=new_body)
    new_i21 = replace(s.baseline.i22b.i21, a5b=new_a5b)
    preliminary_i22b = replace(s.baseline.i22b, i21=new_i21)
    old_state, _ = i22c._load_checkpoint_runtime(s.baseline)
    old_kin = body3d._kinematics(old_body, old_state.body_state_26)
    old_wall, old_penetration = i22b._wall_normal(s.baseline.i22b, old_kin, True)
    new_kin = body3d._kinematics(new_body, state.body_state_26)
    new_standoff = preliminary_i22b.wall_plane_z_m - new_kin["com"][2] + old_penetration
    new_i22b = replace(preliminary_i22b, wall_standoff_m=new_standoff)
    new_i21 = replace(new_i21, a5b=new_a5b)
    new_i22b = replace(new_i22b, i21=new_i21)
    temporary_checkpoint = {
        "absolute_time_s": state.time_s,
        "supports": {"ground_active": False, "wall_contact_active": True},
        "runtime": _serialize_runtime(state), "integrity_sha256": "reconstructed-not-sealed",
    }
    dynamic = replace(
        s.baseline, i22b=new_i22b, checkpoint=temporary_checkpoint,
        checkpoint_path=s.stage09b2_checkpoint_path,
        initial_verify_duration_s=s.main_initial_verify_s,
        duration_s=s.main_duration_s,
    )
    target_tensions = _retension(dynamic, state, eyes_new_lower)
    temporary_checkpoint["runtime"] = _serialize_runtime(state)
    dynamic = replace(dynamic, checkpoint=temporary_checkpoint)
    infinitesimal = _infinitesimal_audit(dynamic, state, s.infinitesimal_dt_s, eyes_new_lower)
    settled, settle = _settle(dynamic, state, s.settle_duration_s, s.settle_dt_s, eyes_new_lower)
    settled_checkpoint = {
        "absolute_time_s": settled.time_s,
        "supports": {"ground_active": False, "wall_contact_active": True},
        "runtime": _serialize_runtime(settled), "integrity_sha256": "reconstructed-not-sealed",
    }
    dynamic = replace(dynamic, checkpoint=settled_checkpoint)
    initial_eye_error = 0.0
    with _physical_boundary(dynamic, eyes_new_lower):
        initial_lines = i22c._line_states(dynamic, settled)
    kin_settled = body3d._kinematics(new_body, settled.body_state_26)
    for side, local in zip(("left", "right"), eyes_new_lower, strict=True):
        expected_eye = body3d.add(kin_settled["pl"], body3d.rotate(kin_settled["ql"], local))
        initial_eye_error = max(initial_eye_error, body3d.norm(body3d.sub(tuple(initial_lines[side]["fairlead"]), expected_eye)))
    mass.update({
        "lower_base_mass_after_placeholder_replacement_kg": lower_base_mass,
        "lower_com_shift_local_m": list(lower_com_shift),
        "aggregate_lower_diagonal_inertia_kg_m2": list(new_body.lower_inertia_local_kg_m2),
        "aggregate_total_mass_kg": new_body.total_mass_kg,
        "residual_lower_carried_equipment_mass_kg": s.carried_lower_kg - yoke_mass,
    })
    reconstruction = {
        "baseline_checkpoint_import_max_abs_error": import_error,
        "old_motion_field_exact_continuation_used": False,
        "source_pose": "sealed I2-2B pre-ascent pose",
        "absolute_time_before_settle_s": state.time_s,
        "absolute_time_after_settle_s": settled.time_s,
        "old_wall_normal_n": old_wall,
        "preserved_initial_wall_penetration_m": old_penetration,
        "target_pretension_n": target_tensions,
        "cable_eye_local_reconstruction_error_m": initial_eye_error,
        "harness_boundary": {side: initial_lines[side]["harness_boundary"] for side in ("left", "right")},
        "infinitesimal": infinitesimal,
    }
    return DynamicBundle(
        dynamic=dynamic, reconstructed_state=state, settled_state=settled,
        reconstruction=reconstruction, settle=settle,
        mass_properties=mass, geometry_local=geometry,
        cable_eyes_lower_local_m=eyes_new_lower,
    )


def _run_case(
    dynamic: i22c.Scenario, case: i22c.Case, eyes: tuple[Vec3, Vec3],
    initial_state: I2RuntimeState,
) -> i22c.Result:
    with _physical_boundary(dynamic, eyes, initial_state):
        return i22c.simulate_case(dynamic, case)


def _compact_motion(summary: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "terminal_state", "fault_code", "completed", "achieved_rise_m",
        "final_rise_error_m", "maximum_height_overshoot_m", "maximum_tension_n",
        "minimum_tension_during_motion_n", "maximum_left_right_tension_mismatch_n",
        "maximum_phase_current_a", "maximum_body_speed_m_per_s",
        "maximum_body_angular_speed_rad_per_s", "minimum_wall_normal_during_motion_n",
        "maximum_wall_contact_force_n", "maximum_wall_penetration_m",
        "maximum_ground_normal_n", "fault_descent_m", "receiver_seated_throughout",
        "holding_brakes_applied_at_terminal", "support_release_occurred",
        "ground_used_during_ascent", "maximum_joint_position_gap_m",
        "maximum_cable_transport_or_endpoint_residual", "maximum_linear_momentum_residual_n_s",
        "maximum_angular_momentum_residual_n_m_s", "maximum_mechanical_energy_residual_j",
        "maximum_electrical_power_residual_w", "battery_energy_residual_j",
        "bus_axis_energy_residual_j", "maximum_thermal_energy_residual_j",
    )
    return {key: summary[key] for key in keys}


def analyze(s: Scenario) -> tuple[dict[str, Any], dict[str, bool], dict[str, i22c.Result]]:
    bundle = build_dynamic_bundle(s)
    with _physical_boundary(bundle.dynamic, bundle.cable_eyes_lower_local_m, bundle.settled_state):
        raw_results = i22c.run_all_cases(bundle.dynamic)
        nominal = raw_results["nominal_short_supported_ascent"]
        convergence = i22c.convergence_check(bundle.dynamic, nominal)
        inherited_stress = i22c.stress_sweep(bundle.dynamic)
        inherited_acceptance = i22c.evaluate_acceptance(bundle.dynamic, raw_results, convergence, inherited_stress)
    sensitivity: dict[str, dict[str, Any]] = {}
    nominal_case = next(row for row in bundle.dynamic.cases if row.name == "nominal_short_supported_ascent")
    for case in s.sensitivities:
        varied = build_dynamic_bundle(
            s, halfspan_m=case.halfspan_m,
            yoke_mass_scale=case.yoke_mass_scale,
            yoke_inertia_scale=case.yoke_inertia_scale,
        )
        result = _run_case(
            varied.dynamic, nominal_case, varied.cable_eyes_lower_local_m,
            varied.settled_state,
        )
        sensitivity[case.name] = {
            "halfspan_m": case.halfspan_m, "yoke_mass_scale": case.yoke_mass_scale,
            "yoke_inertia_scale": case.yoke_inertia_scale,
            "yoke_mass_kg": varied.mass_properties["mass_kg"],
            "settle_final_com_speed_m_per_s": varied.settle["final_com_speed_m_per_s"],
            **_compact_motion(result.summary),
        }

    baseline_nominal = s.baseline_summary["cases"]["nominal_short_supported_ascent"]
    current = nominal.summary
    comparison = {
        "baseline_is_comparison_only": True,
        "baseline_peak_tension_n": baseline_nominal["maximum_tension_n"],
        "changed_peak_tension_n": current["maximum_tension_n"],
        "peak_tension_change_fraction": (
            float(current["maximum_tension_n"]) / float(baseline_nominal["maximum_tension_n"]) - 1.0
        ),
        "baseline_peak_phase_current_a": baseline_nominal["maximum_phase_current_a"],
        "changed_peak_phase_current_a": current["maximum_phase_current_a"],
        "peak_current_change_fraction": (
            float(current["maximum_phase_current_a"]) / float(baseline_nominal["maximum_phase_current_a"]) - 1.0
        ),
        "baseline_height_overshoot_m": baseline_nominal["maximum_height_overshoot_m"],
        "changed_height_overshoot_m": current["maximum_height_overshoot_m"],
        "baseline_peak_body_angular_speed_rad_per_s": baseline_nominal["maximum_body_angular_speed_rad_per_s"],
        "changed_peak_body_angular_speed_rad_per_s": current["maximum_body_angular_speed_rad_per_s"],
    }
    max_dynamic_tension = max(
        [float(row.summary["maximum_tension_n"]) for row in raw_results.values()]
        + [float(row["maximum_tension_n"]) for row in sensitivity.values()]
        + [float(row["maximum_tension_n"]) for row in inherited_stress.values()]
    )
    hardware_envelope = float(s.stage09b2_checkpoint["hardware_summary"]["maximum_development_cable_load_n"])
    fault_results = {name: row for name, row in raw_results.items() if name != "nominal_short_supported_ascent"}
    audit = {
        "reconstruction": bundle.reconstruction,
        "mass_properties": bundle.mass_properties,
        "geometry_local": bundle.geometry_local,
        "supported_settle": bundle.settle,
        "nominal": _compact_motion(current),
        "fault_cases": {name: _compact_motion(row.summary) for name, row in fault_results.items()},
        "convergence": convergence,
        "inherited_parameter_stress": inherited_stress,
        "sensitivity_cases": sensitivity,
        "comparison_to_stale_baseline": comparison,
        "inherited_motion_acceptance": inherited_acceptance,
        "maximum_dynamic_tension_across_campaign_n": max_dynamic_tension,
        "stage09b2_development_cable_envelope_n": hardware_envelope,
        "dynamic_tension_fraction_of_static_development_envelope": max_dynamic_tension / hardware_envelope,
    }
    g = s.gates
    mass = bundle.mass_properties
    settle = bundle.settle
    recon = bundle.reconstruction
    acceptance = {
        "sealed_stage09b2_and_baseline_dependencies_are_fresh_and_passed": (
            recon["baseline_checkpoint_import_max_abs_error"] <= g["maximum_dependency_import_error"]
        ),
        "changed_geometry_is_reconstructed_not_field_exactly_continued": (
            recon["old_motion_field_exact_continuation_used"] is False
            and s.stage09b2_checkpoint["connector_geometry_changed"] is True
        ),
        "worst_case_mass_ledger_remains_120kg_person_plus_40kg_system": (
            abs(mass["aggregate_total_mass_kg"] - g["required_total_mass_kg"]) <= g["maximum_mass_ledger_error_kg"]
            and abs(s.maximum_person_mass_kg + s.carried_system_mass_kg - g["required_total_mass_kg"]) <= g["maximum_mass_ledger_error_kg"]
            and mass["mass_kg"] <= g["maximum_yoke_mass_fraction_of_lower_carried_allowance"] * s.carried_lower_kg
        ),
        "stage09b2_yoke_mass_and_nominal_355mm_halfspan_are_imported": (
            abs(mass["mass_error_from_scaled_nominal_kg"]) <= g["maximum_mass_ledger_error_kg"]
            and abs(bundle.geometry_local["halfspan_m"] - g["required_nominal_halfspan_m"]) <= 1e-12
        ),
        "physical_pelvic_yoke_eyes_replace_the_rejected_virtual_connector": (
            recon["cable_eye_local_reconstruction_error_m"] <= g["maximum_cable_eye_local_reconstruction_error_m"]
            and all(value == "stage09_physical_pelvic_yoke_eye" for value in recon["harness_boundary"].values())
        ),
        "diagonal_inertia_reduction_reports_and_bounds_discarded_products": (
            mass["discarded_product_inertia_ratio"] <= g["maximum_discarded_product_inertia_ratio"]
        ),
        "infinitesimal_step_reduction_is_converged_and_constraints_start_closed": (
            recon["infinitesimal"]["full_vs_two_half_step_max_state_difference"]
            <= g["maximum_infinitesimal_full_vs_two_half_step_difference"]
            and recon["infinitesimal"]["initial_joint_position_gap_m"] <= g["maximum_settle_joint_position_gap_m"]
        ),
        "supported_zero_command_rebuild_settles_before_motion": (
            settle["com_displacement_m"] <= g["maximum_settle_com_displacement_m"]
            and settle["final_com_speed_m_per_s"] <= g["maximum_settle_final_com_speed_m_per_s"]
            and settle["final_maximum_segment_angular_speed_rad_per_s"] <= g["maximum_settle_final_angular_speed_rad_per_s"]
            and settle["maximum_joint_position_gap_m"] <= g["maximum_settle_joint_position_gap_m"]
        ),
        "all_inherited_motion_energy_fault_and_convergence_gates_pass": all(inherited_acceptance.values()),
        "nominal_changed_geometry_motion_completes_supported_and_brake_held": (
            current["completed"] and current["fault_code"] == "NONE"
            and current["holding_brakes_applied_at_terminal"]
            and not current["support_release_occurred"] and not current["ground_used_during_ascent"]
        ),
        "nominal_control_change_from_stale_baseline_is_bounded": (
            abs(comparison["peak_tension_change_fraction"]) <= g["maximum_nominal_peak_tension_change_fraction_from_baseline"]
            and abs(comparison["peak_current_change_fraction"]) <= g["maximum_nominal_peak_current_change_fraction_from_baseline"]
            and current["maximum_height_overshoot_m"] <= g["maximum_nominal_height_overshoot_m"]
        ),
        "all_declared_faults_are_detected_supported_and_brake_held": (
            len(fault_results) == int(g["required_fault_case_count"])
            and all(
                row.summary["fault_code"] != "NONE"
                and row.summary["terminal_state"] == "I2_2C_FAULT_BRAKE_HELD"
                and row.summary["holding_brakes_applied_at_terminal"]
                and not row.summary["support_release_occurred"]
                and not row.summary["ground_used_during_ascent"]
                for row in fault_results.values()
            )
        ),
        "all_declared_geometry_mass_and_inertia_sensitivities_complete": (
            len(sensitivity) == int(g["required_sensitivity_case_count"])
            and all(row["completed"] and row["fault_code"] == "NONE" for row in sensitivity.values())
        ),
        "dynamic_tensions_remain_inside_stage09b2_static_development_envelope": (
            audit["dynamic_tension_fraction_of_static_development_envelope"]
            <= g["maximum_dynamic_tension_fraction_of_stage09b2_development_envelope"]
        ),
        "simulation_scope_retains_wall_support_and_prohibits_hardware_or_human_claims": (
            not current["support_release_occurred"]
            and s.stage09b2_checkpoint["hardware_predictive"] is False
            and s.stage09b2_checkpoint["support_release_authorized"] is False
        ),
    }
    return audit, acceptance, raw_results


def seal_checkpoint(
    s: Scenario, audit: dict[str, Any], acceptance: dict[str, bool], nominal: i22c.Result
) -> dict[str, Any] | None:
    if not acceptance or not all(acceptance.values()) or nominal.checkpoint is None:
        return None
    document = {
        "schema_version": 1,
        "status": "STAGE_09B3_CHANGED_GEOMETRY_SUPPORTED_MOTION_PASSED",
        "acceptance_evaluated": True,
        "hardware_predictive": False,
        "motion_authorized": False,
        "support_release_authorized": False,
        "simulation_motion_revalidated_for_this_boundary": True,
        "absolute_time_s": nominal.checkpoint["absolute_time_s"],
        "provenance": {
            "scenario_sha256": _sha(s.source_path),
            "model_sha256": _sha(Path(__file__).resolve()),
            "input_stage09b2_checkpoint_sha256": _sha(s.stage09b2_checkpoint_path),
            "input_stage09b2_integrity_sha256": s.stage09b2_checkpoint["integrity_sha256"],
            "comparison_i2_2c_checkpoint_sha256": _sha(s.baseline_checkpoint_path),
            "comparison_i2_2c_integrity_sha256": s.baseline_checkpoint["integrity_sha256"],
        },
        "supports": {"ground_active": False, "wall_contact_active": True, "left_receiver_active": True, "right_receiver_active": True},
        "runtime": deepcopy(nominal.checkpoint["runtime"]),
        "boundary_summary": {
            "total_mass_kg": audit["mass_properties"]["aggregate_total_mass_kg"],
            "yoke_mass_kg": audit["mass_properties"]["mass_kg"],
            "cable_eye_halfspan_m": audit["geometry_local"]["halfspan_m"],
            "harness_boundary": "physical pelvic-yoke eyes rigidly reduced to the lower body",
            "maximum_campaign_tension_n": audit["maximum_dynamic_tension_across_campaign_n"],
            "static_development_envelope_fraction": audit["dynamic_tension_fraction_of_static_development_envelope"],
        },
        "acceptance": dict(acceptance),
        "not_modeled": list(s.not_modeled),
    }
    document["integrity_sha256"] = _integrity(document)
    return document
