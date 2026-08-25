"""Stage 9B-1: explicit routed static 3D harness and bilateral load yoke.

This stage is deliberately static and non-hardware-predictive.  It replaces
the rejected virtual two-strap bridle with an inspectable rigid pelvic yoke,
eight unilateral webbing branches, routed body contact, friction-capacity
checks and exact force/moment ledgers.  The relocated cable eyes invalidate
the prior motion result, so the sealed runtime is inherited but never advanced.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import hashlib
import itertools
import json
import math
from pathlib import Path
from typing import Any

from . import integration_i2_supported_ascent_3d as i22c
from . import stage08a_multibody_3d as body3d
from . import stage09a_harness_geometry_3d as s09a
from . import stage09b0_strap_contact_benchmarks as s09b0


Vec3 = body3d.Vec3
Quat = body3d.Quat
Vec6 = tuple[float, float, float, float, float, float]


class Stage09B1Error(ValueError):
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


def _norm6(value: Vec6) -> float:
    return math.sqrt(sum(component * component for component in value))


def _add6(left: Vec6, right: Vec6) -> Vec6:
    return tuple(left[index] + right[index] for index in range(6))  # type: ignore[return-value]


def _scale6(value: Vec6, scale: float) -> Vec6:
    return tuple(scale * component for component in value)  # type: ignore[return-value]


def _wrench(point: Vec3, force: Vec3, origin: Vec3) -> Vec6:
    moment = body3d.cross(body3d.sub(point, origin), force)
    return force[0], force[1], force[2], moment[0], moment[1], moment[2]


@dataclass(frozen=True)
class Branch:
    name: str
    side: str
    eye_type: str
    body_anchor: str
    contact_proxies: tuple[str, ...]
    contact_group: str


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    stage09a_scenario_path: Path
    stage09a_model_path: Path
    stage09a_checkpoint_path: Path
    stage09b0_scenario_path: Path
    stage09b0_model_path: Path
    stage09b0_checkpoint_path: Path
    stage09a: s09a.Scenario
    stage09b0: s09b0.Scenario
    stage09a_checkpoint: dict[str, Any]
    stage09b0_checkpoint: dict[str, Any]
    sources: dict[str, dict[str, Any]]
    halfspan_m: float
    frame_center_vertical_offset_m: float
    rear_crossbar_offset_m: float
    tube_radius_m: float
    eye_offsets_local_m: dict[str, Vec3]
    branches: tuple[Branch, ...]
    axial_rigidity_n: float
    width_m: float
    thickness_m: float
    adjuster_travel_m: float
    friction_coefficient: float
    wrap_angles_rad: dict[str, float]
    contact_radii_m: dict[str, float]
    foundation_modulus_pa_per_m: float
    mesh_counts: tuple[int, ...]
    pressure_semantics: str
    fit_scales: tuple[float, ...]
    sweep_halfspans_m: tuple[float, ...]
    sweep_friction_coefficients: tuple[float, ...]
    cable_load_multipliers: tuple[float, ...]
    gates: dict[str, float]
    not_modeled: tuple[str, ...]
    measurement_count: int
    measurement_source_counts: dict[str, int]


def _measurement(
    item: Any,
    unit: str,
    sources: dict[str, dict[str, Any]],
    counts: dict[str, int],
    *,
    length: int | None = None,
) -> float | tuple[float, ...]:
    if not isinstance(item, dict) or item.get("unit") != unit:
        raise Stage09B1Error(f"measurement must use {unit!r}")
    source = str(item.get("source", ""))
    if source not in sources:
        raise Stage09B1Error(f"measurement cites unknown source {source!r}")
    value = item.get("value")
    try:
        if length is None:
            result: float | tuple[float, ...] = float(value)
        else:
            if not isinstance(value, list) or len(value) != length:
                raise Stage09B1Error(f"measurement must contain {length} values")
            result = tuple(float(component) for component in value)
    except (TypeError, ValueError) as exc:
        raise Stage09B1Error("measurement must contain finite numeric values") from exc
    values = (result,) if isinstance(result, float) else result
    if not all(math.isfinite(component) for component in values):
        raise Stage09B1Error("measurement values must be finite")
    counts[source] += 1
    return result


def _validate_checkpoint(
    checkpoint: dict[str, Any],
    *,
    status: str,
    integrity: str,
    scenario_path: Path,
    model_path: Path,
) -> None:
    if checkpoint.get("status") != status:
        raise Stage09B1Error(f"required checkpoint status is {status}")
    if checkpoint.get("acceptance_evaluated") is not True or not all(checkpoint.get("acceptance", {}).values()):
        raise Stage09B1Error("dependency acceptance is incomplete")
    if checkpoint.get("integrity_sha256") != integrity:
        raise Stage09B1Error("dependency checkpoint integrity hash mismatch")
    provenance = checkpoint.get("provenance", {})
    if provenance.get("scenario_sha256") != _sha(scenario_path):
        raise Stage09B1Error("dependency scenario provenance is stale")
    if provenance.get("model_sha256") != _sha(model_path):
        raise Stage09B1Error("dependency model provenance is stale")
    if checkpoint.get("hardware_predictive") is not False:
        raise Stage09B1Error("dependency must remain non-hardware-predictive")
    if checkpoint.get("motion_authorized") is not False or checkpoint.get("support_release_authorized") is not False:
        raise Stage09B1Error("dependency must prohibit motion and support release")


def load_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("hardware_predictive") is not False:
        raise Stage09B1Error("Stage 9B-1 requires schema 1 and hardware_predictive=false")
    if data.get("motion_authorized") is not False:
        raise Stage09B1Error("Stage 9B-1 cannot authorize body motion")
    sources = data.get("sources", {})
    if not sources or any(
        not isinstance(row, dict) or not row.get("type") or not row.get("confidence") or not row.get("reference")
        for row in sources.values()
    ):
        raise Stage09B1Error("every source needs type, confidence and reference")

    root = source.parent.parent
    dependencies = data["dependencies"]
    a_scenario_path = _resolve(root, dependencies["stage_09a_scenario"])
    a_model_path = _resolve(root, dependencies["stage_09a_model"])
    a_checkpoint_path = _resolve(root, dependencies["stage_09a_checkpoint"])
    b_scenario_path = _resolve(root, dependencies["stage_09b0_scenario"])
    b_model_path = _resolve(root, dependencies["stage_09b0_model"])
    b_checkpoint_path = _resolve(root, dependencies["stage_09b0_checkpoint"])
    parent_a = s09a.load_scenario(a_scenario_path)
    parent_b = s09b0.load_scenario(b_scenario_path)
    checkpoint_a = json.loads(a_checkpoint_path.read_text(encoding="utf-8"))
    checkpoint_b = json.loads(b_checkpoint_path.read_text(encoding="utf-8"))
    _validate_checkpoint(
        checkpoint_a, status="STAGE_09A_PARAMETERIZED_HARNESS_GEOMETRY_PASSED",
        integrity=s09a._integrity(checkpoint_a), scenario_path=a_scenario_path, model_path=a_model_path,
    )
    _validate_checkpoint(
        checkpoint_b, status="STAGE_09B0_STRAP_CONTACT_BENCHMARKS_PASSED",
        integrity=s09b0._integrity(checkpoint_b), scenario_path=b_scenario_path, model_path=b_model_path,
    )
    if checkpoint_a["runtime"] != checkpoint_b["runtime"]:
        raise Stage09B1Error("Stage 9A and 9B-0 runtime boundaries differ")

    counts = {name: 0 for name in sources}
    m = lambda item, unit: _measurement(item, unit, sources, counts)
    mv = lambda item, unit: _measurement(item, unit, sources, counts, length=3)
    topology = data["topology"]
    webbing = data["webbing"]
    contact = data["contact_and_friction"]
    offsets = {str(name): mv(row, "m") for name, row in topology["strap_eye_offsets"].items()}
    branches = tuple(
        Branch(
            name=str(name), side=str(row["side"]), eye_type=str(row["eye_type"]),
            body_anchor=str(row["body_anchor"]),
            contact_proxies=tuple(str(value) for value in row["contact_proxies"]),
            contact_group=str(row["contact_group"]),
        )
        for name, row in topology["branches"].items()
    )
    scenario = Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source,
        stage09a_scenario_path=a_scenario_path, stage09a_model_path=a_model_path,
        stage09a_checkpoint_path=a_checkpoint_path,
        stage09b0_scenario_path=b_scenario_path, stage09b0_model_path=b_model_path,
        stage09b0_checkpoint_path=b_checkpoint_path, stage09a=parent_a, stage09b0=parent_b,
        stage09a_checkpoint=checkpoint_a, stage09b0_checkpoint=checkpoint_b, sources=sources,
        halfspan_m=float(m(topology["cable_eye_lateral_halfspan"], "m")),
        frame_center_vertical_offset_m=float(m(topology["frame_center_vertical_offset"], "m")),
        rear_crossbar_offset_m=float(m(topology["rear_crossbar_offset"], "m")),
        tube_radius_m=float(m(topology["frame_tube_radius"], "m")),
        eye_offsets_local_m={name: tuple(value) for name, value in offsets.items()},  # type: ignore[arg-type]
        branches=branches,
        axial_rigidity_n=float(m(webbing["axial_rigidity"], "N")),
        width_m=float(m(webbing["width"], "m")), thickness_m=float(m(webbing["thickness"], "m")),
        adjuster_travel_m=float(m(webbing["adjuster_available_travel"], "m")),
        friction_coefficient=float(m(contact["friction_coefficient"], "ratio")),
        wrap_angles_rad={name: float(m(row, "rad")) for name, row in contact["effective_wrap_angles"].items()},
        contact_radii_m={name: float(m(row, "m")) for name, row in contact["effective_contact_radii"].items()},
        foundation_modulus_pa_per_m=float(m(contact["foundation_modulus"], "Pa_per_m")),
        mesh_counts=tuple(int(value) for value in contact["route_mesh_counts"]),
        pressure_semantics=str(contact["pressure_output_semantics"]),
        fit_scales=tuple(_measurement(data["design_sweeps"]["fit_scales"], "ratio", sources, counts, length=3)),
        sweep_halfspans_m=tuple(_measurement(data["design_sweeps"]["frame_halfspans"], "m", sources, counts, length=3)),
        sweep_friction_coefficients=tuple(
            _measurement(data["design_sweeps"]["friction_coefficients"], "ratio", sources, counts, length=3)
        ),
        cable_load_multipliers=tuple(
            _measurement(
                data["design_sweeps"]["independent_cable_load_multipliers"],
                "ratio", sources, counts, length=3,
            )
        ),
        gates={str(name): float(value) for name, value in data["development_gates"].items()},
        not_modeled=tuple(str(value) for value in data["not_modeled"]),
        measurement_count=sum(counts.values()), measurement_source_counts=counts,
    )
    numeric = (
        scenario.halfspan_m, scenario.frame_center_vertical_offset_m,
        scenario.tube_radius_m, scenario.axial_rigidity_n,
        scenario.width_m, scenario.thickness_m, scenario.adjuster_travel_m,
        scenario.friction_coefficient, scenario.foundation_modulus_pa_per_m,
        *scenario.wrap_angles_rad.values(), *scenario.contact_radii_m.values(),
        *scenario.fit_scales, *scenario.sweep_halfspans_m,
        *scenario.sweep_friction_coefficients, *scenario.cable_load_multipliers,
        *scenario.gates.values(),
    )
    if not all(math.isfinite(value) for value in numeric):
        raise Stage09B1Error("all Stage 9B-1 numeric inputs must be finite")
    positives = (
        scenario.halfspan_m, scenario.tube_radius_m, scenario.axial_rigidity_n,
        scenario.width_m, scenario.thickness_m, scenario.adjuster_travel_m,
        scenario.foundation_modulus_pa_per_m, *scenario.wrap_angles_rad.values(),
        *scenario.contact_radii_m.values(), *scenario.fit_scales, *scenario.sweep_halfspans_m,
        *scenario.sweep_friction_coefficients, *scenario.cable_load_multipliers,
    )
    if min(positives) <= 0.0 or scenario.friction_coefficient < 0.0:
        raise Stage09B1Error("positive geometry/material inputs and nonnegative friction are required")
    if tuple(sorted(set(scenario.mesh_counts))) != scenario.mesh_counts or len(scenario.mesh_counts) < 3:
        raise Stage09B1Error("route meshes must be unique and strictly increasing")
    if any(count < 8 or count % 2 for count in scenario.mesh_counts):
        raise Stage09B1Error("route meshes must be even and contain at least eight segments")
    if len(scenario.branches) != 8 or {branch.side for branch in scenario.branches} != {"left", "right"}:
        raise Stage09B1Error("the bilateral candidate requires eight left/right branches")
    if set(scenario.eye_offsets_local_m) != {"waist_front", "waist_back", "leg_front", "leg_back"}:
        raise Stage09B1Error("four explicit strap-eye types are required")
    if any(branch.eye_type not in scenario.eye_offsets_local_m for branch in scenario.branches):
        raise Stage09B1Error("branch cites an unknown frame eye")
    if any(branch.body_anchor not in parent_a.nodes for branch in scenario.branches):
        raise Stage09B1Error("branch cites an unknown Stage 9A body anchor")
    if any(branch.contact_group not in scenario.wrap_angles_rad or branch.contact_group not in scenario.contact_radii_m for branch in scenario.branches):
        raise Stage09B1Error("branch cites an unknown contact group")
    if "no_injury" not in scenario.pressure_semantics:
        raise Stage09B1Error("pressure semantics must explicitly prohibit an injury criterion")
    return scenario


def _linear_solve(matrix: list[list[float]], vector: list[float], *, tolerance: float = 1e-11) -> list[float] | None:
    size = len(vector)
    if size == 0 or len(matrix) != size or any(len(row) != size for row in matrix):
        raise Stage09B1Error("linear system dimensions are inconsistent")
    augmented = [list(matrix[row]) + [vector[row]] for row in range(size)]
    for column in range(size):
        pivot = max(range(column, size), key=lambda row: abs(augmented[row][column]))
        if abs(augmented[pivot][column]) <= tolerance:
            return None
        augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
        scale = augmented[column][column]
        augmented[column] = [value / scale for value in augmented[column]]
        for row in range(size):
            if row == column:
                continue
            factor = augmented[row][column]
            if factor != 0.0:
                augmented[row] = [
                    augmented[row][index] - factor * augmented[column][index]
                    for index in range(size + 1)
                ]
    return [augmented[row][size] for row in range(size)]


def minimum_energy_nonnegative_wrench_solution(
    columns: tuple[Vec6, ...],
    stiffnesses_n_per_m: tuple[float, ...],
    target: Vec6,
) -> dict[str, Any]:
    """Solve min(sum(T_i^2/k_i)) subject to A*T=target and T>=0.

    Every possible active set is checked.  With eight branches this is small,
    deterministic and avoids a hidden optimizer dependency.
    """
    if not columns or len(columns) != len(stiffnesses_n_per_m):
        raise Stage09B1Error("wrench columns and stiffnesses must be nonempty and equal length")
    if any(len(column) != 6 for column in columns) or min(stiffnesses_n_per_m) <= 0.0:
        raise Stage09B1Error("wrench columns must be 6D and stiffnesses positive")
    best: tuple[float, list[float], float, int] | None = None
    branch_count = len(columns)
    for mask in range(1, 1 << branch_count):
        active = [index for index in range(branch_count) if mask & (1 << index)]
        if len(active) < 6:
            continue
        gram = [
            [
                sum(stiffnesses_n_per_m[index] * columns[index][row] * columns[index][column] for index in active)
                for column in range(6)
            ]
            for row in range(6)
        ]
        multiplier = _linear_solve(gram, list(target))
        if multiplier is None:
            continue
        tensions = [0.0] * branch_count
        for index in active:
            tensions[index] = stiffnesses_n_per_m[index] * sum(
                columns[index][component] * multiplier[component] for component in range(6)
            )
        if min(tensions[index] for index in active) < -1e-8:
            continue
        tensions = [max(0.0, value) for value in tensions]
        reconstructed = tuple(
            sum(columns[index][component] * tensions[index] for index in range(branch_count))
            for component in range(6)
        )
        residual = _norm6(tuple(reconstructed[index] - target[index] for index in range(6)))  # type: ignore[arg-type]
        objective = sum(
            tensions[index] * tensions[index] / stiffnesses_n_per_m[index]
            for index in range(branch_count)
        )
        candidate = (objective, tensions, residual, mask)
        if best is None or candidate[0] < best[0]:
            best = candidate
    if best is None:
        raise Stage09B1Error("no nonnegative branch-tension solution closes the 6D yoke wrench")
    return {
        "tensions_n": best[1], "residual_6d_norm": best[2],
        "strain_energy_twice_j": best[0], "active_mask": best[3],
        "active_branches": [value > 1e-9 for value in best[1]],
    }


def _local_to_world(center: Vec3, orientation: Quat, local: Vec3) -> Vec3:
    return body3d.add(center, body3d.rotate(orientation, local))


def _frame_geometry(
    s: Scenario,
    scene: dict[str, Any],
    *,
    halfspan_m: float | None = None,
    vertical_shift_m: float = 0.0,
    fit_scale: float = 1.0,
    depth_scale: float = 1.0,
) -> dict[str, Any]:
    halfspan = s.halfspan_m if halfspan_m is None else halfspan_m
    left_old = tuple(scene["nodes_world_m"]["left_connector"])
    right_old = tuple(scene["nodes_world_m"]["right_connector"])
    center = body3d.scale(body3d.add(left_old, right_old), 0.5)
    total_vertical_offset = s.frame_center_vertical_offset_m + vertical_shift_m
    center = body3d.add(
        center,
        body3d.rotate(
            tuple(scene["harness_frames"]["pelvis_harness"]["orientation_world"]),
            (0.0, total_vertical_offset, 0.0),
        ),
    )
    orientation = tuple(scene["harness_frames"]["pelvis_harness"]["orientation_world"])
    cable_eyes: dict[str, Vec3] = {}
    strap_eyes: dict[str, Vec3] = {}
    for side, sign in (("left", -1.0), ("right", 1.0)):
        cable_eyes[side] = _local_to_world(center, orientation, (sign * halfspan, 0.0, 0.0))
        for eye_type, template in s.eye_offsets_local_m.items():
            local = (
                sign * abs(template[0]) * halfspan / s.halfspan_m,
                template[1] * fit_scale,
                template[2] * fit_scale * depth_scale,
            )
            strap_eyes[f"{side}_{eye_type}"] = _local_to_world(center, orientation, local)
    rear = {
        side: _local_to_world(
            center,
            orientation,
            (sign * halfspan, 0.0, s.rear_crossbar_offset_m * fit_scale * depth_scale),
        )
        for side, sign in (("left", -1.0), ("right", 1.0))
    }
    members: list[dict[str, Any]] = []
    for side in ("left", "right"):
        wf, wb = strap_eyes[f"{side}_waist_front"], strap_eyes[f"{side}_waist_back"]
        lf, lb = strap_eyes[f"{side}_leg_front"], strap_eyes[f"{side}_leg_back"]
        eye, rear_node = cable_eyes[side], rear[side]
        for name, start, end in (
            (f"{side}_upper_depth", wf, wb), (f"{side}_lower_depth", lf, lb),
            (f"{side}_front_vertical", wf, lf), (f"{side}_rear_vertical", wb, lb),
            (f"{side}_eye_to_front", eye, wf), (f"{side}_eye_to_back", eye, wb),
            (f"{side}_rear_link", rear_node, wb),
        ):
            members.append({"name": name, "start_world_m": start, "end_world_m": end})
    members.append({"name": "rear_crossbar", "start_world_m": rear["left"], "end_world_m": rear["right"]})
    return {
        "center_world_m": center, "orientation_world": orientation,
        "cable_eyes_world_m": cable_eyes, "strap_eyes_world_m": strap_eyes,
        "rear_nodes_world_m": rear, "members": members,
        "inherited_connectors_world_m": {"left": left_old, "right": right_old},
        "halfspan_m": halfspan, "vertical_shift_m": vertical_shift_m,
        "fit_scale": fit_scale, "depth_scale": depth_scale,
    }


def _proxy_signed_distance(point: Vec3, proxy: dict[str, Any]) -> float:
    center = tuple(proxy["center_world_m"])
    orientation = tuple(proxy["orientation_world"])
    half = tuple(proxy["half_dimensions_m"])
    local = body3d.rotate(body3d.quat_conjugate(orientation), body3d.sub(point, center))
    shape = proxy["shape"]
    if shape == "box":
        outside = tuple(max(abs(local[index]) - half[index], 0.0) for index in range(3))
        outside_norm = body3d.norm(outside)
        if outside_norm > 0.0:
            return outside_norm
        return -min(half[index] - abs(local[index]) for index in range(3))
    if shape == "capsule_proxy":
        radius = max(half[0], half[2])
        shaft = max(0.0, half[1] - radius)
        axial = max(abs(local[1]) - shaft, 0.0)
        return math.sqrt(local[0] * local[0] + axial * axial + local[2] * local[2]) - radius
    scaled = sum((local[index] / half[index]) ** 2 for index in range(3))
    return (math.sqrt(scaled) - 1.0) * min(half)


def _project_to_proxy_surface(point: Vec3, proxy: dict[str, Any]) -> Vec3:
    center = tuple(proxy["center_world_m"])
    orientation = tuple(proxy["orientation_world"])
    half = tuple(proxy["half_dimensions_m"])
    local = list(body3d.rotate(body3d.quat_conjugate(orientation), body3d.sub(point, center)))
    shape = proxy["shape"]
    if shape == "box":
        margins = [half[index] - abs(local[index]) for index in range(3)]
        axis = min(range(3), key=lambda index: margins[index])
        sign = -1.0 if local[axis] < 0.0 else 1.0
        local[axis] = sign * half[axis]
    elif shape == "capsule_proxy":
        radius = max(half[0], half[2])
        shaft = max(0.0, half[1] - radius)
        cap_y = max(-shaft, min(shaft, local[1]))
        radial = (local[0], local[1] - cap_y, local[2])
        radial_norm = body3d.norm(radial)
        if radial_norm <= 1e-15:
            radial = (radius, 0.0, 0.0)
        else:
            radial = body3d.scale(radial, radius / radial_norm)
        local = [radial[0], cap_y + radial[1], radial[2]]
    else:
        scaled = math.sqrt(sum((local[index] / half[index]) ** 2 for index in range(3)))
        if scaled <= 1e-15:
            local = [half[0], 0.0, 0.0]
        else:
            local = [component / scaled for component in local]
    return body3d.add(center, body3d.rotate(orientation, tuple(local)))


def _clearance_audit(s: Scenario, scene: dict[str, Any], geometry: dict[str, Any]) -> dict[str, float]:
    proxies = scene["body_proxies"]
    inherited_connector_clearance = min(
        _proxy_signed_distance(point, proxy)
        for point in geometry["inherited_connectors_world_m"].values()
        for proxy in proxies.values()
    )
    eye_clearance = min(
        _proxy_signed_distance(point, proxy)
        for point in geometry["cable_eyes_world_m"].values()
        for proxy in proxies.values()
    )
    member_clearance = math.inf
    for member in geometry["members"]:
        start, end = member["start_world_m"], member["end_world_m"]
        for index in range(65):
            point = body3d.add(start, body3d.scale(body3d.sub(end, start), index / 64.0))
            member_clearance = min(
                member_clearance,
                min(_proxy_signed_distance(point, proxy) for proxy in proxies.values()) - s.tube_radius_m,
            )
    relocations = [
        body3d.norm(body3d.sub(geometry["cable_eyes_world_m"][side], geometry["inherited_connectors_world_m"][side]))
        for side in ("left", "right")
    ]
    return {
        "minimum_inherited_connector_body_clearance_m": inherited_connector_clearance,
        "minimum_cable_eye_body_clearance_m": eye_clearance,
        "minimum_frame_member_body_clearance_m": member_clearance,
        "minimum_connector_relocation_m": min(relocations),
        "maximum_connector_relocation_m": max(relocations),
    }


def _cable_wrench(
    geometry: dict[str, Any],
    line_states: dict[str, dict[str, Any]],
) -> tuple[Vec6, dict[str, Any]]:
    center = geometry["center_world_m"]
    total: Vec6 = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    rows: dict[str, Any] = {}
    for side in ("left", "right"):
        eye = geometry["cable_eyes_world_m"][side]
        attachment = tuple(line_states[side]["attachment"])
        direction = body3d.unit(body3d.sub(attachment, eye))
        tension = float(line_states[side]["tension"])
        force = body3d.scale(direction, tension)
        wrench = _wrench(eye, force, center)
        total = _add6(total, wrench)
        rows[side] = {
            "eye_world_m": list(eye), "attachment_world_m": list(attachment),
            "direction_world": list(direction), "inherited_tension_n": tension,
            "force_world_n": list(force), "wrench_about_frame_center": list(wrench),
        }
    return total, rows


def _solve_frame(
    s: Scenario,
    scene: dict[str, Any],
    geometry: dict[str, Any],
    line_states: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    center = geometry["center_world_m"]
    cable_total, cable_rows = _cable_wrench(geometry, line_states)
    columns: list[Vec6] = []
    stiffnesses: list[float] = []
    branch_rows: list[dict[str, Any]] = []
    for branch in s.branches:
        eye = geometry["strap_eyes_world_m"][f"{branch.side}_{branch.eye_type}"]
        anchor = tuple(scene["nodes_world_m"][branch.body_anchor])
        span = body3d.sub(anchor, eye)
        length = body3d.norm(span)
        if length <= 1e-6:
            raise Stage09B1Error("branch span is too short")
        direction = body3d.scale(span, 1.0 / length)
        column = _wrench(eye, direction, center)
        stiffness = s.axial_rigidity_n / length
        columns.append(column)
        stiffnesses.append(stiffness)
        branch_rows.append({
            "name": branch.name, "side": branch.side, "eye_type": branch.eye_type,
            "body_anchor": branch.body_anchor, "contact_group": branch.contact_group,
            "contact_proxies": list(branch.contact_proxies), "eye_world_m": list(eye),
            "anchor_world_m": list(anchor), "straight_span_m": length,
            "direction_from_frame": list(direction), "wrench_per_newton": list(column),
            "linear_stiffness_n_per_m": stiffness,
        })
    target = _scale6(cable_total, -1.0)
    solution = minimum_energy_nonnegative_wrench_solution(tuple(columns), tuple(stiffnesses), target)
    branch_total: Vec6 = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    for row, tension, column in zip(branch_rows, solution["tensions_n"], columns, strict=True):
        row["tension_n"] = tension
        row["force_on_frame_n"] = list(body3d.scale(tuple(row["direction_from_frame"]), tension))
        row["wrench_on_frame"] = list(_scale6(column, tension))
        rest_length = row["straight_span_m"] / (1.0 + tension / s.axial_rigidity_n)
        row["sized_reference_length_m"] = rest_length
        row["required_take_up_m"] = row["straight_span_m"] - rest_length
        row["elastic_extension_m"] = tension * rest_length / s.axial_rigidity_n
        branch_total = _add6(branch_total, _scale6(column, tension))
    residual = _add6(cable_total, branch_total)
    return {
        "cable_wrench_about_frame_center": list(cable_total), "cables": cable_rows,
        "branches": {row["name"]: row for row in branch_rows},
        "branch_wrench_about_frame_center": list(branch_total),
        "residual_wrench": list(residual),
        "force_residual_n": body3d.norm(tuple(residual[:3])),
        "moment_residual_n_m": body3d.norm(tuple(residual[3:])),
        "solver": solution,
    }


def _correct_contact_point(
    point: Vec3,
    allowed: tuple[str, ...],
    proxies: dict[str, dict[str, Any]],
) -> tuple[Vec3, float]:
    corrected = point
    total_correction = 0.0
    for _ in range(24):
        penetrating = [
            (name, _proxy_signed_distance(corrected, proxies[name]))
            for name in allowed if _proxy_signed_distance(corrected, proxies[name]) < -1e-12
        ]
        if not penetrating:
            break
        name, _distance = min(penetrating, key=lambda row: row[1])
        updated = _project_to_proxy_surface(corrected, proxies[name])
        total_correction += body3d.norm(body3d.sub(updated, corrected))
        corrected = updated
    return corrected, total_correction


def _insert_box_edge_points(
    points: list[Vec3],
    allowed: tuple[str, ...],
    proxies: dict[str, dict[str, Any]],
) -> tuple[list[Vec3], float]:
    """Insert the shared edge when adjacent samples lie on different faces of one box proxy."""
    refined: list[Vec3] = [points[0]]
    for start, end in zip(points, points[1:]):
        candidates: list[Vec3] = []
        for name in allowed:
            proxy = proxies[name]
            if proxy["shape"] != "box":
                continue
            center = tuple(proxy["center_world_m"])
            orientation = tuple(proxy["orientation_world"])
            inverse = body3d.quat_conjugate(orientation)
            half = tuple(proxy["half_dimensions_m"])
            local_start = body3d.rotate(inverse, body3d.sub(start, center))
            local_end = body3d.rotate(inverse, body3d.sub(end, center))
            start_faces = [axis for axis in range(3) if abs(abs(local_start[axis]) - half[axis]) <= 1e-8]
            end_faces = [axis for axis in range(3) if abs(abs(local_end[axis]) - half[axis]) <= 1e-8]
            if not start_faces or not end_faces or start_faces[0] == end_faces[0]:
                continue
            axis_start, axis_end = start_faces[0], end_faces[0]
            remaining = ({0, 1, 2} - {axis_start, axis_end}).pop()
            start_sign = -1.0 if local_start[axis_start] < 0.0 else 1.0
            end_sign = -1.0 if local_end[axis_end] < 0.0 else 1.0
            distance_on_start_face = abs(end_sign * half[axis_end] - local_start[axis_end])
            distance_on_end_face = abs(start_sign * half[axis_start] - local_end[axis_start])
            denominator = distance_on_start_face + distance_on_end_face
            fraction = 0.5 if denominator <= 1e-15 else distance_on_start_face / denominator
            local_corner = list(local_start)
            local_corner[axis_start] = start_sign * half[axis_start]
            local_corner[axis_end] = end_sign * half[axis_end]
            local_corner[remaining] = (
                local_start[remaining] + fraction * (local_end[remaining] - local_start[remaining])
            )
            corner = body3d.add(center, body3d.rotate(orientation, tuple(local_corner)))
            corrected, _correction = _correct_contact_point(corner, allowed, proxies)
            if min(body3d.norm(body3d.sub(corrected, start)), body3d.norm(body3d.sub(corrected, end))) > 1e-10:
                candidates.append(corrected)
        for candidate in sorted(candidates, key=lambda point: body3d.norm(body3d.sub(point, start))):
            if body3d.norm(body3d.sub(candidate, refined[-1])) > 1e-10:
                refined.append(candidate)
        refined.append(end)
    return refined, 0.0


def _route_branch(
    s: Scenario,
    scene: dict[str, Any],
    row: dict[str, Any],
    mesh_count: int,
    body_com: Vec3,
) -> dict[str, Any]:
    eye = tuple(row["eye_world_m"])
    anchor = tuple(row["anchor_world_m"])
    allowed = tuple(row["contact_proxies"])
    proxies = scene["body_proxies"]
    raw_points = [
        body3d.add(eye, body3d.scale(body3d.sub(anchor, eye), index / mesh_count))
        for index in range(mesh_count + 1)
    ]
    points: list[Vec3] = [eye]
    maximum_correction = 0.0
    raw_allowed_penetration = 0.0
    for point in raw_points[1:]:
        for name in allowed:
            raw_allowed_penetration = max(raw_allowed_penetration, max(0.0, -_proxy_signed_distance(point, proxies[name])))
        corrected, correction = _correct_contact_point(point, allowed, proxies)
        maximum_correction = max(maximum_correction, correction)
        points.append(corrected)
    points, refinement_projection = _insert_box_edge_points(points, allowed, proxies)
    maximum_correction = max(maximum_correction, refinement_projection)
    maximum_corrected_penetration = max(
        (max(0.0, -_proxy_signed_distance(point, proxies[name])) for point in points[1:] for name in allowed),
        default=0.0,
    )
    segment_audit_points = list(points)
    for start, end in zip(points, points[1:]):
        for fraction in (0.25, 0.5, 0.75):
            segment_audit_points.append(body3d.add(start, body3d.scale(body3d.sub(end, start), fraction)))
    disallowed = set(proxies) - set(allowed)
    maximum_unmodeled_penetration = max(
        (
            max(0.0, -_proxy_signed_distance(point, proxies[name]))
            for point in segment_audit_points for name in disallowed
        ),
        default=0.0,
    )
    maximum_declared_chord_penetration = max(
        (
            max(0.0, -_proxy_signed_distance(point, proxies[name]))
            for point in segment_audit_points for name in allowed
        ),
        default=0.0,
    )
    segments = [body3d.sub(points[index + 1], points[index]) for index in range(len(points) - 1)]
    lengths = [body3d.norm(segment) for segment in segments]
    if min(lengths) <= 1e-10:
        raise Stage09B1Error("contact projection produced a zero-length route segment")
    units = [body3d.scale(segment, 1.0 / length) for segment, length in zip(segments, lengths, strict=True)]
    tension = float(row["tension_n"])
    frame_force = body3d.scale(units[0], tension)
    body_forces: list[tuple[Vec3, Vec3]] = []
    contact_resultant_sum = 0.0
    for index in range(1, len(points) - 1):
        force = body3d.add(body3d.scale(units[index - 1], -tension), body3d.scale(units[index], tension))
        body_forces.append((points[index], force))
        contact_resultant_sum += body3d.norm(force)
    terminal_force = body3d.scale(units[-1], -tension)
    body_forces.append((points[-1], terminal_force))
    body_total = (0.0, 0.0, 0.0)
    body_moment = (0.0, 0.0, 0.0)
    for point, force in body_forces:
        body_total = body3d.add(body_total, force)
        body_moment = body3d.add(body_moment, body3d.cross(body3d.sub(point, body_com), force))
    frame_moment = body3d.cross(body3d.sub(eye, body_com), frame_force)
    route_force_closure = body3d.norm(body3d.add(frame_force, body_total))
    route_moment_closure = body3d.norm(body3d.add(frame_moment, body_moment))
    radius = s.contact_radii_m[row["contact_group"]]
    pressure = tension / (radius * s.width_m)
    penetration = pressure / s.foundation_modulus_pa_per_m
    return {
        "mesh_count": mesh_count, "refined_segment_count": len(segments),
        "box_edge_points_added": len(points) - (mesh_count + 1),
        "points_world_m": [list(point) for point in points],
        "route_length_m": sum(lengths), "minimum_segment_length_m": min(lengths),
        "maximum_raw_declared_contact_penetration_m": raw_allowed_penetration,
        "maximum_contact_projection_m": maximum_correction,
        "maximum_corrected_contact_penetration_m": maximum_corrected_penetration,
        "maximum_declared_polyline_chord_penetration_m": maximum_declared_chord_penetration,
        "maximum_unmodeled_penetration_m": maximum_unmodeled_penetration,
        "frame_force_world_n": list(frame_force), "body_force_world_n": list(body_total),
        "body_moment_about_com_n_m": list(body_moment),
        "route_force_closure_n": route_force_closure,
        "route_moment_closure_n_m": route_moment_closure,
        "summed_contact_turning_reaction_n": contact_resultant_sum,
        "descriptive_pressure_pa": pressure,
        "descriptive_foundation_penetration_m": penetration,
    }


def _route_network(
    s: Scenario,
    scene: dict[str, Any],
    frame: dict[str, Any],
) -> dict[str, Any]:
    body_com = tuple(scene["body_com_world_m"])
    meshes: dict[str, dict[str, Any]] = {}
    for mesh_count in s.mesh_counts:
        meshes[str(mesh_count)] = {
            name: _route_branch(s, scene, row, mesh_count, body_com)
            for name, row in frame["branches"].items()
        }
    finest = meshes[str(s.mesh_counts[-1])]
    previous = meshes[str(s.mesh_counts[-2])]
    length_difference = max(
        abs(finest[name]["route_length_m"] - previous[name]["route_length_m"])
        for name in finest
    )
    body_force = (0.0, 0.0, 0.0)
    body_moment = (0.0, 0.0, 0.0)
    for row in finest.values():
        body_force = body3d.add(body_force, tuple(row["body_force_world_n"]))
        body_moment = body3d.add(body_moment, tuple(row["body_moment_about_com_n_m"]))
    cable_force = tuple(frame["cable_wrench_about_frame_center"][:3])
    frame_center = tuple(frame["cables"]["left"]["eye_world_m"])
    del frame_center
    cable_moment_about_com = (0.0, 0.0, 0.0)
    for row in frame["cables"].values():
        cable_moment_about_com = body3d.add(
            cable_moment_about_com,
            body3d.cross(
                body3d.sub(tuple(row["eye_world_m"]), body_com),
                tuple(row["force_world_n"]),
            ),
        )
    return {
        "meshes": meshes, "finest_mesh_count": s.mesh_counts[-1],
        "maximum_last_refinement_route_length_difference_m": length_difference,
        "maximum_unmodeled_penetration_m": max(row["maximum_unmodeled_penetration_m"] for row in finest.values()),
        "maximum_corrected_contact_penetration_m": max(row["maximum_corrected_contact_penetration_m"] for row in finest.values()),
        "maximum_declared_polyline_chord_penetration_m": max(
            row["maximum_declared_polyline_chord_penetration_m"] for row in finest.values()
        ),
        "maximum_raw_declared_contact_penetration_m": max(row["maximum_raw_declared_contact_penetration_m"] for row in finest.values()),
        "maximum_contact_projection_m": max(row["maximum_contact_projection_m"] for row in finest.values()),
        "maximum_route_force_closure_n": max(row["route_force_closure_n"] for row in finest.values()),
        "maximum_route_moment_closure_n_m": max(row["route_moment_closure_n_m"] for row in finest.values()),
        "body_force_world_n": list(body_force), "cable_force_world_n": list(cable_force),
        "body_force_closure_n": body3d.norm(body3d.sub(body_force, cable_force)),
        "body_moment_about_com_n_m": list(body_moment),
        "cable_moment_about_com_n_m": list(cable_moment_about_com),
        "body_moment_closure_n_m": body3d.norm(body3d.sub(body_moment, cable_moment_about_com)),
    }


def _friction_audit(
    s: Scenario,
    frame: dict[str, Any],
    *,
    friction_coefficient: float | None = None,
) -> dict[str, Any]:
    coefficient = s.friction_coefficient if friction_coefficient is None else friction_coefficient
    rows: dict[str, Any] = {}
    for side in ("left", "right"):
        for group in ("waist", "leg"):
            front = frame["branches"][f"{side}_{group}_front"]["tension_n"]
            back = frame["branches"][f"{side}_{group}_back"]["tension_n"]
            high, low = max(front, back), min(front, back)
            demanded_ratio = high / max(low, 1e-30)
            capacity_ratio = math.exp(coefficient * s.wrap_angles_rad[group])
            rows[f"{side}_{group}"] = {
                "front_tension_n": front, "back_tension_n": back,
                "demanded_ratio": demanded_ratio, "capacity_ratio": capacity_ratio,
                "capacity_margin_ratio": capacity_ratio / demanded_ratio,
                "state": "STICK" if demanded_ratio <= capacity_ratio else "SLIP",
            }
    return {
        "friction_coefficient": coefficient,
        "groups": rows,
        "minimum_capacity_margin_ratio": min(row["capacity_margin_ratio"] for row in rows.values()),
        "all_stick": all(row["state"] == "STICK" for row in rows.values()),
    }


def _mirror_tension_error(frame: dict[str, Any]) -> float:
    return max(
        abs(frame["branches"][f"left_{eye_type}"]["tension_n"] - frame["branches"][f"right_{eye_type}"]["tension_n"])
        for eye_type in ("waist_front", "waist_back", "leg_front", "leg_back")
    )


def _rigid_transform_audit(frame: dict[str, Any], geometry: dict[str, Any]) -> dict[str, float]:
    rotation = body3d.quat_normalize((0.89, 0.19, -0.31, 0.24))
    translation = (1.7, -2.1, 3.4)
    center = tuple(geometry["center_world_m"])
    transformed_center = body3d.add(translation, body3d.rotate(rotation, center))
    original_force = (0.0, 0.0, 0.0)
    original_moment = (0.0, 0.0, 0.0)
    transformed_force = (0.0, 0.0, 0.0)
    transformed_moment = (0.0, 0.0, 0.0)
    load_rows = list(frame["cables"].values()) + list(frame["branches"].values())
    for row in load_rows:
        point = tuple(row.get("eye_world_m", row.get("eye_world_m")))
        force = tuple(row.get("force_world_n", row.get("force_on_frame_n")))
        original_force = body3d.add(original_force, force)
        original_moment = body3d.add(original_moment, body3d.cross(body3d.sub(point, center), force))
        moved_point = body3d.add(translation, body3d.rotate(rotation, point))
        moved_force = body3d.rotate(rotation, force)
        transformed_force = body3d.add(transformed_force, moved_force)
        transformed_moment = body3d.add(
            transformed_moment,
            body3d.cross(body3d.sub(moved_point, transformed_center), moved_force),
        )
    expected_force = body3d.rotate(rotation, original_force)
    expected_moment = body3d.rotate(rotation, original_moment)
    return {
        "force_covariance_error_n": body3d.norm(body3d.sub(transformed_force, expected_force)),
        "moment_covariance_error_n_m": body3d.norm(body3d.sub(transformed_moment, expected_moment)),
        "transformed_force_residual_n": body3d.norm(transformed_force),
        "transformed_moment_residual_n_m": body3d.norm(transformed_moment),
    }


def _stress_sweep(
    s: Scenario,
    state: s09a.I2RuntimeState,
    line_states: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for fit_scale, halfspan, friction_coefficient in itertools.product(
        s.fit_scales, s.sweep_halfspans_m, s.sweep_friction_coefficients
    ):
        variation = {
            "torso_scale": (fit_scale, fit_scale, fit_scale),
            "pelvis_scale": (fit_scale, fit_scale, fit_scale),
        }
        scene = s09a._scene_geometry(s.stage09a, state, variation)
        geometry = _frame_geometry(s, scene, halfspan_m=halfspan, fit_scale=fit_scale)
        clearance = _clearance_audit(s, scene, geometry)
        try:
            frame = _solve_frame(s, scene, geometry, line_states)
            friction = _friction_audit(s, frame, friction_coefficient=friction_coefficient)
            tensions = [row["tension_n"] for row in frame["branches"].values()]
            feasible = (
                frame["force_residual_n"] <= s.gates["maximum_frame_force_residual_n"]
                and frame["moment_residual_n_m"] <= s.gates["maximum_frame_moment_residual_n_m"]
                and min(tensions) >= s.gates["minimum_branch_tension_n"]
                and max(tensions) <= s.gates["maximum_numerical_branch_tension_n"]
                and clearance["minimum_cable_eye_body_clearance_m"] >= s.gates["minimum_cable_eye_body_clearance_m"]
                and clearance["minimum_frame_member_body_clearance_m"] >= s.gates["minimum_frame_member_body_clearance_m"]
                and friction["all_stick"]
                and friction["minimum_capacity_margin_ratio"] >= s.gates["minimum_friction_capacity_ratio_margin"]
            )
            rows.append({
                "fit_scale": fit_scale, "halfspan_m": halfspan,
                "friction_coefficient": friction_coefficient,
                "feasible": feasible, "minimum_tension_n": min(tensions), "maximum_tension_n": max(tensions),
                "minimum_friction_capacity_margin_ratio": friction["minimum_capacity_margin_ratio"],
                "force_residual_n": frame["force_residual_n"], "moment_residual_n_m": frame["moment_residual_n_m"],
                **clearance,
            })
        except Stage09B1Error as exc:
            rows.append({
                "fit_scale": fit_scale, "halfspan_m": halfspan,
                "friction_coefficient": friction_coefficient,
                "feasible": False, "error": str(exc), **clearance,
            })
    feasible_rows = [row for row in rows if row["feasible"]]
    return {
        "case_count": len(rows), "feasible_case_count": len(feasible_rows), "all_feasible": len(feasible_rows) == len(rows),
        "maximum_tension_n": max((row["maximum_tension_n"] for row in feasible_rows), default=math.inf),
        "minimum_tension_n": min((row["minimum_tension_n"] for row in feasible_rows), default=-math.inf),
        "minimum_cable_eye_clearance_m": min(row["minimum_cable_eye_body_clearance_m"] for row in rows),
        "minimum_frame_clearance_m": min(row["minimum_frame_member_body_clearance_m"] for row in rows),
        "minimum_friction_capacity_margin_ratio": min(
            (row["minimum_friction_capacity_margin_ratio"] for row in feasible_rows),
            default=-math.inf,
        ),
        "rows": rows,
    }


def _load_imbalance_sweep(
    s: Scenario,
    scene: dict[str, Any],
    geometry: dict[str, Any],
    line_states: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for left_multiplier, right_multiplier in itertools.product(
        s.cable_load_multipliers, s.cable_load_multipliers
    ):
        changed = deepcopy(line_states)
        changed["left"]["tension"] *= left_multiplier
        changed["right"]["tension"] *= right_multiplier
        try:
            frame = _solve_frame(s, scene, geometry, changed)
            friction = _friction_audit(s, frame)
            tensions = [row["tension_n"] for row in frame["branches"].values()]
            feasible = (
                frame["force_residual_n"] <= s.gates["maximum_frame_force_residual_n"]
                and frame["moment_residual_n_m"] <= s.gates["maximum_frame_moment_residual_n_m"]
                and min(tensions) >= s.gates["minimum_branch_tension_n"]
                and max(tensions) <= s.gates["maximum_numerical_branch_tension_n"]
                and friction["all_stick"]
                and friction["minimum_capacity_margin_ratio"] >= s.gates["minimum_friction_capacity_ratio_margin"]
            )
            rows.append({
                "left_cable_load_multiplier": left_multiplier,
                "right_cable_load_multiplier": right_multiplier,
                "left_cable_tension_n": changed["left"]["tension"],
                "right_cable_tension_n": changed["right"]["tension"],
                "feasible": feasible,
                "minimum_branch_tension_n": min(tensions),
                "maximum_branch_tension_n": max(tensions),
                "minimum_friction_capacity_margin_ratio": friction["minimum_capacity_margin_ratio"],
                "force_residual_n": frame["force_residual_n"],
                "moment_residual_n_m": frame["moment_residual_n_m"],
            })
        except Stage09B1Error as exc:
            rows.append({
                "left_cable_load_multiplier": left_multiplier,
                "right_cable_load_multiplier": right_multiplier,
                "feasible": False,
                "error": str(exc),
            })
    feasible_rows = [row for row in rows if row["feasible"]]
    return {
        "case_count": len(rows),
        "feasible_case_count": len(feasible_rows),
        "all_feasible": len(feasible_rows) == len(rows),
        "minimum_branch_tension_n": min((row["minimum_branch_tension_n"] for row in feasible_rows), default=-math.inf),
        "maximum_branch_tension_n": max((row["maximum_branch_tension_n"] for row in feasible_rows), default=math.inf),
        "minimum_friction_capacity_margin_ratio": min(
            (row["minimum_friction_capacity_margin_ratio"] for row in feasible_rows), default=-math.inf
        ),
        "rows": rows,
    }


def analyze(s: Scenario) -> tuple[dict[str, Any], dict[str, bool]]:
    runtime_before = deepcopy(s.stage09b0_checkpoint["runtime"])
    audit_a, scene, acceptance_a = s09a.analyze(s.stage09a)
    state, checkpoint_error_a = s09a._load_checkpoint_runtime(s.stage09a)
    line_states = i22c._line_states(s.stage09a.i22c, state)
    runtime_mismatch_ab = i22c._numeric_mismatch(s.stage09a_checkpoint["runtime"], s.stage09b0_checkpoint["runtime"])
    geometry = _frame_geometry(s, scene)
    clearance = _clearance_audit(s, scene, geometry)
    frame = _solve_frame(s, scene, geometry, line_states)
    route_network = _route_network(s, scene, frame)
    friction = _friction_audit(s, frame)
    rigid_transform = _rigid_transform_audit(frame, geometry)
    stress = _stress_sweep(s, state, line_states)
    load_imbalance = _load_imbalance_sweep(s, scene, geometry, line_states)
    tensions = [row["tension_n"] for row in frame["branches"].values()]
    takeups = [row["required_take_up_m"] for row in frame["branches"].values()]
    rest_lengths = [row["sized_reference_length_m"] for row in frame["branches"].values()]
    runtime_after = deepcopy(s.stage09b0_checkpoint["runtime"])
    audit = {
        "stage09a_checkpoint_import_error": checkpoint_error_a,
        "stage09a_stage09b0_runtime_mismatch": runtime_mismatch_ab,
        "parent_stage09a_acceptance_all_true": all(acceptance_a.values()),
        "parent_stage09a_audit_state_advanced": audit_a["state_advanced"],
        "runtime_state_changed": i22c._numeric_mismatch(runtime_before, runtime_after) != 0.0,
        "absolute_time_before_s": s.stage09b0_checkpoint["absolute_time_s"],
        "absolute_time_after_s": s.stage09b0_checkpoint["absolute_time_s"],
        "measurement_count": s.measurement_count,
        "measurement_source_counts": s.measurement_source_counts,
        "geometry": {
            "center_world_m": list(geometry["center_world_m"]),
            "orientation_world": list(geometry["orientation_world"]),
            "body_com_world_m": list(scene["body_com_world_m"]),
            "body_proxies": deepcopy(scene["body_proxies"]),
            "cable_eyes_world_m": {name: list(value) for name, value in geometry["cable_eyes_world_m"].items()},
            "strap_eyes_world_m": {name: list(value) for name, value in geometry["strap_eyes_world_m"].items()},
            "rear_nodes_world_m": {name: list(value) for name, value in geometry["rear_nodes_world_m"].items()},
            "members": [
                {"name": row["name"], "start_world_m": list(row["start_world_m"]), "end_world_m": list(row["end_world_m"])}
                for row in geometry["members"]
            ],
            "inherited_connectors_world_m": {name: list(value) for name, value in geometry["inherited_connectors_world_m"].items()},
            **clearance,
        },
        "frame_equilibrium": frame,
        "route_network": route_network,
        "friction": friction,
        "sizing": {
            "minimum_branch_tension_n": min(tensions), "maximum_branch_tension_n": max(tensions),
            "minimum_sized_reference_length_m": min(rest_lengths),
            "maximum_required_take_up_m": max(takeups),
            "adjuster_available_travel_m": s.adjuster_travel_m,
        },
        "left_right_tension_mirror_error_n": _mirror_tension_error(frame),
        "rigid_transform": rigid_transform,
        "stress_sweep": stress,
        "load_imbalance_sweep": load_imbalance,
        "connector_geometry_changed": clearance["minimum_connector_relocation_m"] > 1e-6,
        "upstream_motion_revalidation_required": True,
        "pressure_semantics": s.pressure_semantics,
    }
    g = s.gates
    acceptance = {
        "sealed_stage09a_and_stage09b0_dependencies_are_fresh_and_field_exact": (
            checkpoint_error_a <= g["maximum_checkpoint_import_error"]
            and runtime_mismatch_ab <= g["maximum_checkpoint_import_error"]
            and audit["parent_stage09a_acceptance_all_true"]
        ),
        "static_gate_does_not_advance_or_change_parent_runtime": (
            not audit["runtime_state_changed"]
            and audit["absolute_time_before_s"] == audit["absolute_time_after_s"]
            and not audit["parent_stage09a_audit_state_advanced"]
        ),
        "all_numeric_design_inputs_have_declared_provenance": (
            s.measurement_count > 0 and sum(s.measurement_source_counts.values()) == s.measurement_count
        ),
        "physical_cable_eyes_and_rigid_frame_clear_the_provisional_body": (
            clearance["minimum_cable_eye_body_clearance_m"] >= g["minimum_cable_eye_body_clearance_m"]
            and clearance["minimum_frame_member_body_clearance_m"] >= g["minimum_frame_member_body_clearance_m"]
        ),
        "eight_tension_only_branches_close_the_full_rigid_yoke_wrench": (
            frame["force_residual_n"] <= g["maximum_frame_force_residual_n"]
            and frame["moment_residual_n_m"] <= g["maximum_frame_moment_residual_n_m"]
            and min(tensions) >= g["minimum_branch_tension_n"]
            and max(tensions) <= g["maximum_numerical_branch_tension_n"]
            and all(frame["solver"]["active_branches"])
        ),
        "routed_webbing_force_and_moment_ledgers_close_on_the_body": (
            route_network["maximum_route_force_closure_n"] <= g["maximum_body_force_closure_n"]
            and route_network["maximum_route_moment_closure_n_m"] <= g["maximum_body_moment_closure_n_m"]
            and route_network["body_force_closure_n"] <= g["maximum_body_force_closure_n"]
            and route_network["body_moment_closure_n_m"] <= g["maximum_body_moment_closure_n_m"]
        ),
        "declared_contact_is_projected_and_unmodeled_tunneling_is_absent": (
            route_network["maximum_corrected_contact_penetration_m"] <= g["maximum_corrected_contact_penetration_m"]
            and route_network["maximum_declared_polyline_chord_penetration_m"]
            <= g["maximum_declared_route_chord_penetration_m"]
            and route_network["maximum_unmodeled_penetration_m"] <= g["maximum_unmodeled_route_penetration_m"]
        ),
        "route_contact_mesh_is_refined": (
            route_network["maximum_last_refinement_route_length_difference_m"] <= g["maximum_route_mesh_length_difference_m"]
        ),
        "waist_and_leg_wraps_remain_inside_the_tested_stick_capacity": (
            friction["all_stick"]
            and friction["minimum_capacity_margin_ratio"] >= g["minimum_friction_capacity_ratio_margin"]
        ),
        "sized_reference_lengths_are_positive_and_inside_adjuster_travel": (
            min(rest_lengths) > 0.0 and max(takeups) <= s.adjuster_travel_m
        ),
        "mirrored_inputs_produce_mirrored_branch_tensions": (
            audit["left_right_tension_mirror_error_n"] <= g["maximum_left_right_tension_mirror_error_n"]
        ),
        "arbitrary_rigid_transform_preserves_the_static_wrench": (
            rigid_transform["force_covariance_error_n"] <= g["maximum_rigid_transform_force_error_n"]
            and rigid_transform["moment_covariance_error_n_m"] <= g["maximum_rigid_transform_moment_error_n_m"]
            and rigid_transform["transformed_force_residual_n"] <= g["maximum_frame_force_residual_n"]
            and rigid_transform["transformed_moment_residual_n_m"] <= g["maximum_frame_moment_residual_n_m"]
        ),
        "fit_frame_and_placement_stress_sweep_remains_feasible": (
            stress["case_count"] == int(g["required_stress_sweep_cases"])
            and stress["all_feasible"]
        ),
        "independent_cable_load_and_imbalance_sweep_remains_feasible": (
            load_imbalance["case_count"] == int(g["required_load_imbalance_cases"])
            and load_imbalance["all_feasible"]
        ),
        "connector_relocation_is_explicit_and_invalidates_stale_motion": (
            clearance["minimum_inherited_connector_body_clearance_m"] < 0.0
            and clearance["minimum_cable_eye_body_clearance_m"] > 0.0
            and audit["connector_geometry_changed"]
            and audit["upstream_motion_revalidation_required"]
        ),
        "pressure_is_descriptive_and_has_no_biomechanical_acceptance_gate": (
            "descriptive" in s.pressure_semantics and "no_injury" in s.pressure_semantics
            and not any("pressure" in name for name in s.gates)
        ),
        "motion_support_release_hardware_and_human_use_remain_prohibited": (
            s.stage09b0_checkpoint["motion_authorized"] is False
            and s.stage09b0_checkpoint["support_release_authorized"] is False
            and len(s.not_modeled) >= 8
        ),
    }
    return audit, acceptance


def seal_checkpoint(s: Scenario, audit: dict[str, Any], acceptance: dict[str, bool]) -> dict[str, Any] | None:
    if not acceptance or not all(acceptance.values()):
        return None
    frame = audit["frame_equilibrium"]
    document = {
        "schema_version": 1,
        "status": "STAGE_09B1_ROUTED_STATIC_HARNESS_3D_PASSED",
        "acceptance_evaluated": True,
        "hardware_predictive": False,
        "motion_authorized": False,
        "support_release_authorized": False,
        "absolute_time_s": s.stage09b0_checkpoint["absolute_time_s"],
        "connector_geometry_changed": True,
        "upstream_motion_revalidation_required": True,
        "provenance": {
            "scenario_sha256": _sha(s.source_path), "model_sha256": _sha(Path(__file__).resolve()),
            "input_stage09a_scenario_sha256": _sha(s.stage09a_scenario_path),
            "input_stage09a_model_sha256": _sha(s.stage09a_model_path),
            "input_stage09a_checkpoint_sha256": _sha(s.stage09a_checkpoint_path),
            "input_stage09a_integrity_sha256": s.stage09a_checkpoint["integrity_sha256"],
            "input_stage09b0_scenario_sha256": _sha(s.stage09b0_scenario_path),
            "input_stage09b0_model_sha256": _sha(s.stage09b0_model_path),
            "input_stage09b0_checkpoint_sha256": _sha(s.stage09b0_checkpoint_path),
            "input_stage09b0_integrity_sha256": s.stage09b0_checkpoint["integrity_sha256"],
        },
        "supports": deepcopy(s.stage09b0_checkpoint["supports"]),
        "runtime": deepcopy(s.stage09b0_checkpoint["runtime"]),
        "topology_summary": {
            "name": "bilateral_rigid_pelvic_yoke_with_eight_routed_tension_branches",
            "cable_eyes_world_m": audit["geometry"]["cable_eyes_world_m"],
            "connector_relocation_m": audit["geometry"]["maximum_connector_relocation_m"],
            "branch_tensions_n": {name: row["tension_n"] for name, row in frame["branches"].items()},
            "maximum_required_take_up_m": audit["sizing"]["maximum_required_take_up_m"],
            "maximum_descriptive_pressure_pa": max(
                row["descriptive_pressure_pa"]
                for row in audit["route_network"]["meshes"][str(audit["route_network"]["finest_mesh_count"])].values()
            ),
        },
        "acceptance": deepcopy(acceptance),
        "not_modeled": list(s.not_modeled),
    }
    document["integrity_sha256"] = _integrity(document)
    return document
