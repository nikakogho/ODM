"""Stage 10A: independently benchmark a distributed flexible-cable kernel.

This module is deliberately isolated from the moving Stage 9B-3 runtime.  It
implements tension-only 3D axial segments and checks their limiting equations
against independent closed-form wave, catenary, pendulum and bending results.
Passing this stage permits Stage 10B development; it does not validate cable
material data or authorize substitution into a human-use system.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Iterable


Vec3 = tuple[float, float, float]
SIMULATION_ROOT = Path(__file__).resolve().parents[2]


class Stage10AError(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _integrity(document: dict[str, Any]) -> str:
    clean = deepcopy(document)
    clean.pop("integrity_sha256", None)
    encoded = json.dumps(clean, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _resolve(entry: str) -> Path:
    path = Path(entry)
    return path.resolve() if path.is_absolute() else (SIMULATION_ROOT / path).resolve()


def _finite_positive(name: str, value: Any, *, allow_zero: bool = False) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise Stage10AError(f"{name} must be numeric") from exc
    if not math.isfinite(number) or number < 0.0 or (number == 0.0 and not allow_zero):
        relation = "nonnegative" if allow_zero else "positive"
        raise Stage10AError(f"{name} must be finite and {relation}")
    return number


def add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def scale(a: Vec3, value: float) -> Vec3:
    return (a[0] * value, a[1] * value, a[2] * value)


def dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def norm(a: Vec3) -> float:
    return math.sqrt(dot(a, a))


@dataclass(frozen=True)
class Scenario:
    source_path: Path
    raw: dict[str, Any]
    cable_component_path: Path
    stage09b3_checkpoint_path: Path
    stage09b3_scenario_path: Path
    stage09b3_model_path: Path
    stage09b3_checkpoint: dict[str, Any]
    component: dict[str, Any]
    rest_length_m: float
    ea_n: float
    linear_density_kg_per_m: float
    damping_n_s_per_m: float
    bending_ei_n_m2: float
    gates: dict[str, float]
    not_modeled: tuple[str, ...]


def load_scenario(path: Path | str) -> Scenario:
    source_path = Path(path).resolve()
    raw = json.loads(source_path.read_text(encoding="utf-8"))
    if raw.get("schema_version") != 1 or raw.get("scenario_id") != "stage_10a_flexible_cable_benchmarks":
        raise Stage10AError("unexpected Stage 10A schema or scenario id")
    if raw.get("hardware_predictive") or raw.get("motion_authorized") or raw.get("support_release_authorized"):
        raise Stage10AError("Stage 10A must remain simulation-only with motion and support release forbidden")

    dependencies = raw.get("dependencies", {})
    required = ("stage_09b3_checkpoint", "stage_09b3_scenario", "stage_09b3_model", "cable_component")
    if any(key not in dependencies for key in required):
        raise Stage10AError("Stage 10A dependency declaration is incomplete")
    checkpoint_path = _resolve(dependencies["stage_09b3_checkpoint"])
    stage09b3_scenario_path = _resolve(dependencies["stage_09b3_scenario"])
    stage09b3_model_path = _resolve(dependencies["stage_09b3_model"])
    component_path = _resolve(dependencies["cable_component"])
    for dependency in (checkpoint_path, stage09b3_scenario_path, stage09b3_model_path, component_path):
        if not dependency.is_file():
            raise Stage10AError(f"missing dependency: {dependency}")

    checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    if checkpoint.get("status") != "STAGE_09B3_CHANGED_GEOMETRY_SUPPORTED_MOTION_PASSED":
        raise Stage10AError("Stage 9B-3 checkpoint is not passed")
    if checkpoint.get("integrity_sha256") != _integrity(checkpoint):
        raise Stage10AError("Stage 9B-3 checkpoint integrity failed")
    provenance = checkpoint.get("provenance", {})
    if provenance.get("scenario_sha256") != _sha(stage09b3_scenario_path):
        raise Stage10AError("Stage 9B-3 scenario is stale")
    if provenance.get("model_sha256") != _sha(stage09b3_model_path):
        raise Stage10AError("Stage 9B-3 model is stale")

    component = json.loads(component_path.read_text(encoding="utf-8"))
    cable = raw.get("cable", {})
    rest_length = _finite_positive("cable.rest_length_m", cable.get("rest_length_m"))
    ea = _finite_positive("cable.axial_rigidity_ea_n", cable.get("axial_rigidity_ea_n"))
    density = _finite_positive("cable.linear_density_kg_per_m", cable.get("linear_density_kg_per_m"))
    damping = _finite_positive("cable.axial_damping_n_s_per_m", cable.get("axial_damping_n_s_per_m"), allow_zero=True)
    bending = _finite_positive("cable.provisional_bending_rigidity_n_m2", cable.get("provisional_bending_rigidity_n_m2"), allow_zero=True)
    if abs(ea - float(component["axial_rigidity_ea"]["value"])) > 1e-12:
        raise Stage10AError("scenario EA does not match the declared provisional cable component")
    if abs(density - float(component["linear_density"]["value"])) > 1e-12:
        raise Stage10AError("scenario linear density does not match the cable component")

    gates = {name: _finite_positive(f"development_gates.{name}", value, allow_zero=True) for name, value in raw.get("development_gates", {}).items()}
    if len(gates) < 10:
        raise Stage10AError("development gate set is incomplete")
    sources = raw.get("sources", [])
    if len(sources) < 3 or any(not row.get("url", "").startswith("https://") for row in sources):
        raise Stage10AError("traceable benchmark sources are required")
    return Scenario(
        source_path=source_path, raw=raw, cable_component_path=component_path,
        stage09b3_checkpoint_path=checkpoint_path, stage09b3_scenario_path=stage09b3_scenario_path,
        stage09b3_model_path=stage09b3_model_path, stage09b3_checkpoint=checkpoint,
        component=component, rest_length_m=rest_length, ea_n=ea,
        linear_density_kg_per_m=density, damping_n_s_per_m=damping,
        bending_ei_n_m2=bending, gates=gates,
        not_modeled=tuple(str(item) for item in raw.get("not_modeled", [])),
    )


def distributed_axial_forces(
    positions: Iterable[Vec3], velocities: Iterable[Vec3], rest_lengths_m: Iterable[float],
    ea_n: float, damping_n_s_per_m: float,
) -> dict[str, Any]:
    """Return tension-only nodal forces for straight axial cable segments."""
    p = tuple(tuple(float(x) for x in row) for row in positions)
    v = tuple(tuple(float(x) for x in row) for row in velocities)
    rest = tuple(float(x) for x in rest_lengths_m)
    ea_n = _finite_positive("ea_n", ea_n)
    damping_n_s_per_m = _finite_positive("damping_n_s_per_m", damping_n_s_per_m, allow_zero=True)
    if len(p) < 2 or len(v) != len(p) or len(rest) != len(p) - 1:
        raise Stage10AError("positions, velocities and segment rest lengths are inconsistent")
    if any(len(row) != 3 or not all(math.isfinite(x) for x in row) for row in p + v):
        raise Stage10AError("positions and velocities must be finite 3-vectors")
    if any(not math.isfinite(x) or x <= 0.0 for x in rest):
        raise Stage10AError("segment rest lengths must be finite and positive")

    forces: list[Vec3] = [(0.0, 0.0, 0.0) for _ in p]
    tensions: list[float] = []
    strains: list[float] = []
    energy = 0.0
    for index, rest_length in enumerate(rest):
        delta = sub(p[index + 1], p[index])
        length = norm(delta)
        if length <= 1e-12:
            raise Stage10AError("zero-length cable segment")
        direction = scale(delta, 1.0 / length)
        strain = length / rest_length - 1.0
        relative_speed = dot(sub(v[index + 1], v[index]), direction)
        trial = ea_n * strain + damping_n_s_per_m * relative_speed
        tension = max(0.0, trial)
        pair = scale(direction, tension)
        forces[index] = add(forces[index], pair)
        forces[index + 1] = sub(forces[index + 1], pair)
        tensions.append(tension)
        strains.append(strain)
        if strain > 0.0:
            energy += 0.5 * ea_n * strain * strain * rest_length
    total_force = (sum(row[0] for row in forces), sum(row[1] for row in forces), sum(row[2] for row in forces))
    total_moment = (0.0, 0.0, 0.0)
    for position, force in zip(p, forces):
        total_moment = add(total_moment, cross(position, force))
    return {
        "nodal_forces_n": tuple(forces), "segment_tensions_n": tuple(tensions),
        "segment_strains": tuple(strains), "strain_energy_j": energy,
        "internal_force_residual_n": norm(total_force),
        "internal_moment_residual_n_m": norm(total_moment),
    }


def lumped_node_masses(linear_density_kg_per_m: float, rest_lengths_m: Iterable[float]) -> tuple[float, ...]:
    density = _finite_positive("linear_density_kg_per_m", linear_density_kg_per_m)
    rest = tuple(_finite_positive("rest_length", value) for value in rest_lengths_m)
    if not rest:
        raise Stage10AError("at least one segment is required")
    masses = [0.0] * (len(rest) + 1)
    for i, length in enumerate(rest):
        segment_mass = density * length
        masses[i] += 0.5 * segment_mass
        masses[i + 1] += 0.5 * segment_mass
    return tuple(masses)


def axial_mode_frequency(length_m: float, ea_n: float, density: float, segments: int, mode: int = 1) -> dict[str, float]:
    length_m = _finite_positive("length_m", length_m)
    ea_n = _finite_positive("ea_n", ea_n)
    density = _finite_positive("density", density)
    if segments < 2 or mode < 1 or mode >= segments:
        raise Stage10AError("invalid mesh or mode number")
    wave_speed = math.sqrt(ea_n / density)
    continuum_omega = mode * math.pi * wave_speed / length_m
    dx = length_m / segments
    discrete_omega = 2.0 * wave_speed / dx * math.sin(mode * math.pi / (2.0 * segments))
    return {
        "segments": segments, "mode": mode, "wave_speed_m_per_s": wave_speed,
        "continuum_frequency_hz": continuum_omega / (2.0 * math.pi),
        "discrete_frequency_hz": discrete_omega / (2.0 * math.pi),
        "relative_error": abs(discrete_omega / continuum_omega - 1.0),
        "wave_travel_time_s": length_m / wave_speed,
    }


def simulate_axial_mode(
    length_m: float, ea_n: float, density: float, segments: int, mode: int,
    amplitude_m: float, periods: float, courant_fraction: float,
) -> dict[str, Any]:
    analytic = axial_mode_frequency(length_m, ea_n, density, segments, mode)
    amplitude_m = _finite_positive("amplitude_m", amplitude_m)
    periods = _finite_positive("periods", periods)
    courant_fraction = _finite_positive("courant_fraction", courant_fraction)
    if courant_fraction >= 1.0:
        raise Stage10AError("courant_fraction must be below one")
    dx = length_m / segments
    node_mass = density * dx
    stiffness = ea_n / dx
    wave_speed = analytic["wave_speed_m_per_s"]
    dt = courant_fraction * dx / wave_speed
    expected_period = 1.0 / analytic["discrete_frequency_hz"]
    steps = int(math.ceil(periods * expected_period / dt))
    displacement = [amplitude_m * math.sin(mode * math.pi * i / segments) for i in range(segments + 1)]
    velocity = [0.0] * (segments + 1)

    def acceleration(u: list[float]) -> list[float]:
        a = [0.0] * len(u)
        for i in range(1, segments):
            a[i] = stiffness * (u[i + 1] - 2.0 * u[i] + u[i - 1]) / node_mass
        return a

    def energy(u: list[float], vel: list[float]) -> float:
        kinetic = 0.5 * node_mass * sum(value * value for value in vel[1:-1])
        spring = 0.5 * stiffness * sum((u[i + 1] - u[i]) ** 2 for i in range(segments))
        return kinetic + spring

    a = acceleration(displacement)
    center = segments // 2
    samples: list[dict[str, float]] = []
    descending_crossings: list[float] = []
    initial_energy = energy(displacement, velocity)
    max_energy_error = 0.0
    previous_value = displacement[center]
    previous_time = 0.0
    sample_stride = max(1, steps // 500)
    for step in range(1, steps + 1):
        old_a = a
        for i in range(1, segments):
            displacement[i] += velocity[i] * dt + 0.5 * old_a[i] * dt * dt
        a = acceleration(displacement)
        for i in range(1, segments):
            velocity[i] += 0.5 * (old_a[i] + a[i]) * dt
        time = step * dt
        value = displacement[center]
        if previous_value > 0.0 and value <= 0.0:
            fraction = previous_value / (previous_value - value)
            descending_crossings.append(previous_time + fraction * dt)
        previous_value, previous_time = value, time
        current_energy = energy(displacement, velocity)
        max_energy_error = max(max_energy_error, abs(current_energy / initial_energy - 1.0))
        if step % sample_stride == 0 or step == steps:
            samples.append({"time_s": time, "center_displacement_m": value, "energy_j": current_energy})
    measured_periods = [b - a for a, b in zip(descending_crossings, descending_crossings[1:])]
    if len(measured_periods) < 2:
        raise Stage10AError("axial mode simulation did not contain enough cycles")
    measured_period = sum(measured_periods) / len(measured_periods)
    return {
        **analytic, "time_step_s": dt, "steps": steps,
        "expected_discrete_period_s": expected_period, "measured_period_s": measured_period,
        "measured_period_relative_error": abs(measured_period / expected_period - 1.0),
        "maximum_energy_relative_drift": max_energy_error, "samples": samples,
    }


def solve_catenary_parameter(span_m: float, length_m: float) -> float:
    span_m = _finite_positive("span_m", span_m)
    length_m = _finite_positive("length_m", length_m)
    if length_m <= span_m:
        raise Stage10AError("catenary length must exceed horizontal span")

    def residual(a: float) -> float:
        return 2.0 * a * math.sinh(span_m / (2.0 * a)) - length_m

    low = span_m / 1000.0
    high = span_m * 1e6
    if residual(low) <= 0.0 or residual(high) >= 0.0:
        raise Stage10AError("failed to bracket catenary parameter")
    for _ in range(200):
        mid = 0.5 * (low + high)
        if residual(mid) > 0.0:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


def analytic_catenary(span_m: float, length_m: float, density: float, gravity: float) -> dict[str, float]:
    density = _finite_positive("density", density)
    gravity = _finite_positive("gravity", gravity)
    a = solve_catenary_parameter(span_m, length_m)
    weight_per_length = density * gravity
    sag = a * (math.cosh(span_m / (2.0 * a)) - 1.0)
    horizontal_tension = weight_per_length * a
    support_vertical = weight_per_length * length_m / 2.0
    return {
        "parameter_a_m": a, "sag_m": sag, "horizontal_tension_n": horizontal_tension,
        "support_vertical_n": support_vertical,
        "support_tension_n": math.hypot(horizontal_tension, support_vertical),
    }


def discrete_extensible_catenary(
    span_m: float, length_m: float, density: float, ea_n: float, gravity: float, segments: int,
) -> dict[str, Any]:
    if segments < 2:
        raise Stage10AError("catenary requires at least two segments")
    analytic = analytic_catenary(span_m, length_m, density, gravity)
    ea_n = _finite_positive("ea_n", ea_n)
    rest = length_m / segments
    node_weight = density * gravity * rest
    vertical = [(i - (segments - 1) / 2.0) * node_weight for i in range(segments)]

    def horizontal_projection(h: float) -> float:
        total = 0.0
        for v in vertical:
            tension = math.hypot(h, v)
            stretched = rest * (1.0 + tension / ea_n)
            total += stretched * h / tension
        return total

    low = max(1e-12, analytic["horizontal_tension_n"] * 1e-6)
    high = max(1.0, analytic["horizontal_tension_n"] * 2.0)
    while horizontal_projection(high) < span_m:
        high *= 2.0
        if high > ea_n * 100.0:
            raise Stage10AError("failed to bracket discrete catenary tension")
    for _ in range(180):
        mid = 0.5 * (low + high)
        if horizontal_projection(mid) < span_m:
            low = mid
        else:
            high = mid
    horizontal = 0.5 * (low + high)
    nodes: list[tuple[float, float]] = [(0.0, 0.0)]
    max_strain = 0.0
    for v in vertical:
        tension = math.hypot(horizontal, v)
        strain = tension / ea_n
        stretched = rest * (1.0 + strain)
        nodes.append((nodes[-1][0] + stretched * horizontal / tension, nodes[-1][1] + stretched * v / tension))
        max_strain = max(max_strain, strain)
    sag = -min(y for _, y in nodes)
    force_residual = max(abs(vertical[i] - vertical[i - 1] - node_weight) for i in range(1, segments))
    endpoint_height_error = abs(nodes[-1][1])
    return {
        "segments": segments, "horizontal_tension_n": horizontal, "sag_m": sag,
        "analytic_inextensible_sag_m": analytic["sag_m"],
        "sag_relative_error": abs(sag / analytic["sag_m"] - 1.0),
        "maximum_node_force_residual_n": force_residual,
        "endpoint_height_error_m": endpoint_height_error,
        "support_tension_n": math.hypot(horizontal, vertical[-1]),
        "maximum_axial_strain": max_strain, "nodes_m": nodes,
    }


def _rk4_step(state: tuple[float, float, float, float], dt: float, derivative: Any) -> tuple[float, float, float, float]:
    k1 = derivative(state)
    s2 = tuple(state[i] + 0.5 * dt * k1[i] for i in range(4))
    k2 = derivative(s2)
    s3 = tuple(state[i] + 0.5 * dt * k2[i] for i in range(4))
    k3 = derivative(s3)
    s4 = tuple(state[i] + dt * k3[i] for i in range(4))
    k4 = derivative(s4)
    return tuple(state[i] + dt * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]) / 6.0 for i in range(4))  # type: ignore[return-value]


def simulate_elastic_pendulum(
    rest_length_m: float, tip_mass_kg: float, ea_n: float, initial_angle_deg: float,
    duration_periods: float, dt: float, gravity: float,
) -> dict[str, Any]:
    rest_length_m = _finite_positive("rest_length_m", rest_length_m)
    tip_mass_kg = _finite_positive("tip_mass_kg", tip_mass_kg)
    ea_n = _finite_positive("ea_n", ea_n)
    dt = _finite_positive("dt", dt)
    gravity = _finite_positive("gravity", gravity)
    angle = math.radians(initial_angle_deg)
    if not 0.0 < abs(angle) <= math.radians(15.0):
        raise Stage10AError("pendulum benchmark angle must be in (0, 15] degrees")
    spring_k = ea_n / rest_length_m
    equilibrium_r = rest_length_m + tip_mass_kg * gravity * math.cos(angle) / spring_k
    state = (equilibrium_r, angle, 0.0, 0.0)  # r, theta from downward vertical, rdot, thetadot
    small_angle_period = 2.0 * math.pi * math.sqrt(rest_length_m / gravity)
    duration = duration_periods * small_angle_period
    steps = int(math.ceil(duration / dt))

    def derivative(row: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
        r, theta, rdot, theta_dot = row
        if r <= 0.25 * rest_length_m:
            raise Stage10AError("pendulum radius collapsed")
        stretch_force = spring_k * max(0.0, r - rest_length_m)
        r_ddot = r * theta_dot * theta_dot + gravity * math.cos(theta) - stretch_force / tip_mass_kg
        theta_ddot = (-2.0 * rdot * theta_dot - gravity * math.sin(theta)) / r
        return (rdot, theta_dot, r_ddot, theta_ddot)

    def energy(row: tuple[float, float, float, float]) -> float:
        r, theta, rdot, theta_dot = row
        kinetic = 0.5 * tip_mass_kg * (rdot * rdot + (r * theta_dot) ** 2)
        gravitational = tip_mass_kg * gravity * (rest_length_m - r * math.cos(theta))
        elastic = 0.5 * spring_k * max(0.0, r - rest_length_m) ** 2
        return kinetic + gravitational + elastic

    initial_energy = energy(state)
    max_energy_error = 0.0
    descending_crossings: list[float] = []
    previous_theta = state[1]
    previous_time = 0.0
    samples: list[dict[str, float]] = []
    sample_stride = max(1, steps // 500)
    maximum_extension = state[0] - rest_length_m
    for step in range(1, steps + 1):
        state = _rk4_step(state, dt, derivative)
        time = step * dt
        if previous_theta > 0.0 and state[1] <= 0.0:
            fraction = previous_theta / (previous_theta - state[1])
            descending_crossings.append(previous_time + fraction * dt)
        previous_theta, previous_time = state[1], time
        maximum_extension = max(maximum_extension, state[0] - rest_length_m)
        max_energy_error = max(max_energy_error, abs((energy(state) - initial_energy) / max(abs(initial_energy), 1e-12)))
        if step % sample_stride == 0 or step == steps:
            samples.append({"time_s": time, "angle_rad": state[1], "radius_m": state[0], "energy_j": energy(state)})
    measured_periods = [b - a for a, b in zip(descending_crossings, descending_crossings[1:])]
    if len(measured_periods) < 3:
        raise Stage10AError("pendulum did not produce enough cycles")
    measured_period = sum(measured_periods) / len(measured_periods)
    return {
        "small_angle_period_s": small_angle_period, "measured_period_s": measured_period,
        "period_relative_error": abs(measured_period / small_angle_period - 1.0),
        "maximum_energy_relative_drift": max_energy_error,
        "maximum_extension_m": maximum_extension, "time_step_s": dt,
        "steps": steps, "samples": samples,
    }


def bending_tension_mode_frequency(
    length_m: float, density: float, tension_n: float, bending_ei_n_m2: float,
    segments: int, mode: int = 1,
) -> dict[str, float]:
    length_m = _finite_positive("length_m", length_m)
    density = _finite_positive("density", density)
    tension_n = _finite_positive("tension_n", tension_n, allow_zero=True)
    bending_ei_n_m2 = _finite_positive("bending_ei_n_m2", bending_ei_n_m2, allow_zero=True)
    if segments < 2 or mode < 1 or mode >= segments or tension_n + bending_ei_n_m2 <= 0.0:
        raise Stage10AError("invalid bending benchmark inputs")
    k = mode * math.pi / length_m
    continuum_omega = math.sqrt((tension_n * k * k + bending_ei_n_m2 * k ** 4) / density)
    dx = length_m / segments
    lambda2 = 4.0 * math.sin(mode * math.pi / (2.0 * segments)) ** 2 / (dx * dx)
    discrete_omega = math.sqrt((tension_n * lambda2 + bending_ei_n_m2 * lambda2 * lambda2) / density)
    bending_fraction = (bending_ei_n_m2 * k ** 4) / (tension_n * k * k + bending_ei_n_m2 * k ** 4)
    return {
        "segments": segments, "mode": mode,
        "continuum_frequency_hz": continuum_omega / (2.0 * math.pi),
        "discrete_frequency_hz": discrete_omega / (2.0 * math.pi),
        "relative_error": abs(discrete_omega / continuum_omega - 1.0),
        "bending_contribution_fraction": bending_fraction,
    }


def _rotation_z(point: Vec3, angle: float) -> Vec3:
    c, s = math.cos(angle), math.sin(angle)
    return (c * point[0] - s * point[1], s * point[0] + c * point[1], point[2])


def _kernel_audit(s: Scenario) -> dict[str, Any]:
    positions = ((0.0, 0.0, 0.0), (1.02, 0.08, -0.03), (2.05, 0.18, 0.04))
    velocities = ((0.0, 0.0, 0.0), (0.01, -0.02, 0.005), (-0.01, 0.015, -0.004))
    rest = (1.0, 1.0)
    baseline = distributed_axial_forces(positions, velocities, rest, s.ea_n, 120.0)
    angle = 0.731
    rotated = distributed_axial_forces(
        tuple(_rotation_z(row, angle) for row in positions),
        tuple(_rotation_z(row, angle) for row in velocities), rest, s.ea_n, 120.0,
    )
    expected_rotated = tuple(_rotation_z(row, angle) for row in baseline["nodal_forces_n"])
    rotation_error = max(norm(sub(a, b)) for a, b in zip(expected_rotated, rotated["nodal_forces_n"]))
    translated = distributed_axial_forces(tuple(add(row, (7.0, -2.0, 4.0)) for row in positions), velocities, rest, s.ea_n, 120.0)
    translation_error = max(norm(sub(a, b)) for a, b in zip(baseline["nodal_forces_n"], translated["nodal_forces_n"]))
    slack = distributed_axial_forces(((0.0, 0.0, 0.0), (0.9, 0.0, 0.0)), ((0.0, 0.0, 0.0),) * 2, (1.0,), s.ea_n, 0.0)
    taut = distributed_axial_forces(((0.0, 0.0, 0.0), (1.01, 0.0, 0.0)), ((0.0, 0.0, 0.0),) * 2, (1.0,), s.ea_n, 0.0)
    expected_tension = s.ea_n * 0.01
    masses = lumped_node_masses(s.linear_density_kg_per_m, rest)
    return {
        "internal_force_residual_n": baseline["internal_force_residual_n"],
        "internal_moment_residual_n_m": baseline["internal_moment_residual_n_m"],
        "rotation_covariance_error_n": rotation_error,
        "translation_invariance_error_n": translation_error,
        "slack_segment_tension_n": slack["segment_tensions_n"][0],
        "one_segment_tension_n": taut["segment_tensions_n"][0],
        "one_segment_expected_tension_n": expected_tension,
        "one_segment_reduction_error_n": abs(taut["segment_tensions_n"][0] - expected_tension),
        "lumped_mass_sum_kg": sum(masses),
        "expected_mass_kg": s.linear_density_kg_per_m * sum(rest),
    }


def analyze(s: Scenario) -> tuple[dict[str, Any], dict[str, bool]]:
    raw = s.raw
    axial_cfg = raw["axial_wave"]
    axial_mesh = [axial_mode_frequency(s.rest_length_m, s.ea_n, s.linear_density_kg_per_m, int(n), int(axial_cfg["mode_number"])) for n in axial_cfg["mesh_segments"]]
    axial_sim = simulate_axial_mode(
        s.rest_length_m, s.ea_n, s.linear_density_kg_per_m,
        int(axial_cfg["simulated_mesh_segments"]), int(axial_cfg["mode_number"]),
        float(axial_cfg["initial_amplitude_m"]), float(axial_cfg["periods"]), float(axial_cfg["courant_fraction"]),
    )
    axial_sim_fine = simulate_axial_mode(
        s.rest_length_m, s.ea_n, s.linear_density_kg_per_m,
        int(axial_cfg["simulated_mesh_segments"]), int(axial_cfg["mode_number"]),
        float(axial_cfg["initial_amplitude_m"]), float(axial_cfg["periods"]), 0.5 * float(axial_cfg["courant_fraction"]),
    )
    cat_cfg = raw["catenary"]
    analytic_cat = analytic_catenary(float(cat_cfg["horizontal_span_m"]), float(cat_cfg["rest_length_m"]), s.linear_density_kg_per_m, float(cat_cfg["gravity_m_per_s2"]))
    cat_mesh = [discrete_extensible_catenary(float(cat_cfg["horizontal_span_m"]), float(cat_cfg["rest_length_m"]), s.linear_density_kg_per_m, s.ea_n, float(cat_cfg["gravity_m_per_s2"]), int(n)) for n in cat_cfg["mesh_segments"]]
    cat_span = float(cat_cfg["horizontal_span_m"])
    cat_sweep = [
        discrete_extensible_catenary(cat_span, cat_span + excess, s.linear_density_kg_per_m, s.ea_n, float(cat_cfg["gravity_m_per_s2"]), 128)
        for excess in (0.01, 0.05, 0.20)
    ]
    pend_cfg = raw["pendulum"]
    pendulum = simulate_elastic_pendulum(
        float(pend_cfg["rest_length_m"]), float(pend_cfg["tip_mass_kg"]), s.ea_n,
        float(pend_cfg["initial_angle_deg"]), float(pend_cfg["duration_periods"]),
        float(pend_cfg["time_step_s"]), float(pend_cfg["gravity_m_per_s2"]),
    )
    pendulum_fine = simulate_elastic_pendulum(
        float(pend_cfg["rest_length_m"]), float(pend_cfg["tip_mass_kg"]), s.ea_n,
        float(pend_cfg["initial_angle_deg"]), float(pend_cfg["duration_periods"]),
        0.5 * float(pend_cfg["time_step_s"]), float(pend_cfg["gravity_m_per_s2"]),
    )
    bend_cfg = raw["bending"]
    bending_mesh = [bending_tension_mode_frequency(float(bend_cfg["length_m"]), s.linear_density_kg_per_m, float(bend_cfg["tension_n"]), s.bending_ei_n_m2, int(n), int(bend_cfg["mode_number"])) for n in bend_cfg["mesh_segments"]]
    pure_bending_mesh = [bending_tension_mode_frequency(float(bend_cfg["length_m"]), s.linear_density_kg_per_m, 0.0, s.bending_ei_n_m2, int(n), int(bend_cfg["mode_number"])) for n in bend_cfg["mesh_segments"]]
    kernel = _kernel_audit(s)
    sensitivity: dict[str, Any] = {}
    for name, case in raw["sensitivity_cases"].items():
        ea = s.ea_n * float(case["ea_scale"])
        density = s.linear_density_kg_per_m * float(case["density_scale"])
        row = axial_mode_frequency(s.rest_length_m, ea, density, 128, 1)
        sensitivity[name] = {
            "ea_n": ea, "linear_density_kg_per_m": density,
            "wave_speed_m_per_s": row["wave_speed_m_per_s"],
            "frequency_hz": row["continuum_frequency_hz"],
        }

    audit = {
        "boundary": {
            "simulation_only": True, "integrated_with_stage09b3": False,
            "parent_status": s.stage09b3_checkpoint["status"],
            "candidate_properties_are_provisional": True,
        },
        "kernel_3d": kernel,
        "axial_wave": {
            "mesh_refinement": axial_mesh, "time_integration": axial_sim,
            "half_timestep_integration": axial_sim_fine,
            "timestep_period_difference_s": abs(axial_sim["measured_period_s"] - axial_sim_fine["measured_period_s"]),
        },
        "catenary": {"analytic": analytic_cat, "mesh_refinement": cat_mesh, "length_sweep": cat_sweep},
        "pendulum": {
            **pendulum, "half_timestep": pendulum_fine,
            "timestep_period_difference_s": abs(pendulum["measured_period_s"] - pendulum_fine["measured_period_s"]),
        },
        "bending": {"mesh_refinement": bending_mesh, "pure_bending_mesh_refinement": pure_bending_mesh},
        "sensitivity_cases": sensitivity,
    }
    g = s.gates
    acceptance = {
        "sealed_stage09b3_dependency_is_fresh_and_passed": s.stage09b3_checkpoint["status"] == "STAGE_09B3_CHANGED_GEOMETRY_SUPPORTED_MOTION_PASSED",
        "distributed_kernel_is_unilateral_and_reduces_to_ea_over_length": kernel["slack_segment_tension_n"] == 0.0 and kernel["one_segment_reduction_error_n"] <= g["maximum_one_segment_reduction_error_n"],
        "distributed_kernel_internal_force_and_moment_close": kernel["internal_force_residual_n"] <= g["maximum_3d_internal_force_residual_n"] and kernel["internal_moment_residual_n_m"] <= g["maximum_3d_internal_moment_residual_n_m"],
        "distributed_kernel_is_rotation_and_translation_covariant": kernel["rotation_covariance_error_n"] <= g["maximum_3d_rotation_covariance_error_n"] and kernel["translation_invariance_error_n"] <= g["maximum_3d_rotation_covariance_error_n"],
        "lumped_mass_exactly_preserves_linear_density": abs(kernel["lumped_mass_sum_kg"] - kernel["expected_mass_kg"]) <= 1e-12,
        "axial_mesh_refines_to_continuum_frequency": len(axial_mesh) == int(g["required_mesh_level_count"]) and axial_mesh[-1]["relative_error"] <= g["maximum_finest_axial_frequency_relative_error"] and all(b["relative_error"] < a["relative_error"] for a, b in zip(axial_mesh, axial_mesh[1:])),
        "axial_time_integration_matches_discrete_mode_and_conserves_energy": axial_sim["measured_period_relative_error"] <= g["maximum_simulated_vs_discrete_axial_period_relative_error"] and axial_sim["maximum_energy_relative_drift"] <= g["maximum_axial_energy_relative_drift"],
        "axial_time_integration_refines_with_half_timestep": audit["axial_wave"]["timestep_period_difference_s"] <= g["maximum_axial_timestep_period_difference_s"] and axial_sim_fine["maximum_energy_relative_drift"] < axial_sim["maximum_energy_relative_drift"],
        "catenary_mesh_refines_to_closed_form_sag": len(cat_mesh) == int(g["required_mesh_level_count"]) and cat_mesh[-1]["sag_relative_error"] <= g["maximum_finest_catenary_sag_relative_error"] and all(b["sag_relative_error"] <= a["sag_relative_error"] for a, b in zip(cat_mesh, cat_mesh[1:])),
        "catenary_discrete_force_and_endpoint_residuals_close": max(row["maximum_node_force_residual_n"] for row in cat_mesh) <= g["maximum_catenary_node_force_residual_n"] and max(row["endpoint_height_error_m"] for row in cat_mesh) <= g["maximum_catenary_endpoint_height_error_m"],
        "catenary_length_sweep_changes_sag_and_horizontal_tension_physically": all(b["sag_m"] > a["sag_m"] for a, b in zip(cat_sweep, cat_sweep[1:])) and all(b["horizontal_tension_n"] < a["horizontal_tension_n"] for a, b in zip(cat_sweep, cat_sweep[1:])),
        "elastic_pendulum_reduces_to_small_angle_period": pendulum["period_relative_error"] <= g["maximum_pendulum_period_relative_error"],
        "elastic_pendulum_energy_closes": pendulum["maximum_energy_relative_drift"] <= g["maximum_pendulum_energy_relative_drift"],
        "elastic_pendulum_refines_with_half_timestep": audit["pendulum"]["timestep_period_difference_s"] <= g["maximum_pendulum_timestep_period_difference_s"] and pendulum_fine["maximum_energy_relative_drift"] <= g["maximum_pendulum_energy_relative_drift"],
        "tension_plus_bending_operator_refines_to_continuum_frequency": len(bending_mesh) == int(g["required_mesh_level_count"]) and bending_mesh[-1]["relative_error"] <= g["maximum_finest_bending_frequency_relative_error"] and all(b["relative_error"] < a["relative_error"] for a, b in zip(bending_mesh, bending_mesh[1:])),
        "pure_bending_operator_refines_without_tension_term": pure_bending_mesh[-1]["relative_error"] <= g["maximum_finest_bending_frequency_relative_error"] and all(b["relative_error"] < a["relative_error"] for a, b in zip(pure_bending_mesh, pure_bending_mesh[1:])),
        "property_sensitivity_changes_wave_speed_in_closed_form_direction": len(sensitivity) == int(g["required_sensitivity_case_count"]) and sensitivity["ea_half"]["wave_speed_m_per_s"] < sensitivity["ea_double"]["wave_speed_m_per_s"] and sensitivity["density_minus_25pct"]["wave_speed_m_per_s"] > sensitivity["density_plus_25pct"]["wave_speed_m_per_s"],
        "stage10a_remains_independent_and_nonpredictive": audit["boundary"]["integrated_with_stage09b3"] is False and audit["boundary"]["candidate_properties_are_provisional"] is True,
    }
    return audit, acceptance


def _compact_audit(audit: dict[str, Any]) -> dict[str, Any]:
    compact = deepcopy(audit)
    compact["axial_wave"]["time_integration"].pop("samples", None)
    compact["axial_wave"]["half_timestep_integration"].pop("samples", None)
    compact["pendulum"].pop("samples", None)
    compact["pendulum"]["half_timestep"].pop("samples", None)
    for row in compact["catenary"]["mesh_refinement"]:
        row.pop("nodes_m", None)
    for row in compact["catenary"]["length_sweep"]:
        row.pop("nodes_m", None)
    return compact


def seal_checkpoint(s: Scenario, audit: dict[str, Any], acceptance: dict[str, bool]) -> dict[str, Any] | None:
    if not acceptance or not all(acceptance.values()):
        return None
    document = {
        "schema_version": 1,
        "status": "STAGE_10A_FLEXIBLE_CABLE_BENCHMARKS_PASSED",
        "acceptance_evaluated": True,
        "hardware_predictive": False,
        "motion_authorized": False,
        "support_release_authorized": False,
        "integrated_with_stage09b3": False,
        "provenance": {
            "scenario_sha256": _sha(s.source_path),
            "model_sha256": _sha(Path(__file__).resolve()),
            "input_stage09b3_checkpoint_sha256": _sha(s.stage09b3_checkpoint_path),
            "input_stage09b3_integrity_sha256": s.stage09b3_checkpoint["integrity_sha256"],
            "cable_component_sha256": _sha(s.cable_component_path),
        },
        "benchmark_summary": {
            "wave_speed_m_per_s": audit["axial_wave"]["mesh_refinement"][-1]["wave_speed_m_per_s"],
            "wave_travel_time_s": audit["axial_wave"]["mesh_refinement"][-1]["wave_travel_time_s"],
            "catenary_sag_m": audit["catenary"]["mesh_refinement"][-1]["sag_m"],
            "pendulum_period_s": audit["pendulum"]["measured_period_s"],
            "bending_operator_frequency_hz": audit["bending"]["mesh_refinement"][-1]["discrete_frequency_hz"],
        },
        "acceptance": dict(acceptance),
        "not_modeled": list(s.not_modeled),
    }
    document["integrity_sha256"] = _integrity(document)
    return document


__all__ = [
    "Stage10AError", "Scenario", "load_scenario", "distributed_axial_forces",
    "lumped_node_masses", "axial_mode_frequency", "simulate_axial_mode",
    "solve_catenary_parameter", "analytic_catenary", "discrete_extensible_catenary",
    "simulate_elastic_pendulum", "bending_tension_mode_frequency", "analyze",
    "seal_checkpoint", "_compact_audit", "_integrity",
]
