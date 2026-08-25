"""Track A1: transparent 1D prescribed-force launch and tether payout model."""

from __future__ import annotations

from dataclasses import dataclass, replace
import json
import math
from pathlib import Path
from typing import Any


class AnchorA1Error(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value = float(item["value"])
        actual = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AnchorA1Error(f"invalid measurement {key!r}") from exc
    if actual != unit or not math.isfinite(value):
        raise AnchorA1Error(f"{key!r} must be finite and use {unit!r}")
    return value


@dataclass(frozen=True)
class Case:
    name: str
    peak_force_n: float
    guide_drag_n: float
    launch_axis_angle_deg: float
    recoil_stiffness_n_per_m: float
    recoil_damping_n_s_per_m: float
    optional_spool_enabled: bool
    capstan_speed_screen_rpm: float


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    target_distance_m: float
    projectile_mass_kg: float
    recoil_body_mass_kg: float
    total_tether_length_m: float
    tether_linear_density_kg_per_m: float
    launch_axis_angle_deg: float
    peak_force_n: float
    launcher_stroke_m: float
    trigger_request_time_s: float
    trigger_authorized_time_s: float
    physical_force_start_time_s: float
    guide_drag_n: float
    capstan_output_inertia_kg_m2: float
    capstan_radius_m: float
    capstan_speed_screen_rpm: float
    commercial_reference_speed_rpm: float
    motor_gearbox_inertia_kg_m2: float
    motor_gearbox_speed_rpm: float
    optional_spool_enabled: bool
    optional_spool_inertia_kg_m2: float
    optional_spool_radius_m: float
    optional_spool_speed_screen_rpm: float
    recoil_stiffness_n_per_m: float
    recoil_damping_n_s_per_m: float
    gravity_m_per_s2: float
    physics_dt_s: float
    output_interval_s: float
    maximum_duration_s: float
    cases: tuple[Case, ...]

    @property
    def tether_mass_kg(self) -> float:
        return self.total_tether_length_m * self.tether_linear_density_kg_per_m

    @property
    def total_translating_mass_kg(self) -> float:
        return self.recoil_body_mass_kg + self.projectile_mass_kg + self.tether_mass_kg

    def __post_init__(self) -> None:
        positive = (
            self.target_distance_m,
            self.projectile_mass_kg,
            self.recoil_body_mass_kg,
            self.total_tether_length_m,
            self.launcher_stroke_m,
            self.capstan_radius_m,
            self.physics_dt_s,
            self.output_interval_s,
            self.maximum_duration_s,
        )
        if any(value <= 0.0 for value in positive):
            raise AnchorA1Error("positive dimensions, masses and solver settings are required")
        if self.target_distance_m > self.total_tether_length_m:
            raise AnchorA1Error("target exceeds stored tether length")
        if self.output_interval_s < self.physics_dt_s:
            raise AnchorA1Error("output interval must not be smaller than physics step")
        if not self.trigger_request_time_s <= self.trigger_authorized_time_s <= self.physical_force_start_time_s:
            raise AnchorA1Error("remote trigger times are out of order")


@dataclass(frozen=True)
class Sample:
    time_s: float
    state: str
    projectile_position_m: float
    projectile_velocity_m_per_s: float
    projectile_acceleration_m_per_s2: float
    relative_payout_m: float
    payout_speed_m_per_s: float
    recoil_position_m: float
    recoil_velocity_m_per_s: float
    launcher_force_n: float
    guide_drag_n: float
    projectile_tether_tension_n: float
    deployed_tether_mass_kg: float
    projectile_kinetic_energy_j: float
    tether_kinetic_energy_j: float
    recoil_kinetic_energy_j: float
    rotating_hardware_energy_j: float
    capstan_output_speed_rpm: float
    storage_spool_speed_rpm: float
    motor_gearbox_speed_rpm: float
    launch_work_j: float
    guide_drag_work_j: float
    gravity_potential_j: float
    recoil_spring_energy_j: float
    recoil_damping_loss_j: float
    energy_residual_j: float
    total_axis_momentum_kg_m_per_s: float


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[Sample, ...]
    events: tuple[dict[str, float | str], ...]
    summary: dict[str, float | str | bool]


def load_anchor_a1_scenario(path: str | Path) -> Scenario:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("anchor_a0_status") != "approved":
        raise AnchorA1Error("approved A0 specification is required")
    gm, launcher = data["geometry_and_mass"], data["synthetic_launcher"]
    payout, support = data["payout_path"], data["recoil_support"]
    environment, solver = data["environment"], data["solver"]
    baseline = {
        "peak_force_n": _m(launcher, "peak_force", "N"),
        "guide_drag_n": _m(payout, "constant_guide_drag", "N"),
        "launch_axis_angle_deg": _m(gm, "launch_axis_angle_above_horizontal", "deg"),
        "recoil_stiffness_n_per_m": _m(support, "linear_stiffness", "N_per_m"),
        "recoil_damping_n_s_per_m": _m(support, "linear_damping", "N_s_per_m"),
        "optional_spool_enabled": bool(payout["optional_storage_spool_enabled"]),
        "capstan_speed_screen_rpm": _m(payout, "custom_output_rotor_speed_screen", "rpm"),
    }
    cases = []
    for name, overrides in data["cases"].items():
        cases.append(Case(
            name=name,
            peak_force_n=float(overrides.get("peak_force_N", baseline["peak_force_n"])),
            guide_drag_n=float(overrides.get("constant_guide_drag_N", baseline["guide_drag_n"])),
            launch_axis_angle_deg=float(overrides.get("launch_axis_angle_deg", baseline["launch_axis_angle_deg"])),
            recoil_stiffness_n_per_m=float(overrides.get("recoil_stiffness_N_per_m", baseline["recoil_stiffness_n_per_m"])),
            recoil_damping_n_s_per_m=float(overrides.get("recoil_damping_N_s_per_m", baseline["recoil_damping_n_s_per_m"])),
            optional_spool_enabled=bool(overrides.get("optional_storage_spool_enabled", baseline["optional_spool_enabled"])),
            capstan_speed_screen_rpm=float(overrides.get("capstan_speed_screen_rpm", baseline["capstan_speed_screen_rpm"])),
        ))
    return Scenario(
        scenario_id=str(data["scenario_id"]),
        target_distance_m=_m(gm, "target_distance", "m"),
        projectile_mass_kg=_m(gm, "projectile_mass", "kg"),
        recoil_body_mass_kg=_m(gm, "recoil_body_mass_excluding_projectile_and_tether", "kg"),
        total_tether_length_m=_m(gm, "total_tether_length", "m"),
        tether_linear_density_kg_per_m=_m(gm, "tether_linear_density", "kg_per_m"),
        launch_axis_angle_deg=baseline["launch_axis_angle_deg"],
        peak_force_n=baseline["peak_force_n"],
        launcher_stroke_m=_m(launcher, "stroke", "m"),
        trigger_request_time_s=_m(launcher, "trigger_request_time", "s"),
        trigger_authorized_time_s=_m(launcher, "trigger_authorized_time", "s"),
        physical_force_start_time_s=_m(launcher, "physical_force_start_time", "s"),
        guide_drag_n=baseline["guide_drag_n"],
        capstan_output_inertia_kg_m2=_m(payout, "rotating_capstan_and_output_clutch_half_inertia", "kg_m2"),
        capstan_radius_m=_m(payout, "capstan_effective_radius", "m"),
        capstan_speed_screen_rpm=baseline["capstan_speed_screen_rpm"],
        commercial_reference_speed_rpm=_m(payout, "commercial_reference_clutch_speed", "rpm"),
        motor_gearbox_inertia_kg_m2=_m(payout, "motor_and_gearbox_side_inertia", "kg_m2"),
        motor_gearbox_speed_rpm=_m(payout, "motor_and_gearbox_side_speed_during_launch", "rpm"),
        optional_spool_enabled=baseline["optional_spool_enabled"],
        optional_spool_inertia_kg_m2=_m(payout, "optional_storage_spool_inertia", "kg_m2"),
        optional_spool_radius_m=_m(payout, "optional_storage_spool_core_radius", "m"),
        optional_spool_speed_screen_rpm=_m(payout, "optional_storage_spool_speed_screen", "rpm"),
        recoil_stiffness_n_per_m=baseline["recoil_stiffness_n_per_m"],
        recoil_damping_n_s_per_m=baseline["recoil_damping_n_s_per_m"],
        gravity_m_per_s2=_m(environment, "gravity", "m_per_s2"),
        physics_dt_s=_m(solver, "physics_time_step", "s"),
        output_interval_s=_m(solver, "output_interval", "s"),
        maximum_duration_s=_m(solver, "maximum_duration", "s"),
        cases=tuple(cases),
    )


def launcher_force_n(s: Scenario, case: Case, payout_m: float, time_s: float) -> float:
    if time_s < s.physical_force_start_time_s or payout_m >= s.launcher_stroke_m:
        return 0.0
    return case.peak_force_n * max(0.0, 1.0 - payout_m / s.launcher_stroke_m)


def analytic_launch_work_j(s: Scenario, case: Case, payout_m: float) -> float:
    travel = min(max(payout_m, 0.0), s.launcher_stroke_m)
    return case.peak_force_n * (travel - travel * travel / (2.0 * s.launcher_stroke_m))


def _rotating_equivalent_mass(s: Scenario, case: Case) -> float:
    value = s.capstan_output_inertia_kg_m2 / (s.capstan_radius_m * s.capstan_radius_m)
    if case.optional_spool_enabled:
        value += s.optional_spool_inertia_kg_m2 / (s.optional_spool_radius_m * s.optional_spool_radius_m)
    return value


def _derivatives(s: Scenario, case: Case, time_s: float, y: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    recoil_x, recoil_v, payout, payout_v = y
    if time_s < s.physical_force_start_time_s:
        return 0.0, 0.0, 0.0, 0.0
    mu = s.tether_linear_density_kg_per_m
    m_bb = s.total_translating_mass_kg
    m_bq = s.projectile_mass_kg + 0.5 * mu * max(payout, 0.0)
    m_qq = s.projectile_mass_kg + (mu * max(payout, 0.0) / 3.0) + _rotating_equivalent_mass(s, case)
    force = launcher_force_n(s, case, payout, time_s)
    gravity_axis = s.gravity_m_per_s2 * math.sin(math.radians(case.launch_axis_angle_deg))
    guide = case.guide_drag_n if payout_v > 0.0 or force > case.guide_drag_n else 0.0
    rhs_b = -case.recoil_stiffness_n_per_m * recoil_x - case.recoil_damping_n_s_per_m * recoil_v - 0.5 * mu * payout_v * payout_v
    rhs_q = force - guide - (s.projectile_mass_kg + mu * max(payout, 0.0)) * gravity_axis - (mu / 6.0) * payout_v * payout_v
    determinant = m_bb * m_qq - m_bq * m_bq
    if determinant <= 0.0:
        raise AnchorA1Error("non-positive generalized mass matrix")
    recoil_a = (rhs_b * m_qq - rhs_q * m_bq) / determinant
    payout_a = (m_bb * rhs_q - m_bq * rhs_b) / determinant
    return recoil_v, recoil_a, payout_v, payout_a


def _rk4_step(s: Scenario, case: Case, time_s: float, y: tuple[float, float, float, float], dt: float) -> tuple[float, float, float, float]:
    def add(base: tuple[float, ...], delta: tuple[float, ...], scale: float) -> tuple[float, ...]:
        return tuple(a + scale * b for a, b in zip(base, delta))
    k1 = _derivatives(s, case, time_s, y)
    k2 = _derivatives(s, case, time_s + dt / 2.0, add(y, k1, dt / 2.0))
    k3 = _derivatives(s, case, time_s + dt / 2.0, add(y, k2, dt / 2.0))
    k4 = _derivatives(s, case, time_s + dt, add(y, k3, dt))
    return tuple(a + dt * (b + 2.0 * c + 2.0 * d + e) / 6.0 for a, b, c, d, e in zip(y, k1, k2, k3, k4))


def _sample(s: Scenario, case: Case, time_s: float, y: tuple[float, float, float, float], damping_loss_j: float, state: str) -> Sample:
    b, b_v, q, q_v = y
    mu = s.tether_linear_density_kg_per_m
    deployed = mu * max(q, 0.0)
    projectile_v = b_v + q_v
    projectile_ke = 0.5 * s.projectile_mass_kg * projectile_v * projectile_v
    tether_ke = 0.5 * s.tether_mass_kg * b_v * b_v + 0.5 * mu * max(q, 0.0) * b_v * q_v + (mu * max(q, 0.0) * q_v * q_v / 6.0)
    recoil_ke = 0.5 * s.recoil_body_mass_kg * b_v * b_v
    capstan_ke = 0.5 * s.capstan_output_inertia_kg_m2 * (q_v / s.capstan_radius_m) ** 2
    spool_ke = 0.0
    spool_rpm = 0.0
    if case.optional_spool_enabled:
        spool_ke = 0.5 * s.optional_spool_inertia_kg_m2 * (q_v / s.optional_spool_radius_m) ** 2
        spool_rpm = q_v / (2.0 * math.pi * s.optional_spool_radius_m) * 60.0
    gravity_axis = s.gravity_m_per_s2 * math.sin(math.radians(case.launch_axis_angle_deg))
    gravity_pe = s.projectile_mass_kg * gravity_axis * max(q, 0.0) + 0.5 * mu * gravity_axis * max(q, 0.0) ** 2
    spring_e = 0.5 * case.recoil_stiffness_n_per_m * b * b
    derivatives = _derivatives(s, case, time_s, y)
    projectile_acceleration = derivatives[1] + derivatives[3]
    tether_tension = max(
        0.0,
        launcher_force_n(s, case, q, time_s)
        - s.projectile_mass_kg * gravity_axis
        - s.projectile_mass_kg * projectile_acceleration,
    )
    launch_work = analytic_launch_work_j(s, case, q)
    drag_work = case.guide_drag_n * max(q, 0.0)
    kinetic = projectile_ke + tether_ke + recoil_ke + capstan_ke + spool_ke
    residual = launch_work - kinetic - gravity_pe - spring_e - damping_loss_j - drag_work
    momentum = s.total_translating_mass_kg * b_v + (s.projectile_mass_kg + 0.5 * mu * max(q, 0.0)) * q_v
    return Sample(
        time_s=time_s,
        state=state,
        projectile_position_m=b + q,
        projectile_velocity_m_per_s=projectile_v,
        projectile_acceleration_m_per_s2=projectile_acceleration,
        relative_payout_m=q,
        payout_speed_m_per_s=q_v,
        recoil_position_m=b,
        recoil_velocity_m_per_s=b_v,
        launcher_force_n=launcher_force_n(s, case, q, time_s),
        guide_drag_n=case.guide_drag_n if q_v > 0.0 else 0.0,
        projectile_tether_tension_n=tether_tension,
        deployed_tether_mass_kg=deployed,
        projectile_kinetic_energy_j=projectile_ke,
        tether_kinetic_energy_j=tether_ke,
        recoil_kinetic_energy_j=recoil_ke,
        rotating_hardware_energy_j=capstan_ke + spool_ke,
        capstan_output_speed_rpm=q_v / (2.0 * math.pi * s.capstan_radius_m) * 60.0,
        storage_spool_speed_rpm=spool_rpm,
        motor_gearbox_speed_rpm=s.motor_gearbox_speed_rpm,
        launch_work_j=launch_work,
        guide_drag_work_j=drag_work,
        gravity_potential_j=gravity_pe,
        recoil_spring_energy_j=spring_e,
        recoil_damping_loss_j=damping_loss_j,
        energy_residual_j=residual,
        total_axis_momentum_kg_m_per_s=momentum,
    )


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    dt = s.physics_dt_s if dt_s is None else dt_s
    if dt <= 0.0 or abs(s.output_interval_s / dt - round(s.output_interval_s / dt)) > 1e-9:
        raise AnchorA1Error("time step must divide output interval")
    output_stride = round(s.output_interval_s / dt)
    y = (0.0, 0.0, 0.0, 0.0)
    damping_loss = 0.0
    samples: list[Sample] = []
    events: list[dict[str, float | str]] = [
        {"event": "trigger_requested", "time_s": s.trigger_request_time_s},
        {"event": "trigger_authorized", "time_s": s.trigger_authorized_time_s},
        {"event": "physical_force_enabled", "time_s": s.physical_force_start_time_s},
        {"event": "clutch_verified_open", "time_s": s.trigger_authorized_time_s},
        {"event": "motor_gearbox_brake_verified_applied", "time_s": s.trigger_authorized_time_s},
    ]
    terminal = "TIMEOUT"
    terminal_time_s = s.maximum_duration_s
    steps = round(s.maximum_duration_s / dt)
    for index in range(steps + 1):
        time_s = index * dt
        if time_s < s.trigger_authorized_time_s:
            state = "TRIGGER_REQUESTED"
        elif time_s < s.physical_force_start_time_s:
            state = "ARMED_FOR_LAUNCH"
        elif y[2] < s.launcher_stroke_m:
            state = "LAUNCHING"
        else:
            state = "FREE_FLIGHT_PAYOUT"
        if index % output_stride == 0:
            samples.append(_sample(s, case, time_s, y, damping_loss, state))
        if y[0] + y[2] >= s.target_distance_m:
            terminal = "ARRIVED_AT_TARGET_PLANE"
            terminal_time_s = time_s
            events.append({"event": "target_plane_arrival", "time_s": time_s})
            break
        if y[2] >= s.total_tether_length_m:
            terminal = "OUT_OF_TETHER_BEFORE_TARGET"
            terminal_time_s = time_s
            events.append({"event": "stored_tether_exhausted", "time_s": time_s})
            break
        if time_s > s.physical_force_start_time_s and y[2] > s.launcher_stroke_m and y[3] <= 0.0:
            terminal = "STALLED_BEFORE_TARGET"
            terminal_time_s = time_s
            events.append({"event": "payout_stalled", "time_s": time_s})
            break
        old_b_v = y[1]
        y_new = _rk4_step(s, case, time_s, y, dt)
        damping_loss += case.recoil_damping_n_s_per_m * 0.5 * (old_b_v * old_b_v + y_new[1] * y_new[1]) * dt
        y = y_new
    final_state = terminal
    final_sample = _sample(s, case, terminal_time_s, y, damping_loss, final_state)
    if not samples or abs(samples[-1].time_s - final_sample.time_s) > 1e-12 or samples[-1].state != terminal:
        samples.append(final_sample)
    peak_capstan_rpm = max(abs(row.capstan_output_speed_rpm) for row in samples)
    peak_spool_rpm = max(abs(row.storage_spool_speed_rpm) for row in samples)
    final = samples[-1]
    summary: dict[str, float | str | bool] = {
        "case": case.name,
        "terminal_state": terminal,
        "arrived": terminal == "ARRIVED_AT_TARGET_PLANE",
        "arrival_time_s": final.time_s if terminal == "ARRIVED_AT_TARGET_PLANE" else -1.0,
        "arrival_projectile_speed_m_per_s": final.projectile_velocity_m_per_s if terminal == "ARRIVED_AT_TARGET_PLANE" else 0.0,
        "maximum_relative_payout_m": max(row.relative_payout_m for row in samples),
        "peak_payout_speed_m_per_s": max(row.payout_speed_m_per_s for row in samples),
        "peak_capstan_output_speed_rpm": peak_capstan_rpm,
        "peak_storage_spool_speed_rpm": peak_spool_rpm,
        "capstan_output_speed_screen_rpm": case.capstan_speed_screen_rpm,
        "required_capstan_speed_rating_with_1_25_overspeed_factor_rpm": 1.25 * peak_capstan_rpm,
        "capstan_speed_screen_passed": 1.25 * peak_capstan_rpm <= case.capstan_speed_screen_rpm,
        "required_storage_spool_speed_rating_with_1_25_overspeed_factor_rpm": 1.25 * peak_spool_rpm,
        "storage_spool_speed_screen_passed": (not case.optional_spool_enabled) or 1.25 * peak_spool_rpm <= s.optional_spool_speed_screen_rpm,
        "motor_gearbox_side_peak_speed_rpm": max(abs(row.motor_gearbox_speed_rpm) for row in samples),
        "peak_recoil_speed_m_per_s": max(abs(row.recoil_velocity_m_per_s) for row in samples),
        "peak_recoil_displacement_m": max(abs(row.recoil_position_m) for row in samples),
        "peak_projectile_tether_tension_n": max(row.projectile_tether_tension_n for row in samples),
        "peak_projectile_acceleration_m_per_s2": max(abs(row.projectile_acceleration_m_per_s2) for row in samples),
        "launcher_work_j": final.launch_work_j,
        "guide_drag_work_j": final.guide_drag_work_j,
        "projectile_kinetic_energy_j": final.projectile_kinetic_energy_j,
        "tether_kinetic_energy_j": final.tether_kinetic_energy_j,
        "rotating_hardware_energy_j": final.rotating_hardware_energy_j,
        "recoil_kinetic_energy_j": final.recoil_kinetic_energy_j,
        "gravity_potential_j": final.gravity_potential_j,
        "recoil_spring_energy_j": final.recoil_spring_energy_j,
        "recoil_damping_loss_j": final.recoil_damping_loss_j,
        "energy_residual_j": final.energy_residual_j,
        "maximum_absolute_energy_residual_j": max(abs(row.energy_residual_j) for row in samples),
        "final_axis_momentum_kg_m_per_s": final.total_axis_momentum_kg_m_per_s,
    }
    return Result(case, tuple(samples), tuple(events), summary)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def zero_tether_hand_check(s: Scenario) -> dict[str, float]:
    case = replace(next(row for row in s.cases if row.name == "nominal_flaked_horizontal"), guide_drag_n=0.0)
    clean = replace(s, tether_linear_density_kg_per_m=0.0, capstan_output_inertia_kg_m2=0.0)
    result = simulate_case(clean, case)
    reduced_mass = clean.projectile_mass_kg * clean.recoil_body_mass_kg / (clean.projectile_mass_kg + clean.recoil_body_mass_kg)
    expected_relative_speed = math.sqrt(2.0 * 0.5 * case.peak_force_n * clean.launcher_stroke_m / reduced_mass)
    actual_exit = min(result.samples, key=lambda row: abs(row.relative_payout_m - clean.launcher_stroke_m))
    return {
        "expected_relative_exit_speed_m_per_s": expected_relative_speed,
        "simulated_relative_exit_speed_m_per_s": actual_exit.payout_speed_m_per_s,
        "absolute_difference_m_per_s": abs(expected_relative_speed - actual_exit.payout_speed_m_per_s),
        "maximum_momentum_residual_kg_m_per_s": max(abs(row.total_axis_momentum_kg_m_per_s) for row in result.samples),
    }


def convergence_check(s: Scenario) -> dict[str, float]:
    case = next(row for row in s.cases if row.name == "nominal_flaked_horizontal")
    base = simulate_case(s, case)
    fine = simulate_case(s, case, dt_s=s.physics_dt_s / 2.0)
    return {
        "arrival_time_difference_s": abs(float(base.summary["arrival_time_s"]) - float(fine.summary["arrival_time_s"])),
        "arrival_speed_difference_m_per_s": abs(float(base.summary["arrival_projectile_speed_m_per_s"]) - float(fine.summary["arrival_projectile_speed_m_per_s"])),
        "peak_capstan_speed_difference_rpm": abs(float(base.summary["peak_capstan_output_speed_rpm"]) - float(fine.summary["peak_capstan_output_speed_rpm"])),
    }


def evaluate_acceptance(s: Scenario, results: dict[str, Result]) -> dict[str, bool]:
    nominal = results["nominal_flaked_horizontal"].summary
    low_drag = results["minimum_launch_drag"].summary
    high_drag = results["maximum_launch_drag"].summary
    weak = results["insufficient_launcher_energy"].summary
    upward = results["supported_15_degree_upward"].summary
    spool = results["optional_high_speed_storage_spool"].summary
    commercial = results["commercial_1000_rpm_clutch_reference"].summary
    hand = zero_tether_hand_check(s)
    conv = convergence_check(s)
    return {
        "nominal_flaked_case_reaches_target": bool(nominal["arrived"]),
        "launch_drag_sweep_remains_explicit_and_monotonic": bool(low_drag["arrived"]) and bool(high_drag["arrived"]) and float(low_drag["arrival_projectile_speed_m_per_s"]) > float(high_drag["arrival_projectile_speed_m_per_s"]),
        "insufficient_energy_stalls_before_target": not bool(weak["arrived"]) and str(weak["terminal_state"]) == "STALLED_BEFORE_TARGET",
        "upward_supported_case_reaches_target": bool(upward["arrived"]),
        "nominal_custom_output_rotor_speed_screen_passes": bool(nominal["capstan_speed_screen_passed"]),
        "commercial_1000_rpm_reference_failure_is_visible": not bool(commercial["capstan_speed_screen_passed"]),
        "optional_storage_spool_speed_problem_is_visible": not bool(spool["storage_spool_speed_screen_passed"]),
        "motor_and_gearbox_side_remains_stationary": all(float(row.summary["motor_gearbox_side_peak_speed_rpm"]) == 0.0 for row in results.values()),
        "energy_ledgers_close": all(float(row.summary["maximum_absolute_energy_residual_j"]) < 0.05 for row in results.values()),
        "zero_tether_hand_speed_matches": hand["absolute_difference_m_per_s"] < 0.02,
        "horizontal_free_recoil_momentum_closes": abs(float(nominal["final_axis_momentum_kg_m_per_s"])) < 0.001,
        "time_step_refinement_is_converged": conv["arrival_time_difference_s"] <= s.physics_dt_s and conv["arrival_speed_difference_m_per_s"] < 0.01 and conv["peak_capstan_speed_difference_rpm"] < 1.0,
    }
