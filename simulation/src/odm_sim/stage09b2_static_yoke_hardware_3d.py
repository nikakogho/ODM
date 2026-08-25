"""Stage 9B-2: parameterized static hardware screen for the pelvic yoke.

The model deliberately stops before body motion.  It converts the sealed
Stage 9B-1 load topology into a buildable-in-principle welded/bolted steel
candidate and performs a linear 3D beam plus explicit joint/interface screen.
The calculations are development screens, not code design, certification, or
human-use approval.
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
from . import stage09b1_routed_static_harness_3d as s09b1


Vec3 = body3d.Vec3
Quat = body3d.Quat


class Stage09B2Error(ValueError):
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


@dataclass(frozen=True)
class Member:
    name: str
    start: str
    end: str
    connection: str


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    parent_scenario_path: Path
    parent_model_path: Path
    parent_checkpoint_path: Path
    parent: s09b1.Scenario
    parent_checkpoint: dict[str, Any]
    sources: dict[str, dict[str, Any]]
    halfspan_m: float
    front_depth_m: float
    rear_depth_m: float
    members: tuple[Member, ...]
    tube_width_m: float
    tube_wall_m: float
    young_pa: float
    poisson: float
    density_kg_m3: float
    yield_pa: float
    member_factor: float
    euler_k: float
    buckling_factor: float
    fatigue_range_pa: float
    fatigue_cycles: float
    weld_leg_m: float
    weld_throat_factor: float
    weld_strength_pa: float
    weld_factor: float
    flange: dict[str, float]
    cable_eye: dict[str, float]
    webbing_eye: dict[str, float]
    tube_widths_m: tuple[float, ...]
    tube_walls_m: tuple[float, ...]
    hole_offsets_m: tuple[float, ...]
    plate_thicknesses_m: tuple[float, ...]
    position_errors_m: tuple[float, ...]
    fit_scales: tuple[float, ...]
    sweep_halfspans_m: tuple[float, ...]
    tool_clearance_m: float
    assembly_sequence: tuple[str, ...]
    cable_multipliers: tuple[float, ...]
    load_multipliers: tuple[float, ...]
    load_semantics: str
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
        raise Stage09B2Error(f"measurement must use {unit!r}")
    source = str(item.get("source", ""))
    if source not in sources:
        raise Stage09B2Error(f"measurement cites unknown source {source!r}")
    value = item.get("value")
    try:
        if length is None:
            result: float | tuple[float, ...] = float(value)
        else:
            if not isinstance(value, list) or len(value) != length:
                raise Stage09B2Error(f"measurement must contain {length} values")
            result = tuple(float(component) for component in value)
    except (TypeError, ValueError) as exc:
        raise Stage09B2Error("measurement must contain finite numeric values") from exc
    values = (result,) if isinstance(result, float) else result
    if not all(math.isfinite(component) for component in values):
        raise Stage09B2Error("measurement values must be finite")
    counts[source] += 1
    return result


def _interface_values(
    source: dict[str, Any],
    keys: dict[str, tuple[str, str]],
    sources: dict[str, dict[str, Any]],
    counts: dict[str, int],
) -> dict[str, float]:
    return {
        output_name: float(_measurement(source[source_name], unit, sources, counts))
        for output_name, (source_name, unit) in keys.items()
    }


def load_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("hardware_predictive") is not False:
        raise Stage09B2Error("Stage 9B-2 requires schema 1 and hardware_predictive=false")
    if data.get("motion_authorized") is not False:
        raise Stage09B2Error("Stage 9B-2 cannot authorize body motion")
    sources = data.get("sources", {})
    if not sources or any(
        not isinstance(row, dict) or not row.get("type") or not row.get("confidence") or not row.get("reference")
        for row in sources.values()
    ):
        raise Stage09B2Error("every source needs type, confidence and reference")

    root = source.parent.parent
    dep = data["dependencies"]
    parent_scenario_path = _resolve(root, dep["stage_09b1_scenario"])
    parent_model_path = _resolve(root, dep["stage_09b1_model"])
    parent_checkpoint_path = _resolve(root, dep["stage_09b1_checkpoint"])
    parent = s09b1.load_scenario(parent_scenario_path)
    checkpoint = json.loads(parent_checkpoint_path.read_text(encoding="utf-8"))
    if checkpoint.get("status") != "STAGE_09B1_ROUTED_STATIC_HARNESS_3D_PASSED":
        raise Stage09B2Error("Stage 9B-1 checkpoint status is not passed")
    if checkpoint.get("integrity_sha256") != s09b1._integrity(checkpoint):
        raise Stage09B2Error("Stage 9B-1 checkpoint integrity hash mismatch")
    if checkpoint.get("acceptance_evaluated") is not True or not all(checkpoint.get("acceptance", {}).values()):
        raise Stage09B2Error("Stage 9B-1 acceptance is incomplete")
    provenance = checkpoint.get("provenance", {})
    if provenance.get("scenario_sha256") != _sha(parent_scenario_path):
        raise Stage09B2Error("Stage 9B-1 scenario provenance is stale")
    if provenance.get("model_sha256") != _sha(parent_model_path):
        raise Stage09B2Error("Stage 9B-1 model provenance is stale")
    if checkpoint.get("hardware_predictive") is not False:
        raise Stage09B2Error("parent must remain non-hardware-predictive")
    if checkpoint.get("motion_authorized") is not False or checkpoint.get("support_release_authorized") is not False:
        raise Stage09B2Error("parent must prohibit motion and support release")

    counts = {name: 0 for name in sources}
    m = lambda item, unit: _measurement(item, unit, sources, counts)
    mv = lambda item, unit: _measurement(item, unit, sources, counts, length=3)
    topology = data["topology"]
    section = data["tube_section"]
    weld = data["welded_joints"]
    flange_source = data["crossbar_flange"]
    cable_source = data["cable_eye_interface"]
    web_source = data["webbing_eye_interface"]
    manufacturing = data["manufacturing_and_assembly"]
    loads = data["load_cases"]
    members = tuple(Member(str(row[0]), str(row[1]), str(row[2]), str(row[3])) for row in topology["frame_members"])

    flange = _interface_values(flange_source, {
        "plate_side_m": ("plate_side", "m"),
        "plate_thickness_m": ("plate_thickness", "m"),
        "bolt_diameter_m": ("bolt_nominal_diameter", "m"),
        "bolt_hole_m": ("bolt_hole_diameter", "m"),
        "bolt_pattern_halfspacing_m": ("bolt_pattern_halfspacing", "m"),
        "bolt_proof_pa": ("bolt_proof_stress", "Pa"),
        "bolt_yield_pa": ("bolt_yield_strength", "Pa"),
        "bolt_factor": ("bolt_design_factor", "ratio"),
        "plate_yield_pa": ("plate_yield_strength", "Pa"),
        "minimum_edge_ratio": ("minimum_center_edge_distance_diameters", "ratio"),
        "minimum_spacing_ratio": ("minimum_center_spacing_diameters", "ratio"),
    }, sources, counts)
    flange["bolt_count"] = float(flange_source["bolt_count"])
    cable_eye = _interface_values(cable_source, {
        "lug_plate_m": ("lug_plate_thickness", "m"),
        "lug_width_m": ("lug_width", "m"),
        "edge_distance_m": ("hole_center_edge_distance", "m"),
        "gap_m": ("clevis_gap", "m"),
        "pin_diameter_m": ("pin_diameter", "m"),
        "hole_diameter_m": ("hole_diameter", "m"),
        "termination_thickness_m": ("termination_body_thickness", "m"),
        "side_clearance_m": ("minimum_each_side_assembly_clearance", "m"),
        "pin_yield_pa": ("pin_yield_strength", "Pa"),
        "plate_yield_pa": ("plate_yield_strength", "Pa"),
        "factor": ("interface_design_factor", "ratio"),
        "termination_capacity_n": ("minimum_declared_termination_capacity", "N"),
        "envelope_radius_m": ("hardware_envelope_radius", "m"),
    }, sources, counts)
    cable_eye["lug_count"] = float(cable_source["lug_count"])
    webbing_eye = _interface_values(web_source, {
        "lug_plate_m": ("lug_plate_thickness", "m"),
        "lug_width_m": ("lug_width", "m"),
        "edge_distance_m": ("hole_center_edge_distance", "m"),
        "gap_m": ("clear_span", "m"),
        "pin_diameter_m": ("bar_diameter", "m"),
        "hole_diameter_m": ("hole_diameter", "m"),
        "webbing_width_m": ("webbing_width", "m"),
        "side_clearance_m": ("minimum_each_side_assembly_clearance", "m"),
        "pin_yield_pa": ("bar_yield_strength", "Pa"),
        "plate_yield_pa": ("plate_yield_strength", "Pa"),
        "factor": ("interface_design_factor", "ratio"),
        "termination_capacity_n": ("minimum_declared_loop_capacity", "N"),
        "envelope_radius_m": ("hardware_envelope_radius", "m"),
    }, sources, counts)
    webbing_eye["lug_count"] = float(web_source["lug_count"])

    scenario = Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source,
        parent_scenario_path=parent_scenario_path, parent_model_path=parent_model_path,
        parent_checkpoint_path=parent_checkpoint_path, parent=parent,
        parent_checkpoint=checkpoint, sources=sources,
        halfspan_m=float(m(topology["cable_eye_lateral_halfspan"], "m")),
        front_depth_m=float(m(topology["front_crossbar_depth"], "m")),
        rear_depth_m=float(m(topology["rear_crossbar_depth"], "m")), members=members,
        tube_width_m=float(m(section["outside_width"], "m")),
        tube_wall_m=float(m(section["wall_thickness"], "m")),
        young_pa=float(m(section["young_modulus"], "Pa")),
        poisson=float(m(section["poisson_ratio"], "ratio")),
        density_kg_m3=float(m(section["density"], "kg_per_m3")),
        yield_pa=float(m(section["yield_strength"], "Pa")),
        member_factor=float(m(section["member_yield_design_factor"], "ratio")),
        euler_k=float(m(section["euler_effective_length_factor"], "ratio")),
        buckling_factor=float(m(section["buckling_design_factor"], "ratio")),
        fatigue_range_pa=float(m(section["provisional_fatigue_reference_range"], "Pa")),
        fatigue_cycles=float(m(section["fatigue_reference_cycles"], "cycle")),
        weld_leg_m=float(m(weld["continuous_perimeter_fillet_leg"], "m")),
        weld_throat_factor=float(m(weld["effective_throat_factor"], "ratio")),
        weld_strength_pa=float(m(weld["weld_nominal_strength"], "Pa")),
        weld_factor=float(m(weld["weld_design_factor"], "ratio")), flange=flange,
        cable_eye=cable_eye, webbing_eye=webbing_eye,
        tube_widths_m=tuple(mv(manufacturing["tube_outside_widths"], "m")),
        tube_walls_m=tuple(mv(manufacturing["tube_wall_thicknesses"], "m")),
        hole_offsets_m=tuple(mv(manufacturing["hole_diameter_offsets"], "m")),
        plate_thicknesses_m=tuple(mv(manufacturing["plate_thicknesses"], "m")),
        position_errors_m=tuple(mv(manufacturing["fabrication_position_errors"], "m")),
        fit_scales=tuple(mv(manufacturing["fit_scales"], "ratio")),
        sweep_halfspans_m=tuple(mv(manufacturing["frame_halfspans"], "m")),
        tool_clearance_m=float(m(manufacturing["minimum_tool_clearance"], "m")),
        assembly_sequence=tuple(str(value) for value in manufacturing["assembly_sequence"]),
        cable_multipliers=tuple(mv(loads["independent_cable_multipliers"], "ratio")),
        load_multipliers=tuple(mv(loads["static_development_load_multipliers"], "ratio")),
        load_semantics=str(loads["load_multiplier_semantics"]),
        gates={str(name): float(value) for name, value in data["development_gates"].items()},
        not_modeled=tuple(str(value) for value in data["not_modeled"]),
        measurement_count=sum(counts.values()), measurement_source_counts=counts,
    )
    numeric = (
        scenario.halfspan_m, scenario.front_depth_m, abs(scenario.rear_depth_m), scenario.tube_width_m,
        scenario.tube_wall_m, scenario.young_pa, scenario.poisson, scenario.density_kg_m3,
        scenario.yield_pa, scenario.member_factor, scenario.euler_k, scenario.buckling_factor,
        scenario.fatigue_range_pa, scenario.fatigue_cycles, scenario.weld_leg_m,
        scenario.weld_throat_factor, scenario.weld_strength_pa, scenario.weld_factor,
        *scenario.flange.values(), *scenario.cable_eye.values(), *scenario.webbing_eye.values(),
        *scenario.tube_widths_m, *scenario.tube_walls_m, *scenario.hole_offsets_m,
        *scenario.plate_thicknesses_m, *scenario.position_errors_m, *scenario.fit_scales,
        *scenario.sweep_halfspans_m, *scenario.cable_multipliers, *scenario.load_multipliers,
        *scenario.gates.values(),
    )
    if not all(math.isfinite(value) for value in numeric):
        raise Stage09B2Error("all Stage 9B-2 numeric inputs must be finite")
    positive = [value for value in numeric if value not in scenario.hole_offsets_m and value != scenario.rear_depth_m]
    if min(positive) <= 0.0 or not 0.0 < scenario.poisson < 0.5:
        raise Stage09B2Error("positive geometry/material inputs and 0<Poisson<0.5 are required")
    if scenario.tube_wall_m * 2.0 >= scenario.tube_width_m:
        raise Stage09B2Error("tube wall must leave a positive hollow interior")
    if any(2.0 * wall >= width for width in scenario.tube_widths_m for wall in scenario.tube_walls_m):
        raise Stage09B2Error("manufacturing sweep includes an impossible hollow section")
    if len(scenario.members) != 22 or len({member.name for member in scenario.members}) != 22:
        raise Stage09B2Error("candidate requires 22 uniquely named members")
    if {member.connection for member in scenario.members} != {"welded", "bolted_flange"}:
        raise Stage09B2Error("member connections must include welded and bolted_flange")
    if int(scenario.flange["bolt_count"]) != 4:
        raise Stage09B2Error("crossbar flange requires four bolts")
    if int(scenario.cable_eye["lug_count"]) != 2 or int(scenario.webbing_eye["lug_count"]) != 2:
        raise Stage09B2Error("cable and webbing eyes require double-shear two-lug geometry")
    if len(scenario.assembly_sequence) < 4 or len(scenario.not_modeled) < 8:
        raise Stage09B2Error("assembly sequence and model exclusions must remain explicit")
    if "not a regulatory" not in scenario.load_semantics:
        raise Stage09B2Error("load multiplier semantics must prohibit a regulatory safety-factor claim")
    return scenario


def square_hollow_section(width_m: float, wall_m: float, young_pa: float, poisson: float, density: float) -> dict[str, float]:
    if width_m <= 0.0 or wall_m <= 0.0 or 2.0 * wall_m >= width_m:
        raise Stage09B2Error("invalid square hollow section")
    inner = width_m - 2.0 * wall_m
    area = width_m * width_m - inner * inner
    inertia = (width_m ** 4 - inner ** 4) / 12.0
    # Bredt thin-wall closed-section approximation, deliberately conservative
    # for this sharp-corner screen. Exact rolled corner radii remain an input gap.
    torsion = wall_m * (width_m - wall_m) ** 3
    shear = young_pa / (2.0 * (1.0 + poisson))
    return {
        "area_m2": area, "iy_m4": inertia, "iz_m4": inertia, "j_m4": torsion,
        "outer_fiber_m": width_m / 2.0, "envelope_radius_m": width_m / math.sqrt(2.0),
        "young_pa": young_pa, "shear_pa": shear, "density_kg_m3": density,
        "mass_per_length_kg_m": area * density,
        "flat_width_to_thickness": max(0.0, (width_m - 3.0 * wall_m) / wall_m),
    }


def _zeros(rows: int, columns: int) -> list[list[float]]:
    return [[0.0 for _ in range(columns)] for _ in range(rows)]


def _matmul(left: list[list[float]], right: list[list[float]]) -> list[list[float]]:
    if not left or not right or len(left[0]) != len(right):
        raise Stage09B2Error("matrix dimensions are inconsistent")
    return [[sum(left[i][k] * right[k][j] for k in range(len(right))) for j in range(len(right[0]))] for i in range(len(left))]


def _transpose(matrix: list[list[float]]) -> list[list[float]]:
    return [list(row) for row in zip(*matrix, strict=True)]


def _matvec(matrix: list[list[float]], vector: list[float]) -> list[float]:
    return [sum(row[index] * vector[index] for index in range(len(vector))) for row in matrix]


def _linear_solve(matrix: list[list[float]], vector: list[float]) -> list[float]:
    size = len(vector)
    if size == 0 or len(matrix) != size or any(len(row) != size for row in matrix):
        raise Stage09B2Error("linear system dimensions are inconsistent")
    augmented = [list(matrix[row]) + [vector[row]] for row in range(size)]
    scale = max((abs(value) for row in matrix for value in row), default=0.0)
    tolerance = max(1e-12, scale * 1e-13)
    for column in range(size):
        pivot = max(range(column, size), key=lambda row: abs(augmented[row][column]))
        if abs(augmented[pivot][column]) <= tolerance:
            raise Stage09B2Error("beam stiffness matrix is singular or ill-conditioned")
        augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
        pivot_value = augmented[column][column]
        for row in range(column + 1, size):
            factor = augmented[row][column] / pivot_value
            if factor == 0.0:
                continue
            augmented[row][column] = 0.0
            for index in range(column + 1, size + 1):
                augmented[row][index] -= factor * augmented[column][index]
    result = [0.0] * size
    for row in range(size - 1, -1, -1):
        value = augmented[row][size] - sum(augmented[row][column] * result[column] for column in range(row + 1, size))
        result[row] = value / augmented[row][row]
    return result


def _element_basis(start: Vec3, end: Vec3) -> tuple[Vec3, Vec3, Vec3, float]:
    axis = body3d.sub(end, start)
    length = body3d.norm(axis)
    if length <= 1e-8:
        raise Stage09B2Error("beam member is too short")
    ex = body3d.scale(axis, 1.0 / length)
    candidates = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    reference = min(candidates, key=lambda value: abs(body3d.dot(ex, value)))
    ey = body3d.unit(body3d.cross(reference, ex))
    ez = body3d.cross(ex, ey)
    return ex, ey, ez, length


def _beam_element(
    start: Vec3, end: Vec3, section: dict[str, float]
) -> tuple[list[list[float]], list[list[float]], float, list[list[float]]]:
    ex, ey, ez, length = _element_basis(start, end)
    e, g = section["young_pa"], section["shear_pa"]
    area, iy, iz, torsion = section["area_m2"], section["iy_m4"], section["iz_m4"], section["j_m4"]
    local = _zeros(12, 12)

    def add(i: int, j: int, value: float) -> None:
        local[i][j] += value

    axial = e * area / length
    for i, j, sign in ((0, 0, 1), (0, 6, -1), (6, 0, -1), (6, 6, 1)):
        add(i, j, sign * axial)
    twist = g * torsion / length
    for i, j, sign in ((3, 3, 1), (3, 9, -1), (9, 3, -1), (9, 9, 1)):
        add(i, j, sign * twist)

    # local-y translation bends about local-z
    a, b, c, d = 12.0 * e * iz / length ** 3, 6.0 * e * iz / length ** 2, 4.0 * e * iz / length, 2.0 * e * iz / length
    indices = (1, 5, 7, 11)
    block = ((a, b, -a, b), (b, c, -b, d), (-a, -b, a, -b), (b, d, -b, c))
    for row, i in enumerate(indices):
        for column, j in enumerate(indices):
            add(i, j, block[row][column])

    # local-z translation bends about local-y
    a, b, c, d = 12.0 * e * iy / length ** 3, 6.0 * e * iy / length ** 2, 4.0 * e * iy / length, 2.0 * e * iy / length
    indices = (2, 4, 8, 10)
    block = ((a, -b, -a, -b), (-b, c, b, d), (-a, b, a, b), (-b, d, b, c))
    for row, i in enumerate(indices):
        for column, j in enumerate(indices):
            add(i, j, block[row][column])

    rotation = [list(ex), list(ey), list(ez)]
    transform = _zeros(12, 12)
    for offset in (0, 3, 6, 9):
        for row in range(3):
            for column in range(3):
                transform[offset + row][offset + column] = rotation[row][column]
    global_stiffness = _matmul(_transpose(transform), _matmul(local, transform))
    return local, transform, length, global_stiffness  # type: ignore[return-value]


def beam_solve(
    nodes: dict[str, Vec3],
    members: tuple[Member, ...],
    nodal_loads: dict[str, tuple[float, float, float, float, float, float]],
    section: dict[str, float],
    *,
    constrained_dofs: tuple[tuple[str, int], ...] | None = None,
) -> dict[str, Any]:
    names = tuple(nodes)
    if len(names) < 2 or not members:
        raise Stage09B2Error("beam model needs nodes and members")
    index = {name: row for row, name in enumerate(names)}
    if any(member.start not in index or member.end not in index for member in members):
        raise Stage09B2Error("beam member cites an unknown node")
    size = 6 * len(names)
    stiffness = _zeros(size, size)
    element_data: dict[str, Any] = {}
    for member in members:
        local, transform, length, global_element = _beam_element(nodes[member.start], nodes[member.end], section)
        dofs = tuple(6 * index[node] + dof for node in (member.start, member.end) for dof in range(6))
        for i, global_i in enumerate(dofs):
            for j, global_j in enumerate(dofs):
                stiffness[global_i][global_j] += global_element[i][j]
        element_data[member.name] = {
            "member": member, "local_stiffness": local, "transform": transform,
            "length_m": length, "dofs": dofs,
        }
    force = [0.0] * size
    for name, load in nodal_loads.items():
        if name not in index or len(load) != 6:
            raise Stage09B2Error("nodal load cites unknown node or is not 6D")
        for dof in range(6):
            force[6 * index[name] + dof] += float(load[dof])

    if constrained_dofs is None:
        required = ("left_rear_crossbar", "right_rear_crossbar", "left_front_crossbar")
        if any(name not in nodes for name in required):
            raise Stage09B2Error("default 3-2-1 constraints require crossbar nodes")
        constrained_dofs = (
            (required[0], 0), (required[0], 1), (required[0], 2),
            (required[1], 1), (required[1], 2), (required[2], 1),
        )
    constrained = {6 * index[name] + dof for name, dof in constrained_dofs}
    if len(constrained) != len(constrained_dofs) or any(name not in index or dof not in range(6) for name, dof in constrained_dofs):
        raise Stage09B2Error("invalid or repeated beam constraints")
    free = [dof for dof in range(size) if dof not in constrained]
    reduced = [[stiffness[i][j] for j in free] for i in free]
    displacement_free = _linear_solve(reduced, [force[i] for i in free])
    displacement = [0.0] * size
    for dof, value in zip(free, displacement_free, strict=True):
        displacement[dof] = value
    residual = [value - applied for value, applied in zip(_matvec(stiffness, displacement), force, strict=True)]
    maximum_free_residual = max((abs(residual[dof]) for dof in free), default=0.0)

    element_rows: dict[str, Any] = {}
    maximum_stress = 0.0
    maximum_displacement = 0.0
    for name in names:
        base = 6 * index[name]
        maximum_displacement = max(maximum_displacement, math.sqrt(sum(displacement[base + i] ** 2 for i in range(3))))
    for name, data in element_data.items():
        member = data["member"]
        global_displacement = [displacement[dof] for dof in data["dofs"]]
        local_displacement = _matvec(data["transform"], global_displacement)
        end_actions = _matvec(data["local_stiffness"], local_displacement)
        end_rows = []
        for offset in (0, 6):
            axial = abs(end_actions[offset])
            shear_force = math.hypot(end_actions[offset + 1], end_actions[offset + 2])
            torsion = abs(end_actions[offset + 3])
            bending = math.hypot(end_actions[offset + 4], end_actions[offset + 5])
            normal = axial / section["area_m2"] + bending * section["outer_fiber_m"] / section["iy_m4"]
            shear_stress = 1.5 * shear_force / section["area_m2"] + torsion * section["outer_fiber_m"] / section["j_m4"]
            von_mises = math.sqrt(normal * normal + 3.0 * shear_stress * shear_stress)
            maximum_stress = max(maximum_stress, von_mises)
            end_rows.append({
                "axial_force_n": axial, "shear_force_n": shear_force,
                "torsion_n_m": torsion, "bending_moment_n_m": bending,
                "normal_stress_pa": normal, "shear_stress_pa": shear_stress,
                "von_mises_pa": von_mises,
            })
        compression_screen = max(row["axial_force_n"] for row in end_rows)
        euler = math.pi ** 2 * section["young_pa"] * min(section["iy_m4"], section["iz_m4"]) / data["length_m"] ** 2
        element_rows[name] = {
            "start": member.start, "end": member.end, "connection": member.connection,
            "length_m": data["length_m"], "end_actions_local": end_actions,
            "ends": end_rows, "maximum_von_mises_pa": max(row["von_mises_pa"] for row in end_rows),
            "compression_screen_n": compression_screen, "euler_pinned_load_n": euler,
        }
    reactions = {dof: residual[dof] for dof in constrained}
    support_force = [0.0, 0.0, 0.0]
    support_moment = [0.0, 0.0, 0.0]
    for dof, value in reactions.items():
        node_i, component = divmod(dof, 6)
        if component < 3:
            support_force[component] += value
            moment = body3d.cross(nodes[names[node_i]], tuple(value if axis == component else 0.0 for axis in range(3)))
            for axis in range(3):
                support_moment[axis] += moment[axis]
        else:
            support_moment[component - 3] += value
    return {
        "node_order": list(names), "displacements": displacement,
        "maximum_displacement_m": maximum_displacement,
        "maximum_free_dof_residual": maximum_free_residual,
        "support_force_resultant_n": body3d.norm(tuple(support_force)),
        "support_moment_resultant_n_m": body3d.norm(tuple(support_moment)),
        "maximum_von_mises_pa": maximum_stress, "members": element_rows,
    }


def _world_to_local(center: Vec3, orientation: Quat, value: Vec3, *, point: bool) -> Vec3:
    relative = body3d.sub(value, center) if point else value
    return body3d.rotate(body3d.quat_conjugate(orientation), relative)


def _hardware_geometry(s: Scenario, scene: dict[str, Any], *, halfspan_m: float, fit_scale: float = 1.0) -> dict[str, Any]:
    base = s09b1._frame_geometry(s.parent, scene, halfspan_m=halfspan_m, fit_scale=fit_scale)
    center, orientation = tuple(base["center_world_m"]), tuple(base["orientation_world"])
    nodes_world: dict[str, Vec3] = {}
    for side in ("left", "right"):
        nodes_world[f"{side}_cable_eye"] = tuple(base["cable_eyes_world_m"][side])
        for eye_type in ("waist_front", "waist_back", "leg_front", "leg_back"):
            nodes_world[f"{side}_{eye_type}"] = tuple(base["strap_eyes_world_m"][f"{side}_{eye_type}"])
        sign = -1.0 if side == "left" else 1.0
        nodes_world[f"{side}_front_crossbar"] = s09b1._local_to_world(
            center, orientation, (sign * halfspan_m, 0.0, s.front_depth_m * fit_scale)
        )
        nodes_world[f"{side}_rear_crossbar"] = s09b1._local_to_world(
            center, orientation, (sign * halfspan_m, 0.0, s.rear_depth_m * fit_scale)
        )
    nodes_local = {name: _world_to_local(center, orientation, point, point=True) for name, point in nodes_world.items()}
    return {
        "center_world_m": center, "orientation_world": orientation,
        "nodes_world_m": nodes_world, "nodes_local_m": nodes_local,
        "members": [
            {
                "name": member.name, "start": member.start, "end": member.end,
                "connection": member.connection,
                "start_world_m": nodes_world[member.start], "end_world_m": nodes_world[member.end],
            }
            for member in s.members
        ],
        "base": base,
    }


def _frame_loads(
    s: Scenario,
    scene: dict[str, Any],
    geometry: dict[str, Any],
    line_states: dict[str, dict[str, Any]],
    *,
    left_multiplier: float,
    right_multiplier: float,
    load_multiplier: float,
) -> tuple[dict[str, tuple[float, float, float, float, float, float]], dict[str, Any]]:
    changed = deepcopy(line_states)
    changed["left"]["tension"] *= left_multiplier
    changed["right"]["tension"] *= right_multiplier
    frame = s09b1._solve_frame(s.parent, scene, geometry["base"], changed)
    center, orientation = geometry["center_world_m"], geometry["orientation_world"]
    loads: dict[str, tuple[float, float, float, float, float, float]] = {}
    for side, row in frame["cables"].items():
        force = body3d.scale(_world_to_local(center, orientation, tuple(row["force_world_n"]), point=False), load_multiplier)
        loads[f"{side}_cable_eye"] = (*force, 0.0, 0.0, 0.0)
    for name, row in frame["branches"].items():
        force = body3d.scale(_world_to_local(center, orientation, tuple(row["force_on_frame_n"]), point=False), load_multiplier)
        loads[name] = (*force, 0.0, 0.0, 0.0)
    total_force = tuple(sum(load[axis] for load in loads.values()) for axis in range(3))
    total_moment = (0.0, 0.0, 0.0)
    for name, load in loads.items():
        total_moment = body3d.add(total_moment, body3d.cross(geometry["nodes_local_m"][name], tuple(load[:3])))
    return loads, {
        "frame": frame, "external_force_residual_n": body3d.norm(total_force),
        "external_moment_residual_n_m": body3d.norm(total_moment),
        "maximum_cable_load_n": max(body3d.norm(tuple(loads[f"{side}_cable_eye"][:3])) for side in ("left", "right")),
        "maximum_webbing_load_n": max(body3d.norm(tuple(loads[name][:3])) for name in frame["branches"]),
    }


def _member_screen(s: Scenario, solved: dict[str, Any]) -> dict[str, Any]:
    rows = {}
    for name, row in solved["members"].items():
        yield_util = row["maximum_von_mises_pa"] * s.member_factor / s.yield_pa
        buckling_util = row["compression_screen_n"] * s.buckling_factor / row["euler_pinned_load_n"]
        rows[name] = {**row, "yield_utilization": yield_util, "buckling_utilization": buckling_util}
    return {
        "members": rows,
        "maximum_yield_utilization": max(row["yield_utilization"] for row in rows.values()),
        "maximum_buckling_utilization": max(row["buckling_utilization"] for row in rows.values()),
        "critical_yield_member": max(rows, key=lambda name: rows[name]["yield_utilization"]),
        "critical_buckling_member": max(rows, key=lambda name: rows[name]["buckling_utilization"]),
    }


def _weld_screen(s: Scenario, solved: dict[str, Any], *, tube_width_m: float, tube_wall_m: float) -> dict[str, Any]:
    throat = min(s.weld_throat_factor * s.weld_leg_m, tube_wall_m)
    area = 4.0 * tube_width_m * throat
    section_modulus = 4.0 * tube_width_m * tube_width_m * throat / 3.0
    polar = 4.0 * tube_width_m ** 3 * throat / 3.0
    radius = tube_width_m / math.sqrt(2.0)
    rows = []
    for member_name, member in solved["members"].items():
        if member["connection"] != "welded":
            continue
        for end_index, end in enumerate(member["ends"]):
            normal = end["axial_force_n"] / area + end["bending_moment_n_m"] / section_modulus
            shear = end["shear_force_n"] / area + end["torsion_n_m"] * radius / polar
            von_mises = math.sqrt(normal * normal + 3.0 * shear * shear)
            rows.append({
                "member": member_name, "end": end_index, "effective_throat_m": throat,
                "normal_stress_pa": normal, "shear_stress_pa": shear,
                "von_mises_pa": von_mises, "utilization": von_mises * s.weld_factor / s.weld_strength_pa,
            })
    worst = max(rows, key=lambda row: row["utilization"])
    return {"connection_count": len(rows), "maximum_utilization": worst["utilization"], "critical": worst, "rows": rows}


def _flange_screen(s: Scenario, solved: dict[str, Any], *, plate_thickness_m: float | None = None) -> dict[str, Any]:
    f = s.flange
    plate_t = f["plate_thickness_m"] if plate_thickness_m is None else plate_thickness_m
    count = int(f["bolt_count"])
    diameter, hole = f["bolt_diameter_m"], f["bolt_hole_m"]
    area = math.pi * diameter ** 2 / 4.0
    half = f["bolt_pattern_halfspacing_m"]
    radius = math.sqrt(2.0) * half
    sum_r2 = count * radius * radius
    rows = []
    for member_name, member in solved["members"].items():
        if member["connection"] != "bolted_flange":
            continue
        for end_index, end in enumerate(member["ends"]):
            tension_per_bolt = end["axial_force_n"] / count + end["bending_moment_n_m"] * radius / sum_r2
            shear_per_bolt = (end["shear_force_n"] + end["torsion_n_m"] / max(radius, 1e-12)) / count
            tensile_stress = tension_per_bolt / area
            shear_stress = shear_per_bolt / area
            bolt_vm = math.sqrt(tensile_stress ** 2 + 3.0 * shear_stress ** 2)
            bolt_util = bolt_vm * f["bolt_factor"] / f["bolt_yield_pa"]
            bearing = shear_per_bolt / (plate_t * hole)
            bearing_util = bearing * f["bolt_factor"] / f["plate_yield_pa"]
            utilization = max(bolt_util, bearing_util)
            rows.append({
                "member": member_name, "end": end_index, "bolt_tension_n": tension_per_bolt,
                "bolt_shear_n": shear_per_bolt, "bolt_von_mises_pa": bolt_vm,
                "plate_bearing_pa": bearing, "bolt_utilization": bolt_util,
                "plate_bearing_utilization": bearing_util, "utilization": utilization,
            })
    worst = max(rows, key=lambda row: row["utilization"])
    center_edge = f["plate_side_m"] / 2.0 - half
    spacing = 2.0 * half
    return {
        "connection_count": len(rows), "maximum_utilization": worst["utilization"], "critical": worst,
        "center_edge_distance_ratio": center_edge / hole, "center_spacing_ratio": spacing / hole,
        "tool_radial_clearance_m": center_edge - diameter / 2.0, "rows": rows,
    }


def _pin_lug_screen(interface: dict[str, float], load_n: float, *, plate_thickness_m: float | None = None, hole_offset_m: float = 0.0) -> dict[str, float]:
    plate = interface["lug_plate_m"] if plate_thickness_m is None else plate_thickness_m
    pin, hole = interface["pin_diameter_m"], interface["hole_diameter_m"] + hole_offset_m
    gap, width, edge = interface["gap_m"], interface["lug_width_m"], interface["edge_distance_m"]
    pin_area = math.pi * pin * pin / 4.0
    pin_shear = load_n / (2.0 * pin_area)
    pin_moment = load_n * gap / 4.0
    pin_bending = 32.0 * pin_moment / (math.pi * pin ** 3)
    pin_vm = math.sqrt(pin_bending ** 2 + 3.0 * pin_shear ** 2)
    bearing = load_n / (2.0 * plate * hole)
    net = load_n / (2.0 * plate * (width - hole))
    shear_out_ligament = edge - hole / 2.0
    if hole <= pin or width <= hole or shear_out_ligament <= 0.0:
        raise Stage09B2Error("pin/lug tolerance creates interference or removes the lug ligament")
    shear_out = load_n / (4.0 * plate * shear_out_ligament)
    factor = interface["factor"]
    pin_util = pin_vm * factor / interface["pin_yield_pa"]
    lug_util = max(bearing, net, math.sqrt(3.0) * shear_out) * factor / interface["plate_yield_pa"]
    return {
        "load_n": load_n, "pin_shear_pa": pin_shear, "pin_bending_pa": pin_bending,
        "pin_von_mises_pa": pin_vm, "lug_bearing_pa": bearing, "lug_net_stress_pa": net,
        "lug_shear_out_pa": shear_out, "pin_utilization": pin_util, "lug_utilization": lug_util,
        "maximum_utilization": max(pin_util, lug_util), "diametral_clearance_m": hole - pin,
        "termination_capacity_margin": interface["termination_capacity_n"] / load_n,
    }


def _clearance(s: Scenario, scene: dict[str, Any], geometry: dict[str, Any], *, tube_width_m: float, position_error_m: float) -> dict[str, float]:
    proxies = scene["body_proxies"]
    section_radius = tube_width_m / math.sqrt(2.0)
    member_clearance = math.inf
    for member in geometry["members"]:
        start, end = tuple(member["start_world_m"]), tuple(member["end_world_m"])
        for step in range(101):
            alpha = step / 100.0
            point = body3d.add(start, body3d.scale(body3d.sub(end, start), alpha))
            member_clearance = min(
                member_clearance,
                min(s09b1._proxy_signed_distance(point, proxy) for proxy in proxies.values()) - section_radius - position_error_m,
            )
    interface_clearance = math.inf
    for name, point in geometry["nodes_world_m"].items():
        if name.endswith("cable_eye"):
            radius = s.cable_eye["envelope_radius_m"]
        elif name.endswith("front_crossbar") or name.endswith("rear_crossbar"):
            radius = s.flange["plate_side_m"] / math.sqrt(2.0)
        else:
            radius = s.webbing_eye["envelope_radius_m"]
        interface_clearance = min(
            interface_clearance,
            min(s09b1._proxy_signed_distance(point, proxy) for proxy in proxies.values()) - radius - position_error_m,
        )
    return {"minimum_member_body_clearance_m": member_clearance, "minimum_interface_body_clearance_m": interface_clearance}


def _single_case(
    s: Scenario,
    scene: dict[str, Any],
    line_states: dict[str, dict[str, Any]],
    *,
    halfspan_m: float,
    fit_scale: float,
    left_multiplier: float,
    right_multiplier: float,
    load_multiplier: float,
    tube_width_m: float,
    tube_wall_m: float,
    plate_thickness_m: float | None = None,
) -> dict[str, Any]:
    geometry = _hardware_geometry(s, scene, halfspan_m=halfspan_m, fit_scale=fit_scale)
    loads, load_audit = _frame_loads(
        s, scene, geometry, line_states, left_multiplier=left_multiplier,
        right_multiplier=right_multiplier, load_multiplier=load_multiplier,
    )
    section = square_hollow_section(tube_width_m, tube_wall_m, s.young_pa, s.poisson, s.density_kg_m3)
    solved = beam_solve(geometry["nodes_local_m"], s.members, loads, section)
    member = _member_screen(s, solved)
    weld = _weld_screen(s, solved, tube_width_m=tube_width_m, tube_wall_m=tube_wall_m)
    flange = _flange_screen(s, solved, plate_thickness_m=plate_thickness_m)
    return {
        "geometry": geometry, "loads": loads, "load_audit": load_audit, "section": section,
        "beam": solved, "member_screen": member, "weld_screen": weld, "flange_screen": flange,
    }


def _load_campaign(s: Scenario, scene: dict[str, Any], line_states: dict[str, dict[str, Any]]) -> dict[str, Any]:
    rows = []
    full: dict[tuple[float, float, float], dict[str, Any]] = {}
    for left, right, factor in itertools.product(s.cable_multipliers, s.cable_multipliers, s.load_multipliers):
        result = _single_case(
            s, scene, line_states, halfspan_m=s.halfspan_m, fit_scale=1.0,
            left_multiplier=left, right_multiplier=right, load_multiplier=factor,
            tube_width_m=s.tube_width_m, tube_wall_m=s.tube_wall_m,
        )
        full[(left, right, factor)] = result
        row = {
            "left_cable_multiplier": left, "right_cable_multiplier": right,
            "static_development_multiplier": factor,
            "maximum_cable_load_n": result["load_audit"]["maximum_cable_load_n"],
            "maximum_webbing_load_n": result["load_audit"]["maximum_webbing_load_n"],
            "maximum_member_yield_utilization": result["member_screen"]["maximum_yield_utilization"],
            "maximum_member_buckling_utilization": result["member_screen"]["maximum_buckling_utilization"],
            "maximum_weld_utilization": result["weld_screen"]["maximum_utilization"],
            "maximum_flange_utilization": result["flange_screen"]["maximum_utilization"],
            "maximum_displacement_m": result["beam"]["maximum_displacement_m"],
            "external_force_residual_n": result["load_audit"]["external_force_residual_n"],
            "external_moment_residual_n_m": result["load_audit"]["external_moment_residual_n_m"],
            "support_force_resultant_n": result["beam"]["support_force_resultant_n"],
            "support_moment_resultant_n_m": result["beam"]["support_moment_resultant_n_m"],
        }
        row["governing_utilization"] = max(
            row["maximum_member_yield_utilization"], row["maximum_member_buckling_utilization"],
            row["maximum_weld_utilization"], row["maximum_flange_utilization"],
        )
        rows.append(row)
    worst = max(rows, key=lambda row: row["governing_utilization"])
    key = (worst["left_cable_multiplier"], worst["right_cable_multiplier"], worst["static_development_multiplier"])
    nominal = full[(1.0, 1.0, 1.0)]
    worst_result = full[key]
    operational = [row for row in rows if row["static_development_multiplier"] == 1.0]
    fatigue_stress = max(
        full[(row["left_cable_multiplier"], row["right_cable_multiplier"], 1.0)]["beam"]["maximum_von_mises_pa"]
        for row in operational
    )
    fatigue_weld_stress = max(
        full[(row["left_cable_multiplier"], row["right_cable_multiplier"], 1.0)]["weld_screen"]["critical"]["von_mises_pa"]
        for row in operational
    )
    return {
        "case_count": len(rows), "rows": rows, "worst_case": worst,
        "nominal_result": nominal, "worst_result": worst_result,
        "maximum_member_yield_utilization": max(row["maximum_member_yield_utilization"] for row in rows),
        "maximum_member_buckling_utilization": max(row["maximum_member_buckling_utilization"] for row in rows),
        "maximum_weld_utilization": max(row["maximum_weld_utilization"] for row in rows),
        "maximum_flange_utilization": max(row["maximum_flange_utilization"] for row in rows),
        "maximum_displacement_m": max(row["maximum_displacement_m"] for row in rows),
        "maximum_cable_load_n": max(row["maximum_cable_load_n"] for row in rows),
        "maximum_webbing_load_n": max(row["maximum_webbing_load_n"] for row in rows),
        "operational_nominal_member_stress_range_pa": fatigue_stress,
        "operational_nominal_weld_group_stress_range_pa": fatigue_weld_stress,
        "nominal_member_fatigue_utilization": fatigue_stress / s.fatigue_range_pa,
        "nominal_weld_group_fatigue_utilization": fatigue_weld_stress / s.fatigue_range_pa,
        "nominal_fatigue_utilization": max(fatigue_stress, fatigue_weld_stress) / s.fatigue_range_pa,
    }


def _manufacturing_campaign(
    s: Scenario,
    scene: dict[str, Any],
    line_states: dict[str, dict[str, Any]],
    worst_case: dict[str, float],
) -> dict[str, Any]:
    rows = []
    max_cable, max_web = 0.0, 0.0
    for width, wall, plate in itertools.product(s.tube_widths_m, s.tube_walls_m, s.plate_thicknesses_m):
        result = _single_case(
            s, scene, line_states, halfspan_m=s.halfspan_m, fit_scale=1.0,
            left_multiplier=worst_case["left_cable_multiplier"],
            right_multiplier=worst_case["right_cable_multiplier"],
            load_multiplier=worst_case["static_development_multiplier"],
            tube_width_m=width, tube_wall_m=wall, plate_thickness_m=plate,
        )
        max_cable = max(max_cable, result["load_audit"]["maximum_cable_load_n"])
        max_web = max(max_web, result["load_audit"]["maximum_webbing_load_n"])
        rows.append({
            "tube_width_m": width, "tube_wall_m": wall, "plate_thickness_m": plate,
            "member_yield_utilization": result["member_screen"]["maximum_yield_utilization"],
            "member_buckling_utilization": result["member_screen"]["maximum_buckling_utilization"],
            "weld_utilization": result["weld_screen"]["maximum_utilization"],
            "flange_utilization": result["flange_screen"]["maximum_utilization"],
            "maximum_displacement_m": result["beam"]["maximum_displacement_m"],
        })
    cable_interfaces = []
    web_interfaces = []
    for plate, offset in itertools.product(s.plate_thicknesses_m, s.hole_offsets_m):
        cable_interfaces.append(_pin_lug_screen(s.cable_eye, max_cable, plate_thickness_m=plate, hole_offset_m=offset))
        web_interfaces.append(_pin_lug_screen(s.webbing_eye, max_web, plate_thickness_m=plate, hole_offset_m=offset))
    return {
        "case_count": len(rows), "rows": rows,
        "maximum_member_yield_utilization": max(row["member_yield_utilization"] for row in rows),
        "maximum_member_buckling_utilization": max(row["member_buckling_utilization"] for row in rows),
        "maximum_weld_utilization": max(row["weld_utilization"] for row in rows),
        "maximum_flange_utilization": max(row["flange_utilization"] for row in rows),
        "maximum_displacement_m": max(row["maximum_displacement_m"] for row in rows),
        "cable_interface_cases": cable_interfaces, "webbing_interface_cases": web_interfaces,
        "maximum_cable_interface_utilization": max(row["maximum_utilization"] for row in cable_interfaces),
        "maximum_webbing_interface_utilization": max(row["maximum_utilization"] for row in web_interfaces),
        "minimum_cable_termination_capacity_margin": min(row["termination_capacity_margin"] for row in cable_interfaces),
        "minimum_webbing_termination_capacity_margin": min(row["termination_capacity_margin"] for row in web_interfaces),
        "minimum_pin_hole_clearance_m": min(row["diametral_clearance_m"] for row in cable_interfaces + web_interfaces),
        "maximum_pin_hole_clearance_m": max(row["diametral_clearance_m"] for row in cable_interfaces + web_interfaces),
    }


def _clearance_campaign(s: Scenario, scene: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for fit_scale, halfspan, position_error in itertools.product(s.fit_scales, s.sweep_halfspans_m, s.position_errors_m):
        geometry = _hardware_geometry(s, scene, halfspan_m=halfspan, fit_scale=fit_scale)
        clearance = _clearance(s, scene, geometry, tube_width_m=max(s.tube_widths_m), position_error_m=position_error)
        rows.append({"fit_scale": fit_scale, "halfspan_m": halfspan, "position_error_m": position_error, **clearance})
    return {
        "case_count": len(rows), "rows": rows,
        "minimum_member_body_clearance_m": min(row["minimum_member_body_clearance_m"] for row in rows),
        "minimum_interface_body_clearance_m": min(row["minimum_interface_body_clearance_m"] for row in rows),
    }


def _assembly_audit(s: Scenario) -> dict[str, Any]:
    cable_min_hole = s.cable_eye["hole_diameter_m"] + min(s.hole_offsets_m)
    cable_max_hole = s.cable_eye["hole_diameter_m"] + max(s.hole_offsets_m)
    web_min_hole = s.webbing_eye["hole_diameter_m"] + min(s.hole_offsets_m)
    web_max_hole = s.webbing_eye["hole_diameter_m"] + max(s.hole_offsets_m)
    cable_side = (s.cable_eye["gap_m"] - s.cable_eye["termination_thickness_m"]) / 2.0
    web_side = (s.webbing_eye["gap_m"] - s.webbing_eye["webbing_width_m"]) / 2.0
    flange_center_edge = s.flange["plate_side_m"] / 2.0 - s.flange["bolt_pattern_halfspacing_m"]
    flange_spacing = 2.0 * s.flange["bolt_pattern_halfspacing_m"]
    return {
        "cable_pin_hole_clearance_range_m": [cable_min_hole - s.cable_eye["pin_diameter_m"], cable_max_hole - s.cable_eye["pin_diameter_m"]],
        "webbing_bar_hole_clearance_range_m": [web_min_hole - s.webbing_eye["pin_diameter_m"], web_max_hole - s.webbing_eye["pin_diameter_m"]],
        "cable_each_side_assembly_clearance_m": cable_side,
        "webbing_each_side_assembly_clearance_m": web_side,
        "flange_center_edge_ratio": flange_center_edge / s.flange["bolt_hole_m"],
        "flange_center_spacing_ratio": flange_spacing / s.flange["bolt_hole_m"],
        "flange_tool_radial_clearance_m": flange_center_edge - s.flange["bolt_diameter_m"] / 2.0,
        "assembly_sequence": list(s.assembly_sequence),
    }


def _mass_audit(s: Scenario, geometry: dict[str, Any], section: dict[str, float]) -> dict[str, float]:
    tube_length = sum(body3d.norm(body3d.sub(tuple(row["end_world_m"]), tuple(row["start_world_m"]))) for row in geometry["members"])
    tube_mass = tube_length * section["mass_per_length_kg_m"]
    flange_mass = 4.0 * s.flange["plate_side_m"] ** 2 * s.flange["plate_thickness_m"] * s.density_kg_m3
    cable_lug_mass = 4.0 * s.cable_eye["lug_width_m"] * (2.0 * s.cable_eye["edge_distance_m"]) * s.cable_eye["lug_plate_m"] * s.density_kg_m3
    web_lug_mass = 16.0 * s.webbing_eye["lug_width_m"] * (2.0 * s.webbing_eye["edge_distance_m"]) * s.webbing_eye["lug_plate_m"] * s.density_kg_m3
    cable_pin_mass = 2.0 * math.pi * (s.cable_eye["pin_diameter_m"] / 2.0) ** 2 * (s.cable_eye["gap_m"] + 2.0 * s.cable_eye["lug_plate_m"]) * s.density_kg_m3
    web_pin_mass = 8.0 * math.pi * (s.webbing_eye["pin_diameter_m"] / 2.0) ** 2 * (s.webbing_eye["gap_m"] + 2.0 * s.webbing_eye["lug_plate_m"]) * s.density_kg_m3
    total = tube_mass + flange_mass + cable_lug_mass + web_lug_mass + cable_pin_mass + web_pin_mass
    return {
        "tube_length_m": tube_length, "tube_mass_kg": tube_mass, "flange_plate_mass_kg": flange_mass,
        "cable_lug_mass_kg": cable_lug_mass, "webbing_lug_mass_kg": web_lug_mass,
        "pin_mass_kg": cable_pin_mass + web_pin_mass, "estimated_modeled_hardware_mass_kg": total,
    }


def analyze(s: Scenario) -> tuple[dict[str, Any], dict[str, bool]]:
    runtime_before = deepcopy(s.parent_checkpoint["runtime"])
    parent_audit, parent_acceptance = s09b1.analyze(s.parent)
    stage09a_audit, scene, _ = s09b1.s09a.analyze(s.parent.stage09a)
    state, checkpoint_error = s09b1.s09a._load_checkpoint_runtime(s.parent.stage09a)
    line_states = i22c._line_states(s.parent.stage09a.i22c, state)
    geometry = _hardware_geometry(s, scene, halfspan_m=s.halfspan_m)
    load_campaign = _load_campaign(s, scene, line_states)
    manufacturing = _manufacturing_campaign(s, scene, line_states, load_campaign["worst_case"])
    clearance = _clearance_campaign(s, scene)
    assembly = _assembly_audit(s)
    nominal = load_campaign["nominal_result"]
    mass = _mass_audit(s, geometry, nominal["section"])
    runtime_after = deepcopy(s.parent_checkpoint["runtime"])
    maximum_force_residual = max(row["external_force_residual_n"] for row in load_campaign["rows"])
    maximum_moment_residual = max(row["external_moment_residual_n_m"] for row in load_campaign["rows"])
    maximum_support_force = max(row["support_force_resultant_n"] for row in load_campaign["rows"])
    maximum_support_moment = max(row["support_moment_resultant_n_m"] for row in load_campaign["rows"])
    interface_util = max(manufacturing["maximum_cable_interface_utilization"], manufacturing["maximum_webbing_interface_utilization"])
    minimum_term_margin = min(
        manufacturing["minimum_cable_termination_capacity_margin"],
        manufacturing["minimum_webbing_termination_capacity_margin"],
    )
    minimum_clearance = min(
        assembly["cable_pin_hole_clearance_range_m"][0],
        assembly["webbing_bar_hole_clearance_range_m"][0],
    )
    maximum_clearance = max(
        assembly["cable_pin_hole_clearance_range_m"][1],
        assembly["webbing_bar_hole_clearance_range_m"][1],
    )
    g = s.gates
    audit = {
        "parent_checkpoint_import_error": checkpoint_error,
        "parent_acceptance_all_true": all(parent_acceptance.values()),
        "parent_runtime_state_changed": i22c._numeric_mismatch(runtime_before, runtime_after) != 0.0,
        "parent_state_advanced": parent_audit["runtime_state_changed"] or stage09a_audit["state_advanced"],
        "absolute_time_before_s": s.parent_checkpoint["absolute_time_s"],
        "absolute_time_after_s": s.parent_checkpoint["absolute_time_s"],
        "measurement_count": s.measurement_count,
        "measurement_source_counts": s.measurement_source_counts,
        "geometry": {
            "center_world_m": list(geometry["center_world_m"]),
            "orientation_world": list(geometry["orientation_world"]),
            "body_proxies": deepcopy(scene["body_proxies"]),
            "nodes_world_m": {name: list(value) for name, value in geometry["nodes_world_m"].items()},
            "members": [
                {**row, "start_world_m": list(row["start_world_m"]), "end_world_m": list(row["end_world_m"])}
                for row in geometry["members"]
            ],
        },
        "section": nominal["section"], "mass": mass,
        "nominal": {
            "member_screen": nominal["member_screen"], "weld_screen": nominal["weld_screen"],
            "flange_screen": nominal["flange_screen"], "maximum_displacement_m": nominal["beam"]["maximum_displacement_m"],
            "maximum_cable_load_n": nominal["load_audit"]["maximum_cable_load_n"],
            "maximum_webbing_load_n": nominal["load_audit"]["maximum_webbing_load_n"],
        },
        "load_campaign": load_campaign, "manufacturing_campaign": manufacturing,
        "clearance_campaign": clearance, "assembly": assembly,
        "maximum_external_force_residual_n": maximum_force_residual,
        "maximum_external_moment_residual_n_m": maximum_moment_residual,
        "maximum_artificial_support_reaction_n": maximum_support_force,
        "maximum_artificial_support_reaction_n_m": maximum_support_moment,
        "maximum_interface_utilization": interface_util,
        "minimum_termination_capacity_margin": minimum_term_margin,
        "minimum_pin_hole_clearance_m": minimum_clearance,
        "maximum_pin_hole_clearance_m": maximum_clearance,
        "connector_geometry_changed": True,
        "upstream_motion_revalidation_required": True,
        "fatigue_semantics": "nominal zero-to-maximum operational member stress range versus an editable provisional reference; weld-toe hot-spot fatigue is not validated",
    }
    acceptance = {
        "sealed_stage09b1_dependency_is_fresh_field_exact_and_passed": (
            checkpoint_error <= g["maximum_checkpoint_import_error"] and audit["parent_acceptance_all_true"]
        ),
        "static_gate_does_not_advance_or_change_parent_runtime": (
            not audit["parent_runtime_state_changed"] and not audit["parent_state_advanced"]
            and audit["absolute_time_before_s"] == audit["absolute_time_after_s"]
        ),
        "all_numeric_hardware_inputs_have_declared_provenance": (
            s.measurement_count > 0 and sum(s.measurement_source_counts.values()) == s.measurement_count
        ),
        "free_body_loads_and_artificial_support_reactions_close": (
            maximum_force_residual <= g["maximum_nodal_force_residual_n"]
            and maximum_moment_residual <= g["maximum_nodal_moment_residual_n_m"]
            and maximum_support_force <= g["maximum_artificial_support_reaction_n"]
            and maximum_support_moment <= g["maximum_artificial_support_reaction_n_m"]
        ),
        "member_nominal_yield_and_euler_buckling_screens_pass": (
            manufacturing["maximum_member_yield_utilization"] <= g["maximum_member_yield_utilization"]
            and manufacturing["maximum_member_buckling_utilization"] <= g["maximum_member_buckling_utilization"]
        ),
        "operational_nominal_member_and_weld_group_fatigue_range_screens_pass": (
            load_campaign["nominal_fatigue_utilization"] <= g["maximum_nominal_fatigue_utilization"]
            and "not validated" in audit["fatigue_semantics"]
        ),
        "continuous_perimeter_weld_group_screen_passes": (
            manufacturing["maximum_weld_utilization"] <= g["maximum_weld_utilization"]
        ),
        "removable_crossbar_flange_bolt_and_plate_screen_passes": (
            manufacturing["maximum_flange_utilization"] <= g["maximum_flange_bolt_utilization"]
            and assembly["flange_center_edge_ratio"] >= s.flange["minimum_edge_ratio"]
            and assembly["flange_center_spacing_ratio"] >= s.flange["minimum_spacing_ratio"]
        ),
        "cable_and_webbing_pin_lug_screens_pass": interface_util <= g["maximum_lug_pin_utilization"],
        "termination_capacity_inputs_have_development_headroom": minimum_term_margin >= g["minimum_termination_capacity_margin"],
        "elastic_deflection_stays_inside_development_limit": manufacturing["maximum_displacement_m"] <= g["maximum_elastic_displacement_m"],
        "fit_geometry_and_fabrication_clearance_sweep_passes": (
            clearance["case_count"] == int(g["required_clearance_cases"])
            and clearance["minimum_member_body_clearance_m"] >= g["minimum_member_body_clearance_m"]
            and clearance["minimum_interface_body_clearance_m"] >= g["minimum_interface_body_clearance_m"]
        ),
        "pin_hole_clearances_and_interface_gaps_are_assemblable": (
            minimum_clearance >= g["minimum_pin_hole_diametral_clearance_m"]
            and maximum_clearance <= g["maximum_pin_hole_diametral_clearance_m"]
            and assembly["cable_each_side_assembly_clearance_m"] >= s.cable_eye["side_clearance_m"]
            and assembly["webbing_each_side_assembly_clearance_m"] >= s.webbing_eye["side_clearance_m"]
            and assembly["flange_tool_radial_clearance_m"] >= s.tool_clearance_m
        ),
        "load_and_manufacturing_campaigns_are_complete": (
            load_campaign["case_count"] == int(g["required_load_cases"])
            and manufacturing["case_count"] == int(g["required_manufacturing_cases"])
        ),
        "connector_relocation_remains_explicit_and_old_motion_stays_stale": (
            audit["connector_geometry_changed"] and audit["upstream_motion_revalidation_required"]
        ),
        "hardware_prediction_motion_support_release_and_human_use_remain_prohibited": (
            s.parent_checkpoint["hardware_predictive"] is False
            and s.parent_checkpoint["motion_authorized"] is False
            and s.parent_checkpoint["support_release_authorized"] is False
            and len(s.not_modeled) >= 8
        ),
    }
    return audit, acceptance


def seal_checkpoint(s: Scenario, audit: dict[str, Any], acceptance: dict[str, bool]) -> dict[str, Any] | None:
    if not acceptance or not all(acceptance.values()):
        return None
    document = {
        "schema_version": 1,
        "status": "STAGE_09B2_STATIC_YOKE_HARDWARE_SCREEN_PASSED",
        "acceptance_evaluated": True,
        "hardware_predictive": False,
        "motion_authorized": False,
        "support_release_authorized": False,
        "absolute_time_s": s.parent_checkpoint["absolute_time_s"],
        "connector_geometry_changed": True,
        "upstream_motion_revalidation_required": True,
        "provenance": {
            "scenario_sha256": _sha(s.source_path), "model_sha256": _sha(Path(__file__).resolve()),
            "input_stage09b1_scenario_sha256": _sha(s.parent_scenario_path),
            "input_stage09b1_model_sha256": _sha(s.parent_model_path),
            "input_stage09b1_checkpoint_sha256": _sha(s.parent_checkpoint_path),
            "input_stage09b1_integrity_sha256": s.parent_checkpoint["integrity_sha256"],
        },
        "supports": deepcopy(s.parent_checkpoint["supports"]),
        "runtime": deepcopy(s.parent_checkpoint["runtime"]),
        "hardware_summary": {
            "topology": "two welded 25x25x2 mm S355J2H side frames plus removable front/rear four-M8 flange crossbars",
            "cable_eye_halfspan_m": s.halfspan_m,
            "estimated_modeled_hardware_mass_kg": audit["mass"]["estimated_modeled_hardware_mass_kg"],
            "maximum_development_cable_load_n": audit["load_campaign"]["maximum_cable_load_n"],
            "maximum_development_webbing_load_n": audit["load_campaign"]["maximum_webbing_load_n"],
            "maximum_member_yield_utilization": audit["manufacturing_campaign"]["maximum_member_yield_utilization"],
            "maximum_member_buckling_utilization": audit["manufacturing_campaign"]["maximum_member_buckling_utilization"],
            "maximum_weld_utilization": audit["manufacturing_campaign"]["maximum_weld_utilization"],
            "maximum_flange_utilization": audit["manufacturing_campaign"]["maximum_flange_utilization"],
            "maximum_interface_utilization": audit["maximum_interface_utilization"],
            "minimum_member_body_clearance_m": audit["clearance_campaign"]["minimum_member_body_clearance_m"],
            "minimum_interface_body_clearance_m": audit["clearance_campaign"]["minimum_interface_body_clearance_m"],
        },
        "acceptance": deepcopy(acceptance), "not_modeled": list(s.not_modeled),
    }
    document["integrity_sha256"] = _integrity(document)
    return document
