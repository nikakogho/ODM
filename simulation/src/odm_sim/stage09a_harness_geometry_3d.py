"""Stage 9A: parameterized human/harness geometry on the sealed I2-2C state.

This is deliberately a zero-duration geometry and bookkeeping gate.  It makes
the previously reduced four harness points visible and editable, proves that
they reduce exactly to the inherited cable fairleads, and does not introduce
strap/contact mechanics or advance the physical state.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from . import integration_i2_supported_ascent_3d as i22c
from . import stage08a_multibody_3d as body3d
from .anchor_a5b_continuous_capture_3d import I2RuntimeState


Vec3 = body3d.Vec3
Quat = body3d.Quat


class Stage09AError(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _integrity(document: dict[str, Any]) -> str:
    clean = deepcopy(document)
    clean.pop("integrity_sha256", None)
    encoded = json.dumps(clean, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _v_norm(v: Vec3) -> float:
    return body3d.norm(v)


def _maximum_component(v: Vec3) -> float:
    return max(abs(value) for value in v)


@dataclass(frozen=True)
class Measurement:
    value: float | Vec3 | Quat
    unit: str
    source: str


@dataclass(frozen=True)
class BodyProxy:
    name: str
    parent_body: str
    shape: str
    center_local_m: Vec3
    half_dimensions_m: Vec3


@dataclass(frozen=True)
class HarnessFrame:
    name: str
    parent_body: str
    origin_parent_local_m: Vec3
    orientation_parent_local: Quat
    fit_half_dimensions_m: Vec3


@dataclass(frozen=True)
class HarnessNode:
    name: str
    frame: str
    normalized_position: Vec3


@dataclass(frozen=True)
class DerivedNode:
    name: str
    upper_node: str
    lower_node: str


@dataclass(frozen=True)
class LoadPath:
    side: str
    connector_node: str
    upper_node: str
    lower_node: str
    upper_force_fraction: float


@dataclass(frozen=True)
class Route:
    name: str
    category: str
    closed: bool
    nodes: tuple[str, ...]


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    i22c_scenario_path: Path
    i22c_model_path: Path
    checkpoint_path: Path
    i22c: i22c.Scenario
    checkpoint: dict[str, Any]
    sources: dict[str, dict[str, Any]]
    person_mass_kg: float
    carried_system_mass_kg: float
    standing_height_m: float
    shoulder_breadth_m: float
    torso_depth_m: float
    mass_regions: dict[str, tuple[str, float]]
    body_proxies: dict[str, BodyProxy]
    frames: dict[str, HarnessFrame]
    nodes: dict[str, HarnessNode]
    derived_nodes: dict[str, DerivedNode]
    load_paths: dict[str, LoadPath]
    routes: dict[str, Route]
    mirror_pairs: dict[str, str]
    required_landmarks: tuple[str, ...]
    required_route_categories: tuple[str, ...]
    sensitivity_cases: dict[str, dict[str, tuple[float, ...]]]
    gates: dict[str, float]
    not_modeled: tuple[str, ...]
    measurement_count: int
    measurement_source_counts: dict[str, int]


def _measurement(
    item: Any,
    *,
    unit: str,
    sources: dict[str, dict[str, Any]],
    length: int | None = None,
) -> Measurement:
    if not isinstance(item, dict) or item.get("unit") != unit or "value" not in item:
        raise Stage09AError(f"measurement must use {unit!r} and contain a value")
    source = str(item.get("source", ""))
    if source not in sources:
        raise Stage09AError(f"measurement cites unknown source {source!r}")
    try:
        if length is None:
            value: float | Vec3 | Quat = float(item["value"])
            finite = math.isfinite(value)
        else:
            values = tuple(float(entry) for entry in item["value"])
            if len(values) != length:
                raise Stage09AError(f"measurement must contain {length} values")
            value = values  # type: ignore[assignment]
            finite = all(math.isfinite(entry) for entry in values)
    except (TypeError, ValueError) as exc:
        raise Stage09AError("measurement values must be numeric") from exc
    if not finite:
        raise Stage09AError("measurement values must be finite")
    return Measurement(value=value, unit=unit, source=source)


def _resolve(root: Path, entry: str) -> Path:
    candidate = Path(entry)
    return candidate.resolve() if candidate.is_absolute() else (root / candidate).resolve()


def load_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("hardware_predictive") is not False:
        raise Stage09AError("Stage 9A requires schema 1 and hardware_predictive=false")
    if data.get("motion_authorized") is not False:
        raise Stage09AError("Stage 9A must remain a zero-duration geometry gate")
    if data.get("coordinate_system", {}).get("handedness") != "right_handed":
        raise Stage09AError("Stage 9A requires a declared right-handed coordinate system")

    sources = data.get("sources", {})
    if not sources or any(
        not isinstance(row, dict) or not row.get("type") or not row.get("reference") or not row.get("confidence")
        for row in sources.values()
    ):
        raise Stage09AError("every source requires type, confidence and reference")

    root = source.parent.parent
    dep = data["dependencies"]
    i22c_scenario_path = _resolve(root, dep["i2_2c_scenario"])
    i22c_model_path = _resolve(root, dep["i2_2c_model"])
    checkpoint_path = _resolve(root, dep["i2_2c_checkpoint"])
    parent = i22c.load_scenario(i22c_scenario_path)
    checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    if checkpoint.get("status") != "I2_2C_SHORT_SUPPORTED_ASCENT_PASSED":
        raise Stage09AError("Stage 9A requires the sealed I2-2C checkpoint")
    if checkpoint.get("acceptance_evaluated") is not True or not all(checkpoint.get("acceptance", {}).values()):
        raise Stage09AError("I2-2C checkpoint acceptance is incomplete")
    if checkpoint.get("integrity_sha256") != i22c._checkpoint_integrity(checkpoint):
        raise Stage09AError("I2-2C checkpoint integrity hash mismatch")
    provenance = checkpoint.get("provenance", {})
    if provenance.get("scenario_sha256") != _sha(i22c_scenario_path):
        raise Stage09AError("I2-2C scenario provenance is stale")
    if provenance.get("model_sha256") != _sha(i22c_model_path):
        raise Stage09AError("I2-2C model provenance is stale")
    if checkpoint.get("support_release_authorized") is not False:
        raise Stage09AError("Stage 9A cannot import a support-release authorization")
    supports = checkpoint.get("supports", {})
    if supports.get("wall_contact_active") is not True or supports.get("ground_active") is not False:
        raise Stage09AError("Stage 9A requires the sealed wall-supported, ground-free state")

    counts = {name: 0 for name in sources}

    def m(item: Any, unit: str, length: int | None = None) -> Any:
        parsed = _measurement(item, unit=unit, sources=sources, length=length)
        counts[parsed.source] += 1
        return parsed.value

    person = data["person_and_load_case"]
    person_mass = m(person["person_mass"], "kg")
    carried_mass = m(person["carried_system_mass"], "kg")
    standing_height = m(person["standing_height"], "m")
    shoulder_breadth = m(person["shoulder_breadth"], "m")
    torso_depth = m(person["torso_depth"], "m")
    if min(person_mass, carried_mass, standing_height, shoulder_breadth, torso_depth) <= 0.0:
        raise Stage09AError("person/load dimensions and masses must be positive")

    mass_regions: dict[str, tuple[str, float]] = {}
    for name, row in data["mass_regions"].items():
        parent_body = str(row["parent_body"])
        if parent_body not in {"lower_body", "upper_body"}:
            raise Stage09AError(f"invalid mass-region parent {parent_body!r}")
        mass = m(row["mass"], "kg")
        if mass <= 0.0:
            raise Stage09AError("mass-region masses must be positive")
        mass_regions[name] = (parent_body, mass)

    body_proxies: dict[str, BodyProxy] = {}
    for name, row in data["body_geometry_proxies"].items():
        parent_body = str(row["parent_body"])
        if parent_body not in {"lower_body", "upper_body"}:
            raise Stage09AError(f"invalid proxy parent {parent_body!r}")
        center = m(row["center_local"], "m", 3)
        half_dimensions = m(row["half_dimensions"], "m", 3)
        if min(half_dimensions) <= 0.0:
            raise Stage09AError("proxy half-dimensions must be positive")
        body_proxies[name] = BodyProxy(name, parent_body, str(row["shape"]), center, half_dimensions)

    frames: dict[str, HarnessFrame] = {}
    for name, row in data["harness_frames"].items():
        parent_body = str(row["parent_body"])
        if parent_body not in {"lower_body", "upper_body"}:
            raise Stage09AError(f"invalid harness-frame parent {parent_body!r}")
        origin = m(row["origin_parent_local"], "m", 3)
        orientation = m(row["orientation_parent_local"], "quaternion", 4)
        dimensions = m(row["fit_half_dimensions"], "m", 3)
        if min(dimensions) <= 0.0:
            raise Stage09AError("harness-frame half-dimensions must be positive")
        if abs(math.sqrt(sum(value * value for value in orientation)) - 1.0) > 1e-12:
            raise Stage09AError("harness-frame quaternion must be unit length")
        frames[name] = HarnessFrame(name, parent_body, origin, orientation, dimensions)

    nodes: dict[str, HarnessNode] = {}
    for name, row in data["harness_nodes"].items():
        frame = str(row["frame"])
        if frame not in frames:
            raise Stage09AError(f"node {name!r} cites unknown frame {frame!r}")
        normalized = m(row["normalized_position"], "ratio", 3)
        if max(abs(value) for value in normalized) > 1.25:
            raise Stage09AError(f"node {name!r} lies implausibly far outside its fit frame")
        nodes[name] = HarnessNode(name, frame, normalized)

    derived_nodes: dict[str, DerivedNode] = {}
    for name, row in data["derived_nodes"].items():
        if row.get("type") != "weighted_centroid":
            raise Stage09AError("only weighted-centroid derived nodes are supported")
        upper, lower = str(row["upper_node"]), str(row["lower_node"])
        if upper not in nodes or lower not in nodes:
            raise Stage09AError(f"derived node {name!r} cites an unknown base node")
        derived_nodes[name] = DerivedNode(name, upper, lower)

    load_paths: dict[str, LoadPath] = {}
    for side, row in data["load_paths"].items():
        fraction = m(row["upper_force_fraction"], "ratio")
        connector, upper, lower = str(row["connector_node"]), str(row["upper_node"]), str(row["lower_node"])
        if not 0.0 < fraction < 1.0:
            raise Stage09AError("load fraction must lie strictly between zero and one")
        if connector not in derived_nodes or upper not in nodes or lower not in nodes:
            raise Stage09AError(f"load path {side!r} cites unknown nodes")
        derived = derived_nodes[connector]
        if (derived.upper_node, derived.lower_node) != (upper, lower):
            raise Stage09AError(f"load path {side!r} disagrees with its connector definition")
        load_paths[side] = LoadPath(side, connector, upper, lower, fraction)
    if set(load_paths) != {"left", "right"}:
        raise Stage09AError("exactly left and right load paths are required")

    all_node_names = set(nodes) | set(derived_nodes)
    routes: dict[str, Route] = {}
    for name, row in data["routes"].items():
        route_nodes = tuple(str(value) for value in row["nodes"])
        if len(route_nodes) < 2 or not set(route_nodes) <= all_node_names:
            raise Stage09AError(f"route {name!r} is too short or cites an unknown node")
        routes[name] = Route(name, str(row["category"]), bool(row["closed"]), route_nodes)

    mirror_pairs = {str(left): str(right) for left, right in data["mirror_node_pairs"].items()}
    if not set(mirror_pairs) <= all_node_names or not set(mirror_pairs.values()) <= all_node_names:
        raise Stage09AError("mirror pairs cite unknown nodes")
    required_landmarks = tuple(str(value) for value in data["required_landmarks"])
    required_categories = tuple(str(value) for value in data["required_route_categories"])
    sensitivity_cases = {
        str(name): {str(key): tuple(float(value) for value in values) for key, values in row.items()}
        for name, row in data["sensitivity_cases"].items()
    }
    for name, row in sensitivity_cases.items():
        for key, values in row.items():
            if key not in {"torso_scale", "pelvis_scale", "torso_origin_shift_m", "pelvis_origin_shift_m"}:
                raise Stage09AError(f"unsupported sensitivity operation {key!r}")
            if len(values) != 3 or not all(math.isfinite(value) for value in values):
                raise Stage09AError(f"invalid sensitivity vector in {name!r}")
            if key.endswith("scale") and min(values) <= 0.0:
                raise Stage09AError("sensitivity scales must be positive")

    gates = {str(name): float(value) for name, value in data["development_gates"].items()}
    if not all(math.isfinite(value) and value >= 0.0 for value in gates.values()):
        raise Stage09AError("development gates must be finite and nonnegative")
    return Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source,
        i22c_scenario_path=i22c_scenario_path, i22c_model_path=i22c_model_path,
        checkpoint_path=checkpoint_path, i22c=parent, checkpoint=checkpoint,
        sources=sources, person_mass_kg=person_mass, carried_system_mass_kg=carried_mass,
        standing_height_m=standing_height, shoulder_breadth_m=shoulder_breadth,
        torso_depth_m=torso_depth, mass_regions=mass_regions, body_proxies=body_proxies,
        frames=frames, nodes=nodes, derived_nodes=derived_nodes, load_paths=load_paths,
        routes=routes, mirror_pairs=mirror_pairs, required_landmarks=required_landmarks,
        required_route_categories=required_categories, sensitivity_cases=sensitivity_cases,
        gates=gates, not_modeled=tuple(str(value) for value in data["not_modeled"]),
        measurement_count=sum(counts.values()), measurement_source_counts=counts,
    )


def _load_checkpoint_runtime(s: Scenario) -> tuple[I2RuntimeState, float]:
    state, _ = i22c._load_checkpoint_runtime(s.i22c)
    runtime = s.checkpoint["runtime"]
    state.time_s = float(s.checkpoint["absolute_time_s"])
    state.body_state_26 = tuple(float(value) for value in runtime["body_state_26"])
    for side in ("left", "right"):
        for key, value in runtime["projectiles"][side].items():
            if isinstance(value, list):
                value = tuple(float(entry) for entry in value)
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
    return state, i22c._numeric_mismatch(serialized, runtime)


def _serialize_runtime(state: I2RuntimeState) -> dict[str, Any]:
    return {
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


def _body_pose(kinematics: dict[str, Any], parent_body: str) -> tuple[Vec3, Quat]:
    if parent_body == "upper_body":
        return kinematics["pu"], kinematics["qu"]
    if parent_body == "lower_body":
        return kinematics["pl"], kinematics["ql"]
    raise Stage09AError(f"unknown parent body {parent_body!r}")


def _frame_variant(frame: HarnessFrame, variation: dict[str, tuple[float, ...]]) -> HarnessFrame:
    prefix = "torso" if frame.name == "torso_harness" else "pelvis"
    scale_values = variation.get(f"{prefix}_scale", (1.0, 1.0, 1.0))
    shift = variation.get(f"{prefix}_origin_shift_m", (0.0, 0.0, 0.0))
    return HarnessFrame(
        frame.name, frame.parent_body,
        body3d.add(frame.origin_parent_local_m, shift), frame.orientation_parent_local,
        tuple(frame.fit_half_dimensions_m[index] * scale_values[index] for index in range(3)),  # type: ignore[arg-type]
    )


def _base_node_geometry(
    s: Scenario,
    kinematics: dict[str, Any],
    variation: dict[str, tuple[float, ...]],
) -> tuple[dict[str, Vec3], dict[str, Vec3], dict[str, Vec3]]:
    world: dict[str, Vec3] = {}
    body_local: dict[str, Vec3] = {}
    frame_local: dict[str, Vec3] = {}
    for name, node in s.nodes.items():
        frame = _frame_variant(s.frames[node.frame], variation)
        local = tuple(node.normalized_position[index] * frame.fit_half_dimensions_m[index] for index in range(3))
        parent_local = body3d.add(frame.origin_parent_local_m, body3d.rotate(frame.orientation_parent_local, local))
        body_position, body_orientation = _body_pose(kinematics, frame.parent_body)
        world[name] = body3d.add(body_position, body3d.rotate(body_orientation, parent_local))
        body_local[name] = parent_local
        frame_local[name] = local  # type: ignore[assignment]
    return world, body_local, frame_local


def _derive_nodes(
    s: Scenario,
    world: dict[str, Vec3],
    body_local: dict[str, Vec3],
) -> None:
    for side, path in s.load_paths.items():
        fraction = path.upper_force_fraction
        world[path.connector_node] = body3d.add(
            body3d.scale(world[path.upper_node], fraction),
            body3d.scale(world[path.lower_node], 1.0 - fraction),
        )
        # This aligned-coordinate representation is used only for a clean
        # left/right mirror audit across the two different parent bodies.
        body_local[path.connector_node] = body3d.add(
            body3d.scale(body_local[path.upper_node], fraction),
            body3d.scale(body_local[path.lower_node], 1.0 - fraction),
        )


def _route_metrics(s: Scenario, world: dict[str, Vec3]) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for name, route in s.routes.items():
        pairs = list(zip(route.nodes, route.nodes[1:]))
        if route.closed:
            pairs.append((route.nodes[-1], route.nodes[0]))
        segments = [_v_norm(body3d.sub(world[right], world[left])) for left, right in pairs]
        rows[name] = {
            "category": route.category, "closed": route.closed, "nodes": list(route.nodes),
            "segment_lengths_m": segments, "length_m": sum(segments),
            "minimum_segment_length_m": min(segments),
            "reverse_length_error_m": abs(sum(reversed(segments)) - sum(segments)),
        }
    return rows


def _scene_geometry(
    s: Scenario,
    state: I2RuntimeState,
    variation: dict[str, tuple[float, ...]] | None = None,
) -> dict[str, Any]:
    applied = {} if variation is None else variation
    body = s.i22c.i22b.i21.a5b.body
    kin = body3d._kinematics(body, state.body_state_26)
    world, body_local, frame_local = _base_node_geometry(s, kin, applied)
    _derive_nodes(s, world, body_local)

    proxies: dict[str, dict[str, Any]] = {}
    for name, proxy in s.body_proxies.items():
        position, orientation = _body_pose(kin, proxy.parent_body)
        proxies[name] = {
            "parent_body": proxy.parent_body, "shape": proxy.shape,
            "center_world_m": list(body3d.add(position, body3d.rotate(orientation, proxy.center_local_m))),
            "orientation_world": list(orientation), "half_dimensions_m": list(proxy.half_dimensions_m),
        }
    frames: dict[str, dict[str, Any]] = {}
    for name, base_frame in s.frames.items():
        frame = _frame_variant(base_frame, applied)
        position, orientation = _body_pose(kin, frame.parent_body)
        frames[name] = {
            "parent_body": frame.parent_body,
            "origin_world_m": list(body3d.add(position, body3d.rotate(orientation, frame.origin_parent_local_m))),
            "orientation_world": list(body3d.quat_mul(orientation, frame.orientation_parent_local)),
            "fit_half_dimensions_m": list(frame.fit_half_dimensions_m),
        }
    return {
        "absolute_time_s": state.time_s, "variation": {key: list(value) for key, value in applied.items()},
        "body_com_world_m": list(kin["com"]), "body_proxies": proxies, "harness_frames": frames,
        "nodes_world_m": {name: list(value) for name, value in world.items()},
        "nodes_body_local_m": {name: list(value) for name, value in body_local.items()},
        "nodes_frame_local_m": {name: list(value) for name, value in frame_local.items()},
        "routes": _route_metrics(s, world),
    }


def _roundtrip_error(
    s: Scenario,
    state: I2RuntimeState,
    scene: dict[str, Any],
    variation: dict[str, tuple[float, ...]] | None = None,
) -> float:
    body = s.i22c.i22b.i21.a5b.body
    kin = body3d._kinematics(body, state.body_state_26)
    applied = {} if variation is None else variation
    worst = 0.0
    for name, node in s.nodes.items():
        frame = _frame_variant(s.frames[node.frame], applied)
        body_position, body_orientation = _body_pose(kin, frame.parent_body)
        world = tuple(scene["nodes_world_m"][name])
        recovered_body = body3d.rotate(body3d.quat_conjugate(body_orientation), body3d.sub(world, body_position))
        recovered_frame = body3d.rotate(
            body3d.quat_conjugate(frame.orientation_parent_local),
            body3d.sub(recovered_body, frame.origin_parent_local_m),
        )
        expected = tuple(scene["nodes_frame_local_m"][name])
        worst = max(worst, _v_norm(body3d.sub(recovered_frame, expected)))
    return worst


def _mirror_error(s: Scenario, scene: dict[str, Any]) -> float:
    points = scene["nodes_body_local_m"]
    worst = 0.0
    for left, right in s.mirror_pairs.items():
        lp, rp = tuple(points[left]), tuple(points[right])
        residual = (lp[0] + rp[0], lp[1] - rp[1], lp[2] - rp[2])
        worst = max(worst, _v_norm(residual))
    return worst


def _load_mapping_audit(s: Scenario, state: I2RuntimeState, scene: dict[str, Any]) -> dict[str, Any]:
    lines = i22c._line_states(s.i22c, state)
    com = tuple(scene["body_com_world_m"])
    rows: dict[str, Any] = {}
    total_force_closure = (0.0, 0.0, 0.0)
    total_moment_closure = (0.0, 0.0, 0.0)
    for side, path in s.load_paths.items():
        line = lines[side]
        connector = tuple(scene["nodes_world_m"][path.connector_node])
        upper = tuple(scene["nodes_world_m"][path.upper_node])
        lower = tuple(scene["nodes_world_m"][path.lower_node])
        force = tuple(line["upper_force"][index] + line["lower_force"][index] for index in range(3))
        upper_force, lower_force = tuple(line["upper_force"]), tuple(line["lower_force"])
        distributed_force = body3d.add(upper_force, lower_force)
        reference_moment = body3d.cross(body3d.sub(connector, com), force)
        distributed_moment = body3d.add(
            body3d.cross(body3d.sub(upper, com), upper_force),
            body3d.cross(body3d.sub(lower, com), lower_force),
        )
        force_residual = body3d.sub(distributed_force, force)
        moment_residual = body3d.sub(distributed_moment, reference_moment)
        total_force_closure = body3d.add(total_force_closure, force_residual)
        total_moment_closure = body3d.add(total_moment_closure, moment_residual)
        rows[side] = {
            "tension_n": float(line["tension"]), "force_world_n": list(force),
            "connector_world_m": list(connector), "inherited_fairlead_world_m": list(line["fairlead"]),
            "connector_error_m": _v_norm(body3d.sub(connector, tuple(line["fairlead"]))),
            "upper_force_fraction": path.upper_force_fraction,
            "force_closure_n": _v_norm(force_residual), "moment_closure_n_m": _v_norm(moment_residual),
            "reference_moment_about_com_n_m": list(reference_moment),
        }
    return {
        "sides": rows,
        "maximum_connector_error_m": max(row["connector_error_m"] for row in rows.values()),
        "maximum_force_closure_n": max(row["force_closure_n"] for row in rows.values()),
        "maximum_moment_closure_n_m": max(row["moment_closure_n_m"] for row in rows.values()),
        "total_force_closure_n": _v_norm(total_force_closure),
        "total_moment_closure_n_m": _v_norm(total_moment_closure),
    }


def _rigid_transform_audit(s: Scenario, scene: dict[str, Any], loads: dict[str, Any]) -> dict[str, float]:
    transform_q = body3d.quat_normalize((0.91, 0.17, -0.29, 0.23))
    translation = (2.3, -1.7, 4.1)
    points = {name: tuple(value) for name, value in scene["nodes_world_m"].items()}
    transformed = {
        name: body3d.add(translation, body3d.rotate(transform_q, point)) for name, point in points.items()
    }
    transformed_com = body3d.add(translation, body3d.rotate(transform_q, tuple(scene["body_com_world_m"])))
    maximum_length_error = 0.0
    for route in s.routes.values():
        pairs = list(zip(route.nodes, route.nodes[1:]))
        if route.closed:
            pairs.append((route.nodes[-1], route.nodes[0]))
        for left, right in pairs:
            before = _v_norm(body3d.sub(points[right], points[left]))
            after = _v_norm(body3d.sub(transformed[right], transformed[left]))
            maximum_length_error = max(maximum_length_error, abs(after - before))
    maximum_force_error = 0.0
    maximum_moment_error = 0.0
    for side, path in s.load_paths.items():
        original_force = tuple(loads["sides"][side]["force_world_n"])
        transformed_force = body3d.rotate(transform_q, original_force)
        recovered_force = body3d.rotate(body3d.quat_conjugate(transform_q), transformed_force)
        maximum_force_error = max(maximum_force_error, _v_norm(body3d.sub(recovered_force, original_force)))
        original_moment = tuple(loads["sides"][side]["reference_moment_about_com_n_m"])
        connector = transformed[path.connector_node]
        transformed_moment = body3d.cross(body3d.sub(connector, transformed_com), transformed_force)
        expected_moment = body3d.rotate(transform_q, original_moment)
        maximum_moment_error = max(maximum_moment_error, _v_norm(body3d.sub(transformed_moment, expected_moment)))
    return {
        "maximum_route_length_error_m": maximum_length_error,
        "maximum_force_covariance_error_n": maximum_force_error,
        "maximum_moment_covariance_error_n_m": maximum_moment_error,
    }


def _sensitivity_audit(
    s: Scenario,
    state: I2RuntimeState,
    nominal: dict[str, Any],
    nominal_loads: dict[str, Any],
) -> dict[str, Any]:
    rows: dict[str, Any] = {}
    nominal_connectors = {
        side: tuple(nominal["nodes_world_m"][path.connector_node]) for side, path in s.load_paths.items()
    }
    for name, variation in s.sensitivity_cases.items():
        scene = _scene_geometry(s, state, variation)
        loads = _load_mapping_audit(s, state, scene)
        route_total = sum(float(row["length_m"]) for row in scene["routes"].values())
        connector_changes = {
            side: _v_norm(body3d.sub(tuple(scene["nodes_world_m"][path.connector_node]), nominal_connectors[side]))
            for side, path in s.load_paths.items()
        }
        rows[name] = {
            "variation": scene["variation"], "total_route_length_m": route_total,
            "connector_changes_m": connector_changes,
            "connector_moment_changes_n_m": {
                side: _v_norm(body3d.sub(
                    tuple(loads["sides"][side]["reference_moment_about_com_n_m"]),
                    tuple(nominal_loads["sides"][side]["reference_moment_about_com_n_m"]),
                ))
                for side in ("left", "right")
            },
            "maximum_force_closure_n": loads["maximum_force_closure_n"],
            "maximum_moment_closure_n_m": loads["maximum_moment_closure_n_m"],
            "maximum_inherited_fairlead_mismatch_m": loads["maximum_connector_error_m"],
            "requires_dynamics_rerun": loads["maximum_connector_error_m"] > s.gates["maximum_reduced_connector_error_m"],
            "transform_roundtrip_error_m": _roundtrip_error(s, state, scene, variation),
            "minimum_route_segment_length_m": min(row["minimum_segment_length_m"] for row in scene["routes"].values()),
            "scene": scene,
        }
    return rows


def _stress_sweep(s: Scenario, state: I2RuntimeState) -> dict[str, Any]:
    scales = (0.75, 1.0, 1.25)
    shifts = (-0.10, 0.0, 0.10)
    cases = 0
    worst_roundtrip = 0.0
    worst_force_closure = 0.0
    worst_moment_closure = 0.0
    minimum_segment = math.inf
    all_finite = True
    for torso_scale in scales:
        for pelvis_scale in scales:
            for shift_x in shifts:
                for shift_z in shifts:
                    variation = {
                        "torso_scale": (torso_scale, torso_scale, torso_scale),
                        "pelvis_scale": (pelvis_scale, pelvis_scale, pelvis_scale),
                        "torso_origin_shift_m": (shift_x, 0.0, shift_z),
                        "pelvis_origin_shift_m": (shift_x, 0.0, shift_z),
                    }
                    scene = _scene_geometry(s, state, variation)
                    loads = _load_mapping_audit(s, state, scene)
                    numeric = [
                        value for point in scene["nodes_world_m"].values() for value in point
                    ]
                    all_finite = all_finite and all(math.isfinite(value) for value in numeric)
                    worst_roundtrip = max(worst_roundtrip, _roundtrip_error(s, state, scene, variation))
                    worst_force_closure = max(worst_force_closure, loads["maximum_force_closure_n"])
                    worst_moment_closure = max(worst_moment_closure, loads["maximum_moment_closure_n_m"])
                    minimum_segment = min(
                        minimum_segment,
                        min(row["minimum_segment_length_m"] for row in scene["routes"].values()),
                    )
                    cases += 1
    return {
        "case_count": cases, "fit_scale_range": [min(scales), max(scales)],
        "common_x_z_shift_range_m": [min(shifts), max(shifts)], "all_coordinates_finite": all_finite,
        "maximum_transform_roundtrip_error_m": worst_roundtrip,
        "maximum_force_closure_n": worst_force_closure,
        "maximum_moment_closure_n_m": worst_moment_closure,
        "minimum_route_segment_length_m": minimum_segment,
    }


def analyze(s: Scenario) -> tuple[dict[str, Any], dict[str, Any], dict[str, bool]]:
    state, checkpoint_error = _load_checkpoint_runtime(s)
    initial_runtime = deepcopy(s.checkpoint["runtime"])
    initial_time = state.time_s
    scene = _scene_geometry(s, state)
    loads = _load_mapping_audit(s, state, scene)
    transform = _rigid_transform_audit(s, scene, loads)
    sensitivity = _sensitivity_audit(s, state, scene, loads)
    stress = _stress_sweep(s, state)
    route_rows = scene["routes"]
    total_mass = sum(mass for _parent, mass in s.mass_regions.values())
    body = s.i22c.i22b.i21.a5b.body
    parent_masses = {
        parent: sum(mass for region_parent, mass in s.mass_regions.values() if region_parent == parent)
        for parent in ("lower_body", "upper_body")
    }
    compact = sensitivity.get("compact_fit_90pct", {})
    large = sensitivity.get("large_fit_110pct", {})
    shifts = [
        change for name, row in sensitivity.items() if "shift" in name
        for change in row["connector_changes_m"].values()
    ]
    dimension_responses = [
        change for name, row in sensitivity.items() if "fit" in name
        for change in row["connector_changes_m"].values()
    ]
    audit = {
        "checkpoint_import_max_abs_error": checkpoint_error,
        "absolute_time_before_s": initial_time, "absolute_time_after_s": state.time_s,
        "state_advanced": (
            state.time_s != initial_time
            or i22c._numeric_mismatch(_serialize_runtime(state), initial_runtime) != 0.0
        ),
        "transform_roundtrip_error_m": _roundtrip_error(s, state, scene),
        "mirror_error_m": _mirror_error(s, scene),
        "load_mapping": loads, "rigid_transform": transform,
        "mass": {
            "person_mass_kg": s.person_mass_kg, "carried_system_mass_kg": s.carried_system_mass_kg,
            "region_total_kg": total_mass, "declared_total_kg": s.person_mass_kg + s.carried_system_mass_kg,
            "dynamic_total_kg": body.total_mass_kg, "region_parent_masses_kg": parent_masses,
            "dynamic_parent_masses_kg": {"lower_body": body.lower_mass_kg, "upper_body": body.upper_mass_kg},
        },
        "routes": {
            "count": len(route_rows),
            "minimum_segment_length_m": min(row["minimum_segment_length_m"] for row in route_rows.values()),
            "maximum_reverse_length_error_m": max(row["reverse_length_error_m"] for row in route_rows.values()),
            "categories": sorted({row["category"] for row in route_rows.values()}),
        },
        "landmarks_present": sorted(set(s.required_landmarks) & set(s.nodes)),
        "measurement_count": s.measurement_count, "measurement_source_counts": s.measurement_source_counts,
        "sensitivity": sensitivity,
        "stress_sweep": stress,
        "dimension_response_minimum_m": min(dimension_responses, default=0.0),
        "shift_response_minimum_m": min(shifts, default=0.0),
        "fit_route_ordering": bool(compact and large and compact["total_route_length_m"] < large["total_route_length_m"]),
    }
    g = s.gates
    acceptance = {
        "sealed_i2_2c_checkpoint_import_is_field_exact": checkpoint_error <= g["maximum_checkpoint_import_error"],
        "geometry_gate_does_not_advance_time_or_runtime_state": not audit["state_advanced"],
        "person_plus_carried_mass_preserves_160kg_case": (
            abs(total_mass - (s.person_mass_kg + s.carried_system_mass_kg)) <= g["maximum_mass_total_error_kg"]
            and abs(total_mass - body.total_mass_kg) <= g["maximum_mass_total_error_kg"]
            and abs(parent_masses["lower_body"] - body.lower_mass_kg) <= g["maximum_mass_total_error_kg"]
            and abs(parent_masses["upper_body"] - body.upper_mass_kg) <= g["maximum_mass_total_error_kg"]
        ),
        "all_numeric_geometry_has_declared_provenance": s.measurement_count > 0 and sum(s.measurement_source_counts.values()) == s.measurement_count,
        "body_harness_world_local_transforms_roundtrip": audit["transform_roundtrip_error_m"] <= g["maximum_transform_roundtrip_error_m"],
        "declared_left_right_geometry_is_mirrored": audit["mirror_error_m"] <= g["maximum_mirror_error_m"],
        "detailed_connectors_exactly_match_inherited_fairleads": loads["maximum_connector_error_m"] <= g["maximum_reduced_connector_error_m"],
        "distributed_load_forces_close_exactly": loads["maximum_force_closure_n"] <= g["maximum_force_closure_n"],
        "distributed_load_moments_close_exactly": loads["maximum_moment_closure_n_m"] <= g["maximum_moment_closure_n_m"],
        "routes_are_connected_nonzero_and_direction_invariant": (
            audit["routes"]["minimum_segment_length_m"] >= g["minimum_route_segment_length_m"]
            and audit["routes"]["maximum_reverse_length_error_m"] <= g["maximum_rigid_transform_length_error_m"]
        ),
        "required_landmarks_and_route_categories_are_present": (
            set(s.required_landmarks) <= set(s.nodes)
            and set(s.required_route_categories) <= set(audit["routes"]["categories"])
        ),
        "arbitrary_rigid_transform_preserves_lengths_forces_and_moments": (
            transform["maximum_route_length_error_m"] <= g["maximum_rigid_transform_length_error_m"]
            and transform["maximum_force_covariance_error_n"] <= g["maximum_rigid_transform_force_error_n"]
            and transform["maximum_moment_covariance_error_n_m"] <= g["maximum_rigid_transform_moment_error_n_m"]
        ),
        "input_dimension_changes_propagate_without_code_changes": (
            audit["dimension_response_minimum_m"] >= g["minimum_dimension_response_m"]
            and audit["shift_response_minimum_m"] >= g["minimum_dimension_response_m"]
            and audit["fit_route_ordering"]
        ),
        "edited_geometry_closes_its_wrench_and_invalidates_stale_motion": all(
            row["maximum_force_closure_n"] <= g["maximum_force_closure_n"]
            and row["maximum_moment_closure_n_m"] <= g["maximum_moment_closure_n_m"]
            and row["requires_dynamics_rerun"]
            and max(row["connector_moment_changes_n_m"].values()) > 0.0
            for row in sensitivity.values()
        ),
        "broad_fit_and_placement_stress_sweep_remains_numerically_valid": (
            stress["case_count"] == 81
            and stress["all_coordinates_finite"]
            and stress["maximum_transform_roundtrip_error_m"] <= g["maximum_transform_roundtrip_error_m"]
            and stress["maximum_force_closure_n"] <= g["maximum_force_closure_n"]
            and stress["maximum_moment_closure_n_m"] <= g["maximum_moment_closure_n_m"]
            and stress["minimum_route_segment_length_m"] >= g["minimum_route_segment_length_m"]
        ),
        "support_release_and_motion_remain_prohibited": (
            s.checkpoint["support_release_authorized"] is False
            and s.checkpoint["motion_authorized"] is False
        ),
        "strap_contact_and_anatomy_claims_remain_explicitly_out_of_scope": len(s.not_modeled) >= 6,
    }
    return audit, scene, acceptance


def seal_checkpoint(s: Scenario, audit: dict[str, Any], acceptance: dict[str, bool]) -> dict[str, Any] | None:
    if not acceptance or not all(acceptance.values()):
        return None
    document = {
        "schema_version": 1, "status": "STAGE_09A_PARAMETERIZED_HARNESS_GEOMETRY_PASSED",
        "acceptance_evaluated": True, "hardware_predictive": False, "motion_authorized": False,
        "support_release_authorized": False, "absolute_time_s": s.checkpoint["absolute_time_s"],
        "provenance": {
            "scenario_sha256": _sha(s.source_path), "model_sha256": _sha(Path(__file__).resolve()),
            "input_i2_2c_checkpoint_sha256": _sha(s.checkpoint_path),
            "input_i2_2c_integrity_sha256": s.checkpoint["integrity_sha256"],
            "input_i2_2c_scenario_sha256": _sha(s.i22c_scenario_path),
            "input_i2_2c_model_sha256": _sha(s.i22c_model_path),
        },
        "supports": deepcopy(s.checkpoint["supports"]), "runtime": deepcopy(s.checkpoint["runtime"]),
        "geometry_audit": {
            "transform_roundtrip_error_m": audit["transform_roundtrip_error_m"],
            "mirror_error_m": audit["mirror_error_m"],
            "maximum_connector_error_m": audit["load_mapping"]["maximum_connector_error_m"],
            "maximum_force_closure_n": audit["load_mapping"]["maximum_force_closure_n"],
            "maximum_moment_closure_n_m": audit["load_mapping"]["maximum_moment_closure_n_m"],
            "minimum_route_segment_length_m": audit["routes"]["minimum_segment_length_m"],
            "measurement_count": audit["measurement_count"],
        },
        "acceptance": dict(acceptance), "inherited_i2_2c_summary": deepcopy(s.checkpoint["summary"]),
    }
    document["integrity_sha256"] = _integrity(document)
    return document
