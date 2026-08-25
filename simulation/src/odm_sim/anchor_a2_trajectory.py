"""Track A2: parameterized 2D tethered-projectile trajectory model."""

from __future__ import annotations

from dataclasses import dataclass, replace
import json
import math
from pathlib import Path
from typing import Any


class AnchorA2Error(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value = float(item["value"])
        actual = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AnchorA2Error(f"invalid measurement {key!r}") from exc
    if actual != unit or not math.isfinite(value):
        raise AnchorA2Error(f"{key!r} must be finite and use {unit!r}")
    return value


def _v2(data: dict[str, Any], key: str, unit: str) -> tuple[float, float]:
    try:
        item = data[key]
        values = tuple(float(v) for v in item["value"])
        actual = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AnchorA2Error(f"invalid vector measurement {key!r}") from exc
    if len(values) != 2 or actual != unit or not all(math.isfinite(v) for v in values):
        raise AnchorA2Error(f"{key!r} must contain two finite values and use {unit!r}")
    return values


@dataclass(frozen=True)
class Obstacle:
    x_min_m: float
    x_max_m: float
    y_min_m: float
    y_max_m: float

    def __post_init__(self) -> None:
        if self.x_max_m <= self.x_min_m or self.y_max_m <= self.y_min_m:
            raise AnchorA2Error("obstacle bounds must have positive size")


@dataclass(frozen=True)
class Case:
    name: str
    launch_angle_deg: float
    projectile_area_m2: float
    projectile_cd: float
    air_density_kg_per_m3: float
    wind_velocity_m_per_s: tuple[float, float]
    total_tether_length_m: float
    tether_enabled: bool
    gravity_scale: float
    target_y_interval_m: tuple[float, float]
    obstacle: Obstacle | None

    def __post_init__(self) -> None:
        if self.projectile_area_m2 <= 0.0 or self.projectile_cd <= 0.0 or self.air_density_kg_per_m3 < 0.0:
            raise AnchorA2Error("case aerodynamic values are invalid")
        if self.total_tether_length_m <= 0.0 or self.gravity_scale < 0.0:
            raise AnchorA2Error("case tether length and gravity scale are invalid")
        if self.target_y_interval_m[1] <= self.target_y_interval_m[0]:
            raise AnchorA2Error("case target interval is invalid")


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    guide_world_position_m: tuple[float, float]
    launcher_stroke_m: float
    target_x_m: float
    target_y_interval_m: tuple[float, float]
    ground_y_m: float
    projectile_radius_m: float
    projectile_mass_kg: float
    recoil_body_mass_kg: float
    projectile_exit_speed_m_per_s: float
    payout_exit_speed_m_per_s: float
    deployed_exit_length_m: float
    recoil_exit_displacement_m: float
    recoil_exit_speed_m_per_s: float
    exit_tether_tension_n: float
    projectile_area_m2: float
    projectile_cd: float
    air_density_kg_per_m3: float
    wind_velocity_m_per_s: tuple[float, float]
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
    sag_tension_floor_n: float
    recoil_support_stiffness_n_per_m: float
    recoil_support_damping_n_s_per_m: float
    gravity_m_per_s2: float
    physics_dt_s: float
    output_interval_s: float
    maximum_duration_s: float
    cases: tuple[Case, ...]

    def __post_init__(self) -> None:
        positive = (
            self.launcher_stroke_m, self.target_x_m, self.projectile_radius_m,
            self.projectile_mass_kg, self.recoil_body_mass_kg,
            self.projectile_exit_speed_m_per_s, self.deployed_exit_length_m,
            self.projectile_area_m2, self.projectile_cd,
            self.total_tether_length_m, self.tether_linear_density_kg_per_m,
            self.tether_diameter_m, self.tether_stiffness_n_per_m,
            self.payout_equivalent_mass_kg, self.capstan_radius_m, self.sag_tension_floor_n,
            self.physics_dt_s, self.output_interval_s, self.maximum_duration_s,
        )
        if any(value <= 0.0 for value in positive):
            raise AnchorA2Error("positive masses, dimensions and solver values are required")
        if self.target_y_interval_m[1] <= self.target_y_interval_m[0]:
            raise AnchorA2Error("target vertical interval is invalid")
        if self.total_tether_length_m <= self.deployed_exit_length_m:
            raise AnchorA2Error("stored tether must exceed muzzle-exit deployed length")
        ratio = self.output_interval_s / self.physics_dt_s
        if abs(ratio - round(ratio)) > 1e-9:
            raise AnchorA2Error("physics step must divide output interval")


@dataclass(frozen=True)
class Sample:
    time_s: float
    state: str
    projectile_x_m: float
    projectile_y_m: float
    projectile_vx_m_per_s: float
    projectile_vy_m_per_s: float
    projectile_ax_m_per_s2: float
    projectile_ay_m_per_s2: float
    recoil_x_m: float
    recoil_y_m: float
    recoil_vx_m_per_s: float
    recoil_vy_m_per_s: float
    deployed_tether_length_m: float
    payout_speed_m_per_s: float
    chord_length_m: float
    tether_tension_n: float
    tether_midpoint_x_m: float
    tether_midpoint_y_m: float
    estimated_sag_m: float
    sag_to_chord_ratio: float
    projectile_drag_n: float
    tether_drag_n: float
    capstan_output_speed_rpm: float
    remaining_stored_tether_m: float


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[Sample, ...]
    events: tuple[dict[str, float | str], ...]
    summary: dict[str, float | str | bool]


def load_anchor_a2_scenario(path: str | Path) -> Scenario:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not str(data.get("anchor_a1_status", "")).startswith("approved"):
        raise AnchorA2Error("approved A1 handoff is required")
    handoff, geometry = data["a1_muzzle_exit_handoff"], data["geometry"]
    aero, tether = data["mass_and_aerodynamics"], data["reduced_tether"]
    support, env, solver = data["recoil_support"], data["environment"], data["solver"]
    baseline_target = _v2(geometry, "target_vertical_interval_y", "m")
    baseline_wind = _v2(aero, "wind_velocity", "m_per_s")
    baseline = {
        "angle": _m(geometry, "baseline_launch_angle_above_horizontal", "deg"),
        "area": _m(aero, "projectile_reference_area", "m2"),
        "cd": _m(aero, "projectile_drag_coefficient", "one"),
        "rho": _m(aero, "air_density", "kg_per_m3"),
        "wind": baseline_wind,
        "length": _m(tether, "total_stored_length", "m"),
    }
    cases: list[Case] = []
    for name, overrides in data["cases"].items():
        obstacle_data = overrides.get("obstacle")
        obstacle = None if obstacle_data is None else Obstacle(
            float(obstacle_data["x_min_m"]), float(obstacle_data["x_max_m"]),
            float(obstacle_data["y_min_m"]), float(obstacle_data["y_max_m"]),
        )
        cases.append(Case(
            name=name,
            launch_angle_deg=float(overrides.get("launch_angle_deg", baseline["angle"])),
            projectile_area_m2=float(overrides.get("projectile_area_m2", baseline["area"])),
            projectile_cd=float(overrides.get("projectile_cd", baseline["cd"])),
            air_density_kg_per_m3=float(overrides.get("air_density_kg_per_m3", baseline["rho"])),
            wind_velocity_m_per_s=tuple(float(v) for v in overrides.get("wind_velocity_m_per_s", baseline["wind"])),
            total_tether_length_m=float(overrides.get("total_tether_length_m", baseline["length"])),
            tether_enabled=bool(overrides.get("tether_enabled", True)),
            gravity_scale=float(overrides.get("gravity_scale", 1.0)),
            target_y_interval_m=tuple(float(v) for v in overrides.get("target_y_interval_m", baseline_target)),
            obstacle=obstacle,
        ))
    return Scenario(
        scenario_id=str(data["scenario_id"]),
        guide_world_position_m=_v2(geometry, "launcher_guide_world_position", "m"),
        launcher_stroke_m=_m(geometry, "launcher_stroke", "m"),
        target_x_m=_m(geometry, "target_vertical_plane_x", "m"),
        target_y_interval_m=baseline_target,
        ground_y_m=_m(geometry, "ground_y", "m"),
        projectile_radius_m=_m(geometry, "projectile_collision_radius", "m"),
        projectile_mass_kg=_m(aero, "projectile_mass", "kg"),
        recoil_body_mass_kg=_m(aero, "recoil_body_mass_excluding_tether", "kg"),
        projectile_exit_speed_m_per_s=_m(handoff, "projectile_speed", "m_per_s"),
        payout_exit_speed_m_per_s=_m(handoff, "relative_payout_speed", "m_per_s"),
        deployed_exit_length_m=_m(handoff, "deployed_tether_length", "m"),
        recoil_exit_displacement_m=_m(handoff, "recoil_displacement_along_launch_axis", "m"),
        recoil_exit_speed_m_per_s=_m(handoff, "recoil_speed_along_launch_axis", "m_per_s"),
        exit_tether_tension_n=_m(handoff, "projectile_tether_tension", "N"),
        projectile_area_m2=baseline["area"], projectile_cd=baseline["cd"],
        air_density_kg_per_m3=baseline["rho"], wind_velocity_m_per_s=baseline_wind,
        total_tether_length_m=baseline["length"],
        tether_linear_density_kg_per_m=_m(tether, "linear_density", "kg_per_m"),
        tether_diameter_m=_m(tether, "diameter", "m"),
        tether_cd=_m(tether, "normal_drag_coefficient", "one"),
        tether_stiffness_n_per_m=_m(tether, "axial_stiffness", "N_per_m"),
        tether_damping_n_s_per_m=_m(tether, "axial_damping", "N_s_per_m"),
        guide_drag_n=_m(tether, "constant_guide_drag", "N"),
        payout_damping_n_s_per_m=_m(tether, "payout_path_damping", "N_s_per_m"),
        payout_equivalent_mass_kg=_m(tether, "open_output_equivalent_inertia", "kg"),
        capstan_radius_m=_m(tether, "capstan_effective_radius", "m"),
        sag_tension_floor_n=_m(tether, "sag_tension_floor", "N"),
        recoil_support_stiffness_n_per_m=_m(support, "isotropic_linear_stiffness", "N_per_m"),
        recoil_support_damping_n_s_per_m=_m(support, "isotropic_linear_damping", "N_s_per_m"),
        gravity_m_per_s2=_m(env, "gravity", "m_per_s2"),
        physics_dt_s=_m(solver, "physics_time_step", "s"),
        output_interval_s=_m(solver, "output_interval", "s"),
        maximum_duration_s=_m(solver, "maximum_duration", "s"),
        cases=tuple(cases),
    )


def _norm(x: float, y: float) -> float:
    return math.hypot(x, y)


def _initial_state(s: Scenario, case: Case) -> tuple[float, ...]:
    angle = math.radians(case.launch_angle_deg)
    ux, uy = math.cos(angle), math.sin(angle)
    bx = s.recoil_exit_displacement_m * ux
    by = s.recoil_exit_displacement_m * uy
    bvx = s.recoil_exit_speed_m_per_s * ux
    bvy = s.recoil_exit_speed_m_per_s * uy
    guide_x, guide_y = s.guide_world_position_m
    px = guide_x + bx + s.deployed_exit_length_m * ux
    py = guide_y + by + s.deployed_exit_length_m * uy
    pvx = s.projectile_exit_speed_m_per_s * ux
    pvy = s.projectile_exit_speed_m_per_s * uy
    rest = s.deployed_exit_length_m - s.exit_tether_tension_n / s.tether_stiffness_n_per_m
    rest_v = s.payout_exit_speed_m_per_s
    if not case.tether_enabled:
        rest, rest_v = 0.0, 0.0
    return (px, py, pvx, pvy, bx, by, bvx, bvy, rest, rest_v)


def _forces(s: Scenario, case: Case, y: tuple[float, ...]) -> tuple[tuple[float, ...], dict[str, float]]:
    px, py, pvx, pvy, bx, by, bvx, bvy, rest, rest_v = y
    gx0, gy0 = s.guide_world_position_m
    gx, gy = gx0 + bx, gy0 + by
    dx, dy = px - gx, py - gy
    chord = max(_norm(dx, dy), 1e-12)
    ux, uy = dx / chord, dy / chord
    radial_v = (pvx - bvx) * ux + (pvy - bvy) * uy
    extension = chord - rest
    tension = 0.0
    if case.tether_enabled and extension > 0.0:
        tension = max(0.0, s.tether_stiffness_n_per_m * extension + s.tether_damping_n_s_per_m * (radial_v - rest_v))

    wx, wy = case.wind_velocity_m_per_s
    rvx, rvy = pvx - wx, pvy - wy
    rel_speed = _norm(rvx, rvy)
    projectile_drag_scale = 0.5 * case.air_density_kg_per_m3 * case.projectile_cd * case.projectile_area_m2 * rel_speed
    pdrag_x, pdrag_y = -projectile_drag_scale * rvx, -projectile_drag_scale * rvy

    mid_vx, mid_vy = 0.5 * (pvx + bvx) - wx, 0.5 * (pvy + bvy) - wy
    axial_mid = mid_vx * ux + mid_vy * uy
    normal_vx, normal_vy = mid_vx - axial_mid * ux, mid_vy - axial_mid * uy
    normal_speed = _norm(normal_vx, normal_vy)
    tether_drag_scale = 0.5 * case.air_density_kg_per_m3 * s.tether_cd * s.tether_diameter_m * max(rest, 0.0) * normal_speed if case.tether_enabled else 0.0
    tdrag_x, tdrag_y = -tether_drag_scale * normal_vx, -tether_drag_scale * normal_vy
    tether_drag = _norm(tdrag_x, tdrag_y)

    deployed_mass = s.tether_linear_density_kg_per_m * max(rest, 0.0) if case.tether_enabled else 0.0
    stored_mass = s.tether_linear_density_kg_per_m * max(case.total_tether_length_m - max(rest, 0.0), 0.0) if case.tether_enabled else 0.0
    mp = s.projectile_mass_kg + 0.5 * deployed_mass
    mb = s.recoil_body_mass_kg + stored_mass + 0.5 * deployed_mass
    gravity = s.gravity_m_per_s2 * case.gravity_scale
    pfx = pdrag_x + 0.5 * tdrag_x - tension * ux
    pfy = pdrag_y + 0.5 * tdrag_y - tension * uy - mp * gravity
    bfx = -s.recoil_support_stiffness_n_per_m * bx - s.recoil_support_damping_n_s_per_m * bvx + tension * ux + 0.5 * tdrag_x
    bfy = -s.recoil_support_stiffness_n_per_m * by - s.recoil_support_damping_n_s_per_m * bvy + tension * uy + 0.5 * tdrag_y

    if not case.tether_enabled:
        rest_a = 0.0
    elif rest_v > 0.0 or tension > s.guide_drag_n:
        rest_a = (tension - s.guide_drag_n - s.payout_damping_n_s_per_m * rest_v) / s.payout_equivalent_mass_kg
    else:
        rest_a = max(0.0, (tension - s.guide_drag_n) / s.payout_equivalent_mass_kg)

    transverse_weight = s.tether_linear_density_kg_per_m * gravity * abs(ux)
    transverse_drag_per_m = tether_drag / max(rest, 1e-12)
    sag = (transverse_weight + transverse_drag_per_m) * chord * chord / (8.0 * max(tension, s.sag_tension_floor_n)) if case.tether_enabled else 0.0
    sag = min(sag, 0.45 * chord)
    midpoint_x = 0.5 * (gx + px) + sag * uy
    midpoint_y = 0.5 * (gy + py) - sag * abs(ux)
    deriv = (pvx, pvy, pfx / mp, pfy / mp, bvx, bvy, bfx / mb, bfy / mb, rest_v, rest_a)
    diag = {
        "chord": chord, "tension": tension, "projectile_drag": _norm(pdrag_x, pdrag_y),
        "tether_drag": tether_drag, "sag": sag, "midpoint_x": midpoint_x,
        "midpoint_y": midpoint_y, "projectile_ax": pfx / mp, "projectile_ay": pfy / mp,
    }
    return deriv, diag


def _rk4_step(s: Scenario, case: Case, y: tuple[float, ...], dt: float) -> tuple[float, ...]:
    def deriv(state: tuple[float, ...]) -> tuple[float, ...]:
        return _forces(s, case, state)[0]
    def add(base: tuple[float, ...], delta: tuple[float, ...], scale: float) -> tuple[float, ...]:
        return tuple(a + scale * b for a, b in zip(base, delta))
    k1 = deriv(y); k2 = deriv(add(y, k1, dt / 2.0)); k3 = deriv(add(y, k2, dt / 2.0)); k4 = deriv(add(y, k3, dt))
    out = tuple(a + dt * (b + 2.0 * c + 2.0 * d + e) / 6.0 for a, b, c, d, e in zip(y, k1, k2, k3, k4))
    values = list(out)
    values[9] = max(0.0, values[9])
    if values[8] >= case.total_tether_length_m:
        values[8] = case.total_tether_length_m
        values[9] = 0.0
    return tuple(values)


def _sample(s: Scenario, case: Case, time_s: float, state: str, y: tuple[float, ...]) -> Sample:
    deriv, d = _forces(s, case, y)
    return Sample(
        time_s, state, y[0], y[1], y[2], y[3], d["projectile_ax"], d["projectile_ay"],
        y[4], y[5], y[6], y[7], y[8], y[9], d["chord"], d["tension"],
        d["midpoint_x"], d["midpoint_y"], d["sag"], d["sag"] / max(d["chord"], 1e-12),
        d["projectile_drag"], d["tether_drag"], y[9] / (2.0 * math.pi * s.capstan_radius_m) * 60.0,
        max(0.0, case.total_tether_length_m - y[8]),
    )


def _segment_box_hit(x0: float, y0: float, x1: float, y1: float, box: Obstacle, radius: float) -> float | None:
    xmin, xmax = box.x_min_m - radius, box.x_max_m + radius
    ymin, ymax = box.y_min_m - radius, box.y_max_m + radius
    dx, dy = x1 - x0, y1 - y0
    lo, hi = 0.0, 1.0
    for p, q in ((-dx, x0 - xmin), (dx, xmax - x0), (-dy, y0 - ymin), (dy, ymax - y0)):
        if abs(p) < 1e-15:
            if q < 0.0:
                return None
        else:
            r = q / p
            if p < 0.0: lo = max(lo, r)
            else: hi = min(hi, r)
            if lo > hi: return None
    return lo


def _interpolate(a: tuple[float, ...], b: tuple[float, ...], fraction: float) -> tuple[float, ...]:
    return tuple(x + fraction * (y - x) for x, y in zip(a, b))


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    dt = s.physics_dt_s if dt_s is None else dt_s
    if dt <= 0.0 or abs(s.output_interval_s / dt - round(s.output_interval_s / dt)) > 1e-9:
        raise AnchorA2Error("time step must be positive and divide the output interval")
    stride = round(s.output_interval_s / dt)
    y = _initial_state(s, case)
    samples: list[Sample] = [_sample(s, case, 0.0, "MUZZLE_EXIT_HANDOFF", y)]
    events: list[dict[str, float | str]] = [{"event": "a1_muzzle_exit_handoff", "time_s": 0.0}]
    terminal = "TIMEOUT"
    terminal_time = s.maximum_duration_s
    contact_y = math.nan
    steps = round(s.maximum_duration_s / dt)
    for index in range(1, steps + 1):
        time_s = index * dt
        old = y
        y = _rk4_step(s, case, y, dt)
        fraction: float | None = None
        event_name = ""
        if case.obstacle is not None:
            fraction = _segment_box_hit(old[0], old[1], y[0], y[1], case.obstacle, s.projectile_radius_m)
            if fraction is not None:
                terminal, event_name = "OBSTACLE_INTERSECTION", "obstacle_intersection"
        if fraction is None and old[1] - s.projectile_radius_m > s.ground_y_m >= y[1] - s.projectile_radius_m:
            fraction = (old[1] - s.projectile_radius_m - s.ground_y_m) / max(old[1] - y[1], 1e-15)
            terminal, event_name = "GROUND_INTERSECTION", "ground_intersection"
        target_centre_x = s.target_x_m - s.projectile_radius_m
        if fraction is None and old[0] < target_centre_x <= y[0]:
            fraction = (target_centre_x - old[0]) / max(y[0] - old[0], 1e-15)
            at = _interpolate(old, y, fraction)
            contact_y = at[1]
            if case.target_y_interval_m[0] - s.projectile_radius_m <= contact_y <= case.target_y_interval_m[1] + s.projectile_radius_m:
                terminal, event_name = "TARGET_INTERSECTION_NO_CAPTURE_MODEL", "target_intersection"
            elif contact_y < case.target_y_interval_m[0]:
                terminal, event_name = "MISSED_TARGET_LOW", "target_plane_miss_low"
            else:
                terminal, event_name = "MISSED_TARGET_HIGH", "target_plane_miss_high"
        if fraction is None and case.tether_enabled and y[8] >= case.total_tether_length_m - 1e-12:
            fraction = 1.0
            terminal, event_name = "TETHER_EXHAUSTED_BEFORE_TARGET", "stored_tether_exhausted"
        if fraction is not None:
            y = _interpolate(old, y, fraction)
            terminal_time = (index - 1 + fraction) * dt
            events.append({"event": event_name, "time_s": terminal_time})
            break
        if index % stride == 0:
            samples.append(_sample(s, case, time_s, "FREE_FLIGHT_WITH_TETHER_PAYOUT", y))
    final = _sample(s, case, terminal_time, terminal, y)
    if abs(samples[-1].time_s - final.time_s) > 1e-12 or samples[-1].state != terminal:
        samples.append(final)
    speed = _norm(final.projectile_vx_m_per_s, final.projectile_vy_m_per_s)
    incidence = math.degrees(math.atan2(final.projectile_vy_m_per_s, final.projectile_vx_m_per_s))
    summary: dict[str, float | str | bool] = {
        "case": case.name, "terminal_state": terminal,
        "target_intersection": terminal == "TARGET_INTERSECTION_NO_CAPTURE_MODEL",
        "capture_claimed": False, "terminal_time_s": terminal_time,
        "terminal_x_m": final.projectile_x_m, "terminal_y_m": final.projectile_y_m,
        "target_surface_x_m": s.target_x_m,
        "target_plane_y_m": contact_y, "terminal_speed_m_per_s": speed,
        "incidence_angle_from_target_normal_deg": incidence,
        "peak_projectile_speed_m_per_s": max(_norm(r.projectile_vx_m_per_s, r.projectile_vy_m_per_s) for r in samples),
        "peak_tether_tension_n": max(r.tether_tension_n for r in samples),
        "peak_payout_speed_m_per_s": max(r.payout_speed_m_per_s for r in samples),
        "peak_capstan_output_speed_rpm": max(r.capstan_output_speed_rpm for r in samples),
        "maximum_deployed_tether_m": max(r.deployed_tether_length_m for r in samples),
        "maximum_estimated_sag_m": max(r.estimated_sag_m for r in samples),
        "maximum_sag_to_chord_ratio": max(r.sag_to_chord_ratio for r in samples),
        "maximum_projectile_drag_n": max(r.projectile_drag_n for r in samples),
        "maximum_tether_drag_n": max(r.tether_drag_n for r in samples),
        "peak_recoil_displacement_m": max(_norm(r.recoil_x_m, r.recoil_y_m) for r in samples),
        "peak_recoil_speed_m_per_s": max(_norm(r.recoil_vx_m_per_s, r.recoil_vy_m_per_s) for r in samples),
        "terminal_recoil_x_m": final.recoil_x_m,
        "terminal_recoil_y_m": final.recoil_y_m,
        "terminal_recoil_vx_m_per_s": final.recoil_vx_m_per_s,
        "terminal_recoil_vy_m_per_s": final.recoil_vy_m_per_s,
        "terminal_tether_chord_length_m": final.chord_length_m,
        "terminal_deployed_tether_length_m": final.deployed_tether_length_m,
        "shared_tether_stiffness_n_per_m": s.tether_stiffness_n_per_m,
    }
    return Result(case, tuple(samples), tuple(events), summary)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def vacuum_ballistic_check(s: Scenario) -> dict[str, float]:
    case = next(c for c in s.cases if c.name == "vacuum_no_tether")
    result = simulate_case(s, case)
    angle = math.radians(case.launch_angle_deg)
    x0 = s.guide_world_position_m[0] + s.recoil_exit_displacement_m * math.cos(angle) + s.deployed_exit_length_m * math.cos(angle)
    y0 = s.guide_world_position_m[1] + s.recoil_exit_displacement_m * math.sin(angle) + s.deployed_exit_length_m * math.sin(angle)
    vx = s.projectile_exit_speed_m_per_s * math.cos(angle)
    vy = s.projectile_exit_speed_m_per_s * math.sin(angle)
    time = (s.target_x_m - s.projectile_radius_m - x0) / vx
    expected_y = y0 + vy * time - 0.5 * s.gravity_m_per_s2 * time * time
    return {"analytic_target_y_m": expected_y, "simulated_target_y_m": float(result.summary["target_plane_y_m"]), "absolute_difference_m": abs(expected_y - float(result.summary["target_plane_y_m"]))}


def mirror_check(s: Scenario) -> dict[str, float]:
    up = simulate_case(s, next(c for c in s.cases if c.name == "zero_g_mirror_up"))
    down = simulate_case(s, next(c for c in s.cases if c.name == "zero_g_mirror_down"))
    centre = s.guide_world_position_m[1]
    reflected_down = 2.0 * centre - float(down.summary["target_plane_y_m"])
    return {"up_target_y_m": float(up.summary["target_plane_y_m"]), "reflected_down_target_y_m": reflected_down, "absolute_difference_m": abs(float(up.summary["target_plane_y_m"]) - reflected_down)}


def convergence_check(s: Scenario) -> dict[str, float]:
    case = next(c for c in s.cases if c.name == "nominal_33_5_degree")
    coarse = simulate_case(s, case)
    fine_s = replace(s, output_interval_s=s.output_interval_s / 2.0)
    fine = simulate_case(fine_s, case, dt_s=s.physics_dt_s / 2.0)
    return {
        "target_y_difference_m": abs(float(coarse.summary["target_plane_y_m"]) - float(fine.summary["target_plane_y_m"])),
        "terminal_speed_difference_m_per_s": abs(float(coarse.summary["terminal_speed_m_per_s"]) - float(fine.summary["terminal_speed_m_per_s"])),
        "peak_tension_difference_n": abs(float(coarse.summary["peak_tether_tension_n"]) - float(fine.summary["peak_tether_tension_n"])),
    }


def evaluate_acceptance(s: Scenario, results: dict[str, Result]) -> dict[str, bool]:
    nominal = results["nominal_33_5_degree"].summary
    low = results["low_27_degree"].summary
    high = results["high_40_degree"].summary
    drag = results["large_projectile_drag"].summary
    short = results["five_metre_tether"].summary
    obstacle = results["midcourse_obstacle"].summary
    vacuum = vacuum_ballistic_check(s)
    mirror = mirror_check(s)
    conv = convergence_check(s)
    return {
        "nominal_finite_target_is_intersected": bool(nominal["target_intersection"]),
        "target_intersection_never_claims_capture": all(not bool(r.summary["capture_claimed"]) for r in results.values()),
        "under_and_over_aim_remain_visible_misses": str(low["terminal_state"]) == "MISSED_TARGET_LOW" and str(high["terminal_state"]) == "MISSED_TARGET_HIGH",
        "larger_drag_reduces_terminal_speed": float(drag["terminal_speed_m_per_s"]) < float(nominal["terminal_speed_m_per_s"]),
        "short_tether_exhaustion_is_explicit": str(short["terminal_state"]) == "TETHER_EXHAUSTED_BEFORE_TARGET",
        "obstacle_intersection_preempts_target": str(obstacle["terminal_state"]) == "OBSTACLE_INTERSECTION",
        "vacuum_no_tether_matches_analytic_ballistics": vacuum["absolute_difference_m"] < 1e-5,
        "zero_gravity_planar_mirror_symmetry_passes": mirror["absolute_difference_m"] < 1e-5,
        "payout_and_sag_outputs_are_finite": all(math.isfinite(float(v)) for r in results.values() for v in (r.summary["maximum_deployed_tether_m"], r.summary["maximum_estimated_sag_m"], r.summary["maximum_sag_to_chord_ratio"])),
        "time_step_refinement_is_converged": conv["target_y_difference_m"] < 0.0005 and conv["terminal_speed_difference_m_per_s"] < 0.002 and conv["peak_tension_difference_n"] < 1.0,
    }
