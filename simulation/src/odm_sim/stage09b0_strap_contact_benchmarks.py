"""Stage 9B-0: hand-solvable strap and body-contact component benchmarks.

The sealed Stage 9A body/runtime is read but never advanced.  These component
laws must pass before they are assembled into the routed 3D harness in 9B-1.
Pressure is a descriptive model output only; no biomechanical limit is encoded.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from . import stage08a_multibody_3d as body3d
from . import stage09a_harness_geometry_3d as s09a


Vec3 = body3d.Vec3


class Stage09B0Error(ValueError):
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
class LoadSharingCase:
    name: str
    left_axial_rigidity_scale: float
    right_axial_rigidity_scale: float
    right_extra_slack_m: float


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    source_path: Path
    stage09a_scenario_path: Path
    stage09a_model_path: Path
    checkpoint_path: Path
    stage09a: s09a.Scenario
    checkpoint: dict[str, Any]
    sources: dict[str, dict[str, Any]]
    reference_length_m: float
    width_m: float
    thickness_m: float
    axial_rigidity_n: float
    axial_damping_n_s_per_m: float
    linear_density_kg_per_m: float
    effective_mass_kg: float
    ramp_duration_s: float
    duration_s: float
    dt_s: float
    output_interval_s: float
    branch_reference_length_m: float
    load_sharing_cases: tuple[LoadSharingCase, ...]
    friction_wrap_rad: float
    friction_coefficient: float
    stick_tail_tension_n: float
    slip_tail_tension_n: float
    contact_radius_m: float
    contact_wrap_rad: float
    foundation_modulus_pa_per_m: float
    mesh_counts: tuple[int, ...]
    pressure_semantics: str
    gates: dict[str, float]
    not_modeled: tuple[str, ...]
    measurement_count: int
    measurement_source_counts: dict[str, int]


def _measurement(
    item: Any,
    unit: str,
    sources: dict[str, dict[str, Any]],
    counts: dict[str, int],
) -> float:
    if not isinstance(item, dict) or item.get("unit") != unit:
        raise Stage09B0Error(f"measurement must use {unit!r}")
    source = str(item.get("source", ""))
    if source not in sources:
        raise Stage09B0Error(f"measurement cites unknown source {source!r}")
    try:
        value = float(item["value"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage09B0Error("measurement must contain a numeric value") from exc
    if not math.isfinite(value):
        raise Stage09B0Error("measurement values must be finite")
    counts[source] += 1
    return value


def load_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("hardware_predictive") is not False:
        raise Stage09B0Error("Stage 9B-0 requires schema 1 and hardware_predictive=false")
    if data.get("motion_authorized") is not False:
        raise Stage09B0Error("Stage 9B-0 cannot authorize body motion")
    sources = data.get("sources", {})
    if not sources or any(
        not isinstance(row, dict) or not row.get("type") or not row.get("confidence") or not row.get("reference")
        for row in sources.values()
    ):
        raise Stage09B0Error("every source needs type, confidence and reference")

    root = source.parent.parent
    dependencies = data["dependencies"]
    parent_scenario_path = _resolve(root, dependencies["stage_09a_scenario"])
    parent_model_path = _resolve(root, dependencies["stage_09a_model"])
    checkpoint_path = _resolve(root, dependencies["stage_09a_checkpoint"])
    parent = s09a.load_scenario(parent_scenario_path)
    checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    if checkpoint.get("status") != "STAGE_09A_PARAMETERIZED_HARNESS_GEOMETRY_PASSED":
        raise Stage09B0Error("Stage 9B-0 requires the sealed Stage 9A checkpoint")
    if checkpoint.get("acceptance_evaluated") is not True or not all(checkpoint.get("acceptance", {}).values()):
        raise Stage09B0Error("Stage 9A acceptance is incomplete")
    if checkpoint.get("integrity_sha256") != s09a._integrity(checkpoint):
        raise Stage09B0Error("Stage 9A checkpoint integrity hash mismatch")
    provenance = checkpoint.get("provenance", {})
    if provenance.get("scenario_sha256") != _sha(parent_scenario_path):
        raise Stage09B0Error("Stage 9A scenario provenance is stale")
    if provenance.get("model_sha256") != _sha(parent_model_path):
        raise Stage09B0Error("Stage 9A model provenance is stale")
    if checkpoint.get("motion_authorized") is not False or checkpoint.get("support_release_authorized") is not False:
        raise Stage09B0Error("Stage 9A boundary must prohibit motion and support release")

    counts = {name: 0 for name in sources}
    m = lambda item, unit: _measurement(item, unit, sources, counts)
    webbing = data["webbing"]
    dynamic = data["dynamic_benchmark"]
    sharing = data["parallel_load_sharing"]
    friction = data["friction_wrap"]
    contact = data["circular_contact_benchmark"]
    cases = tuple(
        LoadSharingCase(
            str(name), float(row["left_axial_rigidity_scale"]),
            float(row["right_axial_rigidity_scale"]), float(row["right_extra_slack_m"]),
        )
        for name, row in sharing["cases"].items()
    )
    mesh_counts = tuple(int(value) for value in contact["mesh_segment_counts"])
    scenario = Scenario(
        scenario_id=str(data["scenario_id"]), source_path=source,
        stage09a_scenario_path=parent_scenario_path, stage09a_model_path=parent_model_path,
        checkpoint_path=checkpoint_path, stage09a=parent, checkpoint=checkpoint, sources=sources,
        reference_length_m=m(webbing["reference_length"], "m"),
        width_m=m(webbing["width"], "m"), thickness_m=m(webbing["thickness"], "m"),
        axial_rigidity_n=m(webbing["axial_rigidity"], "N"),
        axial_damping_n_s_per_m=m(webbing["axial_damping"], "N_s_per_m"),
        linear_density_kg_per_m=m(webbing["linear_density"], "kg_per_m"),
        effective_mass_kg=m(dynamic["effective_mass"], "kg"),
        ramp_duration_s=m(dynamic["load_ramp_duration"], "s"),
        duration_s=m(dynamic["duration"], "s"), dt_s=m(dynamic["time_step"], "s"),
        output_interval_s=m(dynamic["output_interval"], "s"),
        branch_reference_length_m=m(sharing["branch_reference_length"], "m"),
        load_sharing_cases=cases, friction_wrap_rad=m(friction["wrap_angle"], "rad"),
        friction_coefficient=m(friction["friction_coefficient"], "ratio"),
        stick_tail_tension_n=m(friction["stick_tail_tension"], "N"),
        slip_tail_tension_n=m(friction["slip_tail_tension"], "N"),
        contact_radius_m=m(contact["body_proxy_radius"], "m"),
        contact_wrap_rad=m(contact["wrap_angle"], "rad"),
        foundation_modulus_pa_per_m=m(contact["foundation_modulus"], "Pa_per_m"),
        mesh_counts=mesh_counts, pressure_semantics=str(contact["pressure_output_semantics"]),
        gates={str(name): float(value) for name, value in data["development_gates"].items()},
        not_modeled=tuple(str(value) for value in data["not_modeled"]),
        measurement_count=sum(counts.values()), measurement_source_counts=counts,
    )
    positives = (
        scenario.reference_length_m, scenario.width_m, scenario.thickness_m,
        scenario.axial_rigidity_n, scenario.effective_mass_kg, scenario.ramp_duration_s,
        scenario.duration_s, scenario.dt_s, scenario.output_interval_s,
        scenario.branch_reference_length_m, scenario.contact_radius_m,
        scenario.contact_wrap_rad, scenario.foundation_modulus_pa_per_m,
        scenario.stick_tail_tension_n, scenario.slip_tail_tension_n,
    )
    nonnegative = (scenario.axial_damping_n_s_per_m, scenario.linear_density_kg_per_m, scenario.friction_coefficient)
    if not all(math.isfinite(value) for value in positives + nonnegative + tuple(scenario.gates.values())):
        raise Stage09B0Error("all Stage 9B-0 inputs must be finite")
    if min(positives) <= 0.0 or min(nonnegative) < 0.0:
        raise Stage09B0Error("positive geometry/load inputs and nonnegative damping/friction are required")
    if scenario.ramp_duration_s >= scenario.duration_s:
        raise Stage09B0Error("load ramp must end before the benchmark duration")
    for period in (scenario.output_interval_s, scenario.duration_s, scenario.ramp_duration_s):
        ratio = period / scenario.dt_s
        if ratio < 1.0 or abs(ratio - round(ratio)) > 1e-10:
            raise Stage09B0Error("time step must divide ramp, output and duration")
    if len(mesh_counts) < 3 or tuple(sorted(set(mesh_counts))) != mesh_counts:
        raise Stage09B0Error("contact meshes must be unique and strictly increasing")
    if any(count < 4 or count % 2 for count in mesh_counts):
        raise Stage09B0Error("contact meshes must be even and contain at least four segments")
    if not cases:
        raise Stage09B0Error("parallel load-sharing cases are required")
    for case in cases:
        values = (case.left_axial_rigidity_scale, case.right_axial_rigidity_scale, case.right_extra_slack_m)
        if not all(math.isfinite(value) for value in values) or min(values[:2]) <= 0.0 or values[2] < 0.0:
            raise Stage09B0Error("load-sharing stiffness scales must be positive and slack nonnegative")
    if "no_injury" not in scenario.pressure_semantics:
        raise Stage09B0Error("pressure semantics must explicitly prohibit an injury criterion")
    return scenario


def unilateral_strap_force_n(
    axial_rigidity_n: float,
    reference_length_m: float,
    damping_n_s_per_m: float,
    extension_m: float,
    extension_rate_m_per_s: float,
) -> float:
    if axial_rigidity_n <= 0.0 or reference_length_m <= 0.0 or damping_n_s_per_m < 0.0:
        raise Stage09B0Error("invalid unilateral strap parameters")
    values = (extension_m, extension_rate_m_per_s)
    if not all(math.isfinite(value) for value in values):
        raise Stage09B0Error("strap state must be finite")
    if extension_m <= 0.0:
        return 0.0
    return max(0.0, axial_rigidity_n * extension_m / reference_length_m + damping_n_s_per_m * extension_rate_m_per_s)


def _smoothstep(value: float) -> float:
    x = max(0.0, min(1.0, value))
    return x * x * (3.0 - 2.0 * x)


def simulate_dynamic_strap(s: Scenario, target_load_n: float, *, dt_s: float | None = None) -> dict[str, Any]:
    if target_load_n < 0.0 or not math.isfinite(target_load_n):
        raise Stage09B0Error("dynamic target load must be finite and nonnegative")
    dt = s.dt_s if dt_s is None else float(dt_s)
    for period in (s.output_interval_s, s.duration_s, s.ramp_duration_s):
        ratio = period / dt
        if ratio < 1.0 or abs(ratio - round(ratio)) > 1e-9:
            raise Stage09B0Error("selected time step must divide all benchmark periods")
    k = s.axial_rigidity_n / s.reference_length_m

    def rhs(t: float, y: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
        extension, speed, _work, _dissipation = y
        applied = target_load_n * _smoothstep(t / s.ramp_duration_s)
        tension = unilateral_strap_force_n(
            s.axial_rigidity_n, s.reference_length_m, s.axial_damping_n_s_per_m,
            extension, speed,
        )
        damping_power = s.axial_damping_n_s_per_m * speed * speed if extension > 0.0 and tension > 0.0 else 0.0
        return speed, (applied - tension) / s.effective_mass_kg, applied * speed, damping_power

    def step(t: float, y: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
        k1 = rhs(t, y)
        y2 = tuple(y[i] + 0.5 * dt * k1[i] for i in range(4))
        k2 = rhs(t + 0.5 * dt, y2)
        y3 = tuple(y[i] + 0.5 * dt * k2[i] for i in range(4))
        k3 = rhs(t + 0.5 * dt, y3)
        y4 = tuple(y[i] + dt * k3[i] for i in range(4))
        k4 = rhs(t + dt, y4)
        return tuple(y[i] + dt * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]) / 6.0 for i in range(4))

    state = (0.0, 0.0, 0.0, 0.0)
    samples: list[dict[str, float]] = []
    output_stride = round(s.output_interval_s / dt)
    steps = round(s.duration_s / dt)
    maximum_tension = 0.0
    maximum_extension = 0.0
    maximum_energy_residual = 0.0
    for index in range(steps + 1):
        t = index * dt
        extension, speed, external_work, damping_energy = state
        applied = target_load_n * _smoothstep(t / s.ramp_duration_s)
        tension = unilateral_strap_force_n(
            s.axial_rigidity_n, s.reference_length_m, s.axial_damping_n_s_per_m,
            extension, speed,
        )
        kinetic = 0.5 * s.effective_mass_kg * speed * speed
        strain = 0.5 * k * max(0.0, extension) ** 2
        residual = kinetic + strain + damping_energy - external_work
        maximum_tension = max(maximum_tension, tension)
        maximum_extension = max(maximum_extension, extension)
        maximum_energy_residual = max(maximum_energy_residual, abs(residual))
        if index % output_stride == 0 or index == steps:
            samples.append({
                "time_s": t, "applied_load_n": applied, "extension_m": extension,
                "speed_m_per_s": speed, "strap_tension_n": tension,
                "kinetic_energy_j": kinetic, "strain_energy_j": strain,
                "damping_energy_j": damping_energy, "external_work_j": external_work,
                "energy_residual_j": residual,
            })
        if index < steps:
            state = step(t, state)
    expected = target_load_n / k if target_load_n > 0.0 else 0.0
    return {
        "target_load_n": target_load_n, "dt_s": dt, "samples": samples,
        "expected_static_extension_m": expected, "final_extension_m": state[0],
        "final_extension_error_m": abs(state[0] - expected),
        "final_speed_m_per_s": state[1], "maximum_extension_m": maximum_extension,
        "maximum_tension_n": maximum_tension, "maximum_energy_residual_j": maximum_energy_residual,
        "minimum_sampled_tension_n": min(row["strap_tension_n"] for row in samples),
    }


def solve_parallel_load_sharing(
    total_load_n: float,
    branch_stiffnesses_n_per_m: tuple[float, ...],
    branch_slacks_m: tuple[float, ...],
) -> dict[str, Any]:
    if total_load_n < 0.0 or not math.isfinite(total_load_n):
        raise Stage09B0Error("parallel total load must be finite and nonnegative")
    if not branch_stiffnesses_n_per_m or len(branch_stiffnesses_n_per_m) != len(branch_slacks_m):
        raise Stage09B0Error("parallel branches need matching stiffness and slack arrays")
    if min(branch_stiffnesses_n_per_m) <= 0.0 or min(branch_slacks_m) < 0.0:
        raise Stage09B0Error("branch stiffness must be positive and slack nonnegative")
    if total_load_n == 0.0:
        displacement = 0.0
    else:
        low = 0.0
        high = max(branch_slacks_m) + total_load_n / min(branch_stiffnesses_n_per_m) + 1.0
        for _ in range(120):
            mid = 0.5 * (low + high)
            force = sum(k * max(0.0, mid - slack) for k, slack in zip(branch_stiffnesses_n_per_m, branch_slacks_m, strict=True))
            if force < total_load_n:
                low = mid
            else:
                high = mid
        displacement = 0.5 * (low + high)
    forces = tuple(
        k * max(0.0, displacement - slack)
        for k, slack in zip(branch_stiffnesses_n_per_m, branch_slacks_m, strict=True)
    )
    return {
        "total_load_n": total_load_n, "common_displacement_m": displacement,
        "branch_forces_n": list(forces), "force_closure_n": abs(sum(forces) - total_load_n),
        "active_branches": [force > 1e-12 for force in forces],
    }


def direct_two_branch_feasibility(
    connector_world_m: Vec3,
    upper_anchor_world_m: Vec3,
    lower_anchor_world_m: Vec3,
    external_force_world_n: Vec3,
) -> dict[str, Any]:
    """Best nonnegative two-tension equilibrium residual at a free connector."""
    upper_direction = body3d.unit(body3d.sub(upper_anchor_world_m, connector_world_m))
    lower_direction = body3d.unit(body3d.sub(lower_anchor_world_m, connector_world_m))
    target = body3d.scale(external_force_world_n, -1.0)
    correlation = body3d.dot(upper_direction, lower_direction)
    determinant = 1.0 - correlation * correlation
    candidates: list[tuple[float, float]] = [(0.0, 0.0)]
    if determinant > 1e-12:
        rhs_u = body3d.dot(upper_direction, target)
        rhs_l = body3d.dot(lower_direction, target)
        upper = (rhs_u - correlation * rhs_l) / determinant
        lower = (rhs_l - correlation * rhs_u) / determinant
        if upper >= 0.0 and lower >= 0.0:
            candidates.append((upper, lower))
    candidates.extend([
        (max(0.0, body3d.dot(upper_direction, target)), 0.0),
        (0.0, max(0.0, body3d.dot(lower_direction, target))),
    ])

    def residual(pair: tuple[float, float]) -> Vec3:
        reaction = body3d.add(body3d.scale(upper_direction, pair[0]), body3d.scale(lower_direction, pair[1]))
        return body3d.sub(reaction, target)

    best = min(candidates, key=lambda pair: body3d.norm(residual(pair)))
    best_residual = residual(best)
    force_norm = body3d.norm(external_force_world_n)
    return {
        "upper_direction": list(upper_direction), "lower_direction": list(lower_direction),
        "best_upper_tension_n": best[0], "best_lower_tension_n": best[1],
        "residual_force_n": list(best_residual), "residual_norm_n": body3d.norm(best_residual),
        "relative_residual": body3d.norm(best_residual) / max(force_norm, 1e-30),
        "branch_direction_dot_product": correlation,
    }


def friction_wrap_transfer(demand_high_n: float, tail_tension_n: float, mu: float, wrap_rad: float) -> dict[str, Any]:
    values = (demand_high_n, tail_tension_n, mu, wrap_rad)
    if not all(math.isfinite(value) for value in values) or min(values) < 0.0:
        raise Stage09B0Error("friction-wrap inputs must be finite and nonnegative")
    capacity = tail_tension_n * math.exp(mu * wrap_rad)
    transferred = min(demand_high_n, capacity)
    return {
        "demand_high_n": demand_high_n, "tail_tension_n": tail_tension_n,
        "capacity_high_n": capacity, "transferred_high_n": transferred,
        "unsupported_load_n": demand_high_n - transferred,
        "state": "STICK" if demand_high_n <= capacity else "SLIP",
        "capacity_identity_error_n": abs(capacity - tail_tension_n * math.exp(mu * wrap_rad)),
    }


def circular_contact(s: Scenario, tension_n: float, segments: int) -> dict[str, Any]:
    if tension_n < 0.0 or not math.isfinite(tension_n) or segments < 1:
        raise Stage09B0Error("contact tension and segment count are invalid")
    pressure = tension_n / (s.contact_radius_m * s.width_m)
    penetration = pressure / s.foundation_modulus_pa_per_m
    delta = s.contact_wrap_rad / segments
    start = -0.5 * s.contact_wrap_rad
    force = (0.0, 0.0, 0.0)
    rows: list[dict[str, Any]] = []
    for index in range(segments):
        angle = start + (index + 0.5) * delta
        normal = (math.cos(angle), math.sin(angle), 0.0)
        magnitude = pressure * s.width_m * s.contact_radius_m * delta
        contribution = body3d.scale(normal, magnitude)
        force = body3d.add(force, contribution)
        rows.append({"angle_rad": angle, "pressure_pa": pressure, "force_n": list(contribution)})
    analytic = (2.0 * tension_n * math.sin(0.5 * s.contact_wrap_rad), 0.0, 0.0)
    error = body3d.norm(body3d.sub(force, analytic))
    analytic_norm = max(body3d.norm(analytic), 1e-30)
    return {
        "segments": segments, "pressure_pa": pressure, "penetration_m": penetration,
        "contact_area_m2": s.width_m * s.contact_radius_m * s.contact_wrap_rad,
        "discrete_resultant_n": list(force), "analytic_resultant_n": list(analytic),
        "resultant_error_n": error, "resultant_relative_error": error / analytic_norm,
        "pressure_identity_error_pa": abs(pressure - tension_n / (s.contact_radius_m * s.width_m)),
        "segment_rows": rows,
    }


def _target_load(s: Scenario) -> tuple[float, dict[str, Any], float]:
    audit, _scene, acceptance = s09a.analyze(s.stage09a)
    if not all(acceptance.values()):
        raise Stage09B0Error("fresh Stage 9A analysis no longer passes")
    sides = audit["load_mapping"]["sides"]
    target = 0.5 * (float(sides["left"]["tension_n"]) + float(sides["right"]["tension_n"]))
    checkpoint_error = s09a.i22c._numeric_mismatch(s.checkpoint["runtime"], s.stage09a.checkpoint["runtime"])
    return target, audit, checkpoint_error


def analyze(s: Scenario) -> tuple[dict[str, Any], dict[str, bool]]:
    runtime_before = deepcopy(s.checkpoint["runtime"])
    target, parent_audit, checkpoint_error = _target_load(s)
    _parent_fresh_audit, parent_scene, _parent_acceptance = s09a.analyze(s.stage09a)
    k = s.axial_rigidity_n / s.reference_length_m
    static_extension = target / k
    static_force = unilateral_strap_force_n(s.axial_rigidity_n, s.reference_length_m, 0.0, static_extension, 0.0)
    dynamic = simulate_dynamic_strap(s, target)
    dynamic_fine = simulate_dynamic_strap(s, target, dt_s=0.5 * s.dt_s)
    branch_k = s.axial_rigidity_n / s.branch_reference_length_m
    sharing: dict[str, Any] = {}
    for case in s.load_sharing_cases:
        sharing[case.name] = solve_parallel_load_sharing(
            target,
            (branch_k * case.left_axial_rigidity_scale, branch_k * case.right_axial_rigidity_scale),
            (0.0, case.right_extra_slack_m),
        )
    friction = {
        "stick_case": friction_wrap_transfer(target, s.stick_tail_tension_n, s.friction_coefficient, s.friction_wrap_rad),
        "slip_case": friction_wrap_transfer(target, s.slip_tail_tension_n, s.friction_coefficient, s.friction_wrap_rad),
        "zero_friction_case": friction_wrap_transfer(target, s.slip_tail_tension_n, 0.0, s.friction_wrap_rad),
    }
    contacts = {str(count): circular_contact(s, target, count) for count in s.mesh_counts}
    errors = [contacts[str(count)]["resultant_error_n"] for count in s.mesh_counts]
    ratios = [errors[index] / errors[index + 1] for index in range(len(errors) - 1)]
    finest = contacts[str(s.mesh_counts[-1])]
    rotation_q = body3d.quat_normalize((0.83, -0.21, 0.31, 0.39))
    rotated_discrete = body3d.rotate(rotation_q, tuple(finest["discrete_resultant_n"]))
    resummed_rotated = (0.0, 0.0, 0.0)
    for row in finest["segment_rows"]:
        resummed_rotated = body3d.add(resummed_rotated, body3d.rotate(rotation_q, tuple(row["force_n"])))
    rotation_error = body3d.norm(body3d.sub(rotated_discrete, resummed_rotated))
    direct_bridles = {
        side: direct_two_branch_feasibility(
            tuple(parent_scene["nodes_world_m"][path.connector_node]),
            tuple(parent_scene["nodes_world_m"][path.upper_node]),
            tuple(parent_scene["nodes_world_m"][path.lower_node]),
            tuple(parent_audit["load_mapping"]["sides"][side]["force_world_n"]),
        )
        for side, path in s.stage09a.load_paths.items()
    }
    audit = {
        "target_load_n": target, "stage09a_checkpoint_import_error": checkpoint_error,
        "runtime_state_changed": runtime_before != s.checkpoint["runtime"],
        "parent_stage09a_state_advanced": parent_audit["state_advanced"],
        "measurement_count": s.measurement_count, "measurement_source_counts": s.measurement_source_counts,
        "unilateral_examples": {
            "compression_force_n": unilateral_strap_force_n(s.axial_rigidity_n, s.reference_length_m, s.axial_damping_n_s_per_m, -0.01, 1.0),
            "zero_extension_force_n": unilateral_strap_force_n(s.axial_rigidity_n, s.reference_length_m, s.axial_damping_n_s_per_m, 0.0, 1.0),
            "tension_force_n": static_force,
        },
        "static": {
            "stiffness_n_per_m": k, "analytic_extension_m": static_extension,
            "implemented_force_n": static_force, "extension_error_m": abs(static_force / k - static_extension),
        },
        "dynamic": dynamic,
        "convergence": {
            "coarse_dt_s": s.dt_s, "fine_dt_s": 0.5 * s.dt_s,
            "final_extension_difference_m": abs(dynamic["final_extension_m"] - dynamic_fine["final_extension_m"]),
            "fine_final_extension_m": dynamic_fine["final_extension_m"],
        },
        "parallel_load_sharing": sharing, "friction_wrap": friction,
        "direct_two_branch_bridle_feasibility": direct_bridles,
        "contact": {
            "meshes": contacts, "refinement_error_ratios": ratios,
            "finest_relative_error": finest["resultant_relative_error"],
            "pressure_pa": finest["pressure_pa"], "penetration_m": finest["penetration_m"],
            "contact_area_m2": finest["contact_area_m2"],
            "rotation_covariance_error_n": rotation_error,
            "pressure_semantics": s.pressure_semantics,
        },
    }
    g = s.gates
    equal = sharing["equal_branches"]
    loose2 = sharing["right_2mm_loose"]
    loose10 = sharing["right_10mm_loose"]
    half = sharing["right_half_stiffness"]
    acceptance = {
        "sealed_stage09a_checkpoint_is_fresh_and_field_exact": checkpoint_error <= g["maximum_checkpoint_import_error"],
        "benchmark_does_not_advance_or_change_parent_runtime": (
            not audit["runtime_state_changed"] and not audit["parent_stage09a_state_advanced"]
            and g["maximum_runtime_state_change"] == 0.0
        ),
        "all_measurements_have_declared_units_and_provenance": (
            s.measurement_count > 0 and sum(s.measurement_source_counts.values()) == s.measurement_count
        ),
        "strap_is_strictly_unilateral": (
            audit["unilateral_examples"]["compression_force_n"] == 0.0
            and audit["unilateral_examples"]["zero_extension_force_n"] == 0.0
            and audit["unilateral_examples"]["tension_force_n"] > 0.0
            and dynamic["minimum_sampled_tension_n"] >= 0.0
        ),
        "static_webbing_extension_matches_hooke_solution": (
            audit["static"]["extension_error_m"] <= g["maximum_static_extension_error_m"]
            and abs(static_force - target) <= g["maximum_parallel_force_closure_n"]
        ),
        "damped_dynamic_strap_settles_to_static_solution": (
            dynamic["final_extension_error_m"] <= g["maximum_final_dynamic_extension_error_m"]
            and abs(dynamic["final_speed_m_per_s"]) <= g["maximum_dynamic_final_speed_m_per_s"]
        ),
        "dynamic_energy_ledger_and_half_step_refinement_close": (
            dynamic["maximum_energy_residual_j"] <= g["maximum_dynamic_energy_residual_j"]
            and audit["convergence"]["final_extension_difference_m"] <= g["maximum_half_step_final_extension_difference_m"]
        ),
        "equal_parallel_branches_split_load_equally": (
            equal["force_closure_n"] <= g["maximum_parallel_force_closure_n"]
            and abs(equal["branch_forces_n"][0] - equal["branch_forces_n"][1]) <= g["maximum_equal_branch_imbalance_n"]
        ),
        "small_adjustment_offset_changes_load_share_without_losing_closure": (
            loose2["force_closure_n"] <= g["maximum_parallel_force_closure_n"]
            and loose2["branch_forces_n"][0] > loose2["branch_forces_n"][1] > 0.0
        ),
        "sufficient_slack_makes_one_branch_inactive_not_compressive": (
            loose10["force_closure_n"] <= g["maximum_parallel_force_closure_n"]
            and loose10["branch_forces_n"][1] == 0.0
            and loose10["branch_forces_n"][0] > 0.0
        ),
        "stiffness_asymmetry_changes_share_in_analytic_ratio": (
            half["force_closure_n"] <= g["maximum_parallel_force_closure_n"]
            and abs(half["branch_forces_n"][0] / target - 2.0 / 3.0) <= 1e-12
            and abs(half["branch_forces_n"][1] / target - 1.0 / 3.0) <= 1e-12
        ),
        "naive_direct_two_branch_hardware_mapping_is_explicitly_rejected": all(
            row["relative_residual"] > g["maximum_feasible_direct_bridle_relative_residual"]
            for row in direct_bridles.values()
        ),
        "friction_wrap_distinguishes_stick_slip_and_zero_friction": (
            friction["stick_case"]["state"] == "STICK"
            and friction["slip_case"]["state"] == "SLIP"
            and friction["zero_friction_case"]["capacity_high_n"] == s.slip_tail_tension_n
            and max(row["capacity_identity_error_n"] for row in friction.values()) <= g["maximum_friction_boundary_error_n"]
        ),
        "circular_contact_resultant_converges_to_membrane_solution": (
            finest["resultant_relative_error"] <= g["maximum_contact_resultant_relative_error"]
            and all(g["minimum_contact_refinement_error_ratio"] <= ratio <= g["maximum_contact_refinement_error_ratio"] for ratio in ratios)
        ),
        "contact_pressure_identity_and_rotation_covariance_close": (
            finest["pressure_identity_error_pa"] <= g["maximum_contact_pressure_identity_error_pa"]
            and rotation_error <= g["maximum_contact_force_rotation_error_n"]
        ),
        "pressure_is_descriptive_and_has_no_biomechanical_acceptance_gate": (
            "descriptive" in s.pressure_semantics and "no_injury" in s.pressure_semantics
            and not any("pressure" in name and "identity" not in name for name in s.gates)
        ),
        "routed_harness_motion_and_human_use_remain_explicitly_out_of_scope": len(s.not_modeled) >= 7,
    }
    return audit, acceptance


def seal_checkpoint(s: Scenario, audit: dict[str, Any], acceptance: dict[str, bool]) -> dict[str, Any] | None:
    if not acceptance or not all(acceptance.values()):
        return None
    document = {
        "schema_version": 1, "status": "STAGE_09B0_STRAP_CONTACT_BENCHMARKS_PASSED",
        "acceptance_evaluated": True, "hardware_predictive": False,
        "motion_authorized": False, "support_release_authorized": False,
        "absolute_time_s": s.checkpoint["absolute_time_s"],
        "provenance": {
            "scenario_sha256": _sha(s.source_path), "model_sha256": _sha(Path(__file__).resolve()),
            "input_stage09a_checkpoint_sha256": _sha(s.checkpoint_path),
            "input_stage09a_integrity_sha256": s.checkpoint["integrity_sha256"],
            "input_stage09a_scenario_sha256": _sha(s.stage09a_scenario_path),
            "input_stage09a_model_sha256": _sha(s.stage09a_model_path),
        },
        "supports": deepcopy(s.checkpoint["supports"]), "runtime": deepcopy(s.checkpoint["runtime"]),
        "benchmark_summary": {
            "target_load_n": audit["target_load_n"],
            "static_extension_m": audit["static"]["analytic_extension_m"],
            "dynamic_final_extension_error_m": audit["dynamic"]["final_extension_error_m"],
            "maximum_dynamic_energy_residual_j": audit["dynamic"]["maximum_energy_residual_j"],
            "contact_pressure_pa_descriptive_only": audit["contact"]["pressure_pa"],
            "contact_finest_relative_error": audit["contact"]["finest_relative_error"],
        },
        "acceptance": dict(acceptance), "not_modeled": list(s.not_modeled),
    }
    document["integrity_sha256"] = _integrity(document)
    return document
