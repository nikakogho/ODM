"""Stage 6: two independent unilateral cables acting on a 2D point mass."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any


class Stage06Error(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value = float(item["value"])
        actual = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage06Error(f"invalid measurement {key!r}") from exc
    if actual != unit or not math.isfinite(value):
        raise Stage06Error(f"{key!r} must be finite and use {unit!r}")
    return value


def _v(data: dict[str, Any], key: str, unit: str) -> tuple[float, float]:
    try:
        item = data[key]
        values = tuple(float(value) for value in item["value"])
        actual = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage06Error(f"invalid vector {key!r}") from exc
    if actual != unit or len(values) != 2 or not all(math.isfinite(value) for value in values):
        raise Stage06Error(f"{key!r} must contain two finite values and use {unit!r}")
    return values


@dataclass(frozen=True)
class Case:
    name: str
    mode: str
    target_position_m: tuple[float, float] | None
    initial_position_m: tuple[float, float] | None
    initial_velocity_m_per_s: tuple[float, float] | None
    duration_s: float | None
    right_line_cut_time_s: float | None


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    mass_kg: float
    initial_position_m: tuple[float, float]
    initial_velocity_m_per_s: tuple[float, float]
    left_anchor_m: tuple[float, float]
    right_anchor_m: tuple[float, float]
    cable_stiffness_n_per_m: float
    cable_damping_n_s_per_m: float
    maximum_reel_speed_m_per_s: float
    maximum_tension_n: float
    initial_hold_time_s: float
    settling_time_s: float
    gravity_m_per_s2: float
    air_drag_n_s_per_m: float
    physics_dt_s: float
    output_interval_s: float
    maximum_duration_s: float
    cases: tuple[Case, ...]

    def __post_init__(self) -> None:
        if min(
            self.mass_kg,
            self.cable_stiffness_n_per_m,
            self.maximum_reel_speed_m_per_s,
            self.maximum_tension_n,
            self.physics_dt_s,
            self.output_interval_s,
            self.maximum_duration_s,
        ) <= 0.0:
            raise Stage06Error("positive mass, cable, limit and solver values are required")
        if self.cable_damping_n_s_per_m < 0.0 or self.air_drag_n_s_per_m < 0.0:
            raise Stage06Error("damping cannot be negative")
        if self.left_anchor_m == self.right_anchor_m:
            raise Stage06Error("anchors must be distinct")
        if self.output_interval_s < self.physics_dt_s:
            raise Stage06Error("output interval must not be smaller than physics step")


@dataclass(frozen=True)
class CableState:
    enabled: bool
    taut: bool
    geometric_length_m: float
    rest_length_m: float
    rest_length_rate_m_per_s: float
    extension_m: float
    extension_rate_m_per_s: float
    tension_n: float
    unit_x: float
    unit_y: float
    payload_force_x_n: float
    payload_force_y_n: float
    anchor_load_x_n: float
    anchor_load_y_n: float
    actuator_power_w: float
    damping_power_w: float


@dataclass(frozen=True)
class Sample:
    time_s: float
    state: str
    position_x_m: float
    position_y_m: float
    velocity_x_m_per_s: float
    velocity_y_m_per_s: float
    acceleration_x_m_per_s2: float
    acceleration_y_m_per_s2: float
    left_geometric_length_m: float
    right_geometric_length_m: float
    left_rest_length_m: float
    right_rest_length_m: float
    left_rest_length_rate_m_per_s: float
    right_rest_length_rate_m_per_s: float
    left_tension_n: float
    right_tension_n: float
    left_taut: bool
    right_taut: bool
    left_anchor_load_x_n: float
    left_anchor_load_y_n: float
    right_anchor_load_x_n: float
    right_anchor_load_y_n: float
    left_actuator_power_w: float
    right_actuator_power_w: float
    cumulative_actuator_work_j: float
    cumulative_cable_damping_loss_j: float
    cumulative_air_drag_loss_j: float
    cumulative_cut_release_energy_j: float
    kinetic_energy_j: float
    gravitational_potential_j: float
    cable_elastic_energy_j: float
    energy_residual_j: float


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[Sample, ...]
    events: tuple[dict[str, float | str], ...]
    summary: dict[str, float | str | bool]


@dataclass(frozen=True)
class CommandPlan:
    feasible: bool
    initial_rest_m: tuple[float, float]
    target_rest_m: tuple[float, float]
    initial_tension_n: tuple[float, float]
    target_tension_n: tuple[float, float]
    motion_duration_s: float
    reason: str


def load_stage06_scenario(path: str | Path) -> Scenario:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("stage_05_status") != "approved" or data.get("anchor_a1_status") != "approved":
        raise Stage06Error("Stage 5 and Track A1 approvals are required")
    payload, anchors = data["payload"], data["anchors"]
    cables, environment, solver = data["cables_and_ideal_length_actuators"], data["environment"], data["solver"]
    cases = []
    for name, row in data["cases"].items():
        target = None if "target_position_m" not in row else tuple(float(value) for value in row["target_position_m"])
        initial_position = None if "initial_position_m" not in row else tuple(float(value) for value in row["initial_position_m"])
        initial_velocity = None if "initial_velocity_m_per_s" not in row else tuple(float(value) for value in row["initial_velocity_m_per_s"])
        if any(value is not None and len(value) != 2 for value in (target, initial_position, initial_velocity)):
            raise Stage06Error(f"case {name!r} has an invalid 2D vector")
        cases.append(Case(
            name=name,
            mode=str(row["mode"]),
            target_position_m=target,
            initial_position_m=initial_position,
            initial_velocity_m_per_s=initial_velocity,
            duration_s=None if "duration_s" not in row else float(row["duration_s"]),
            right_line_cut_time_s=None if "right_line_cut_time_s" not in row else float(row["right_line_cut_time_s"]),
        ))
    return Scenario(
        scenario_id=str(data["scenario_id"]),
        mass_kg=_m(payload, "mass", "kg"),
        initial_position_m=_v(payload, "initial_position", "m"),
        initial_velocity_m_per_s=_v(payload, "initial_velocity", "m_per_s"),
        left_anchor_m=_v(anchors, "left_position", "m"),
        right_anchor_m=_v(anchors, "right_position", "m"),
        cable_stiffness_n_per_m=_m(cables, "axial_stiffness", "N_per_m"),
        cable_damping_n_s_per_m=_m(cables, "axial_damping", "N_s_per_m"),
        maximum_reel_speed_m_per_s=_m(cables, "maximum_commanded_reel_speed_each", "m_per_s"),
        maximum_tension_n=_m(cables, "maximum_operational_tension_each", "N"),
        initial_hold_time_s=_m(cables, "initial_hold_time", "s"),
        settling_time_s=_m(cables, "settling_time_after_command", "s"),
        gravity_m_per_s2=_m(environment, "gravity", "m_per_s2"),
        air_drag_n_s_per_m=_m(environment, "linear_air_drag", "N_s_per_m"),
        physics_dt_s=_m(solver, "physics_time_step", "s"),
        output_interval_s=_m(solver, "output_interval", "s"),
        maximum_duration_s=_m(solver, "maximum_duration", "s"),
        cases=tuple(cases),
    )


def _geometry(anchor: tuple[float, float], position: tuple[float, float]) -> tuple[float, float, float]:
    dx, dy = anchor[0] - position[0], anchor[1] - position[1]
    length = math.hypot(dx, dy)
    if length <= 0.0:
        raise Stage06Error("payload coincides with an anchor")
    return length, dx / length, dy / length


def static_tensions(s: Scenario, position: tuple[float, float]) -> tuple[float, float] | None:
    _, lx, ly = _geometry(s.left_anchor_m, position)
    _, rx, ry = _geometry(s.right_anchor_m, position)
    determinant = lx * ry - rx * ly
    if abs(determinant) < 1e-12:
        return None
    weight = s.mass_kg * s.gravity_m_per_s2
    left = -rx * weight / determinant
    right = lx * weight / determinant
    if left <= 0.0 or right <= 0.0:
        return None
    return left, right


def _rest_lengths_for_static_position(s: Scenario, position: tuple[float, float]) -> tuple[tuple[float, float], tuple[float, float]] | None:
    tensions = static_tensions(s, position)
    if tensions is None:
        return None
    left_length = _geometry(s.left_anchor_m, position)[0]
    right_length = _geometry(s.right_anchor_m, position)[0]
    rests = (
        left_length - tensions[0] / s.cable_stiffness_n_per_m,
        right_length - tensions[1] / s.cable_stiffness_n_per_m,
    )
    if min(rests) <= 0.0:
        return None
    return rests, tensions


def command_plan(s: Scenario, case: Case) -> CommandPlan:
    if case.mode == "ballistic":
        return CommandPlan(True, (10.0, 10.0), (10.0, 10.0), (0.0, 0.0), (0.0, 0.0), 0.0, "both lines disabled")
    if case.mode == "single_line_pendulum":
        position = case.initial_position_m or s.initial_position_m
        left_length = _geometry(s.left_anchor_m, position)[0]
        left_rest = left_length - s.mass_kg * s.gravity_m_per_s2 / s.cable_stiffness_n_per_m
        return CommandPlan(True, (left_rest, 10.0), (left_rest, 10.0), (s.mass_kg * s.gravity_m_per_s2, 0.0), (s.mass_kg * s.gravity_m_per_s2, 0.0), 0.0, "single left line")
    initial = case.initial_position_m or s.initial_position_m
    if case.target_position_m is None:
        return CommandPlan(False, (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), 0.0, "target missing")
    start = _rest_lengths_for_static_position(s, initial)
    target = _rest_lengths_for_static_position(s, case.target_position_m)
    if start is None or target is None:
        return CommandPlan(False, (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), 0.0, "target lies outside the positive-tension cone")
    start_rest, start_tension = start
    target_rest, target_tension = target
    maximum_change = max(abs(target_rest[index] - start_rest[index]) for index in range(2))
    duration = maximum_change * math.pi / (2.0 * s.maximum_reel_speed_m_per_s)
    return CommandPlan(True, start_rest, target_rest, start_tension, target_tension, duration, "two-line static endpoints")


def _rest_command(s: Scenario, plan: CommandPlan, time_s: float) -> tuple[tuple[float, float], tuple[float, float], str]:
    if plan.motion_duration_s <= 0.0:
        return plan.initial_rest_m, (0.0, 0.0), "BENCHMARK"
    if time_s < s.initial_hold_time_s:
        return plan.initial_rest_m, (0.0, 0.0), "HOLD_INITIAL"
    elapsed = time_s - s.initial_hold_time_s
    if elapsed >= plan.motion_duration_s:
        return plan.target_rest_m, (0.0, 0.0), "SETTLE_TARGET"
    phase = elapsed / plan.motion_duration_s
    blend = 0.5 - 0.5 * math.cos(math.pi * phase)
    blend_rate = 0.5 * math.pi / plan.motion_duration_s * math.sin(math.pi * phase)
    rests = tuple(plan.initial_rest_m[index] + (plan.target_rest_m[index] - plan.initial_rest_m[index]) * blend for index in range(2))
    rates = tuple((plan.target_rest_m[index] - plan.initial_rest_m[index]) * blend_rate for index in range(2))
    return rests, rates, "REEL_TO_TARGET"


def _cable_state(
    s: Scenario,
    anchor: tuple[float, float],
    position: tuple[float, float],
    velocity: tuple[float, float],
    rest_length_m: float,
    rest_rate_m_per_s: float,
    enabled: bool,
) -> CableState:
    length, unit_x, unit_y = _geometry(anchor, position)
    distance_rate = -unit_x * velocity[0] - unit_y * velocity[1]
    extension = length - rest_length_m
    extension_rate = distance_rate - rest_rate_m_per_s
    raw_tension = s.cable_stiffness_n_per_m * extension + s.cable_damping_n_s_per_m * extension_rate
    tension = max(0.0, raw_tension) if enabled and extension > 0.0 else 0.0
    taut = tension > 0.0
    payload_fx, payload_fy = tension * unit_x, tension * unit_y
    return CableState(
        enabled=enabled,
        taut=taut,
        geometric_length_m=length,
        rest_length_m=rest_length_m,
        rest_length_rate_m_per_s=rest_rate_m_per_s,
        extension_m=max(extension, 0.0) if enabled else 0.0,
        extension_rate_m_per_s=extension_rate if taut else 0.0,
        tension_n=tension,
        unit_x=unit_x,
        unit_y=unit_y,
        payload_force_x_n=payload_fx,
        payload_force_y_n=payload_fy,
        anchor_load_x_n=-payload_fx,
        anchor_load_y_n=-payload_fy,
        actuator_power_w=-tension * rest_rate_m_per_s,
        damping_power_w=s.cable_damping_n_s_per_m * extension_rate * extension_rate if taut else 0.0,
    )


def _states(
    s: Scenario,
    case: Case,
    plan: CommandPlan,
    time_s: float,
    y: tuple[float, float, float, float],
) -> tuple[CableState, CableState, str]:
    position, velocity = (y[0], y[1]), (y[2], y[3])
    rests, rates, state = _rest_command(s, plan, time_s)
    left_enabled = case.mode != "ballistic"
    right_enabled = case.mode not in ("ballistic", "single_line_pendulum")
    if case.right_line_cut_time_s is not None and time_s >= case.right_line_cut_time_s:
        right_enabled = False
        state = "RIGHT_LINE_CUT"
    left = _cable_state(s, s.left_anchor_m, position, velocity, rests[0], rates[0], left_enabled)
    right = _cable_state(s, s.right_anchor_m, position, velocity, rests[1], rates[1], right_enabled)
    return left, right, state


def _derivatives(s: Scenario, case: Case, plan: CommandPlan, time_s: float, y: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    left, right, _ = _states(s, case, plan, time_s, y)
    drag_x, drag_y = -s.air_drag_n_s_per_m * y[2], -s.air_drag_n_s_per_m * y[3]
    ax = (left.payload_force_x_n + right.payload_force_x_n + drag_x) / s.mass_kg
    ay = (left.payload_force_y_n + right.payload_force_y_n + drag_y) / s.mass_kg - s.gravity_m_per_s2
    return y[2], y[3], ax, ay


def _rk4_step(s: Scenario, case: Case, plan: CommandPlan, time_s: float, y: tuple[float, float, float, float], dt: float) -> tuple[float, float, float, float]:
    def add(base: tuple[float, ...], delta: tuple[float, ...], scale: float) -> tuple[float, ...]:
        return tuple(a + scale * b for a, b in zip(base, delta))
    k1 = _derivatives(s, case, plan, time_s, y)
    k2 = _derivatives(s, case, plan, time_s + dt / 2.0, add(y, k1, dt / 2.0))
    k3 = _derivatives(s, case, plan, time_s + dt / 2.0, add(y, k2, dt / 2.0))
    k4 = _derivatives(s, case, plan, time_s + dt, add(y, k3, dt))
    return tuple(a + dt * (b + 2.0 * c + 2.0 * d + e) / 6.0 for a, b, c, d, e in zip(y, k1, k2, k3, k4))


def _mechanical_energy(s: Scenario, y: tuple[float, float, float, float], left: CableState, right: CableState) -> tuple[float, float, float]:
    kinetic = 0.5 * s.mass_kg * (y[2] * y[2] + y[3] * y[3])
    gravity = s.mass_kg * s.gravity_m_per_s2 * y[1]
    elastic = 0.5 * s.cable_stiffness_n_per_m * (left.extension_m ** 2 + right.extension_m ** 2)
    return kinetic, gravity, elastic


def _sample(
    s: Scenario,
    case: Case,
    plan: CommandPlan,
    time_s: float,
    y: tuple[float, float, float, float],
    actuator_work_j: float,
    cable_loss_j: float,
    air_loss_j: float,
    cut_release_energy_j: float,
    initial_energy_j: float,
) -> Sample:
    left, right, state = _states(s, case, plan, time_s, y)
    derivatives = _derivatives(s, case, plan, time_s, y)
    kinetic, gravity, elastic = _mechanical_energy(s, y, left, right)
    residual = initial_energy_j + actuator_work_j - cable_loss_j - air_loss_j - cut_release_energy_j - (kinetic + gravity + elastic)
    return Sample(
        time_s=time_s, state=state,
        position_x_m=y[0], position_y_m=y[1], velocity_x_m_per_s=y[2], velocity_y_m_per_s=y[3],
        acceleration_x_m_per_s2=derivatives[2], acceleration_y_m_per_s2=derivatives[3],
        left_geometric_length_m=left.geometric_length_m, right_geometric_length_m=right.geometric_length_m,
        left_rest_length_m=left.rest_length_m, right_rest_length_m=right.rest_length_m,
        left_rest_length_rate_m_per_s=left.rest_length_rate_m_per_s, right_rest_length_rate_m_per_s=right.rest_length_rate_m_per_s,
        left_tension_n=left.tension_n, right_tension_n=right.tension_n,
        left_taut=left.taut, right_taut=right.taut,
        left_anchor_load_x_n=left.anchor_load_x_n, left_anchor_load_y_n=left.anchor_load_y_n,
        right_anchor_load_x_n=right.anchor_load_x_n, right_anchor_load_y_n=right.anchor_load_y_n,
        left_actuator_power_w=left.actuator_power_w, right_actuator_power_w=right.actuator_power_w,
        cumulative_actuator_work_j=actuator_work_j,
        cumulative_cable_damping_loss_j=cable_loss_j,
        cumulative_air_drag_loss_j=air_loss_j,
        cumulative_cut_release_energy_j=cut_release_energy_j,
        kinetic_energy_j=kinetic, gravitational_potential_j=gravity, cable_elastic_energy_j=elastic,
        energy_residual_j=residual,
    )


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    plan = command_plan(s, case)
    if not plan.feasible:
        return Result(case, tuple(), ({"event": "infeasible_target", "time_s": 0.0},), {
            "case": case.name,
            "terminal_state": "INFEASIBLE_STATIC_TARGET",
            "feasible": False,
            "reason": plan.reason,
        })
    dt = s.physics_dt_s if dt_s is None else dt_s
    if dt <= 0.0 or abs(s.output_interval_s / dt - round(s.output_interval_s / dt)) > 1e-9:
        raise Stage06Error("time step must divide output interval")
    duration = case.duration_s if case.duration_s is not None else min(s.maximum_duration_s, s.initial_hold_time_s + plan.motion_duration_s + s.settling_time_s)
    position = case.initial_position_m or s.initial_position_m
    velocity = case.initial_velocity_m_per_s or s.initial_velocity_m_per_s
    y = (position[0], position[1], velocity[0], velocity[1])
    initial_left, initial_right, _ = _states(s, case, plan, 0.0, y)
    initial_energy = sum(_mechanical_energy(s, y, initial_left, initial_right))
    actuator_work = cable_loss = air_loss = cut_release_energy = 0.0
    samples: list[Sample] = []
    events: list[dict[str, float | str]] = []
    previous_right_enabled = initial_right.enabled
    previous_right_extension = initial_right.extension_m
    pendulum_crossing_time: float | None = None
    previous_pendulum_offset = y[0] - s.left_anchor_m[0]
    output_stride = round(s.output_interval_s / dt)
    steps = round(duration / dt)
    for index in range(steps + 1):
        time_s = index * dt
        left, right, state = _states(s, case, plan, time_s, y)
        if previous_right_enabled and not right.enabled:
            released = 0.5 * s.cable_stiffness_n_per_m * previous_right_extension * previous_right_extension
            cut_release_energy += released
            events.append({"event": "right_line_disabled", "time_s": time_s, "released_elastic_energy_j": released})
        previous_right_enabled = right.enabled
        if right.enabled:
            previous_right_extension = right.extension_m
        if index % output_stride == 0 or index == steps:
            samples.append(_sample(s, case, plan, time_s, y, actuator_work, cable_loss, air_loss, cut_release_energy, initial_energy))
        if case.mode == "single_line_pendulum" and time_s > 0.1:
            offset = y[0] - s.left_anchor_m[0]
            if previous_pendulum_offset > 0.0 and offset <= 0.0 and y[2] < 0.0 and pendulum_crossing_time is None:
                pendulum_crossing_time = time_s
                events.append({"event": "pendulum_half_period_crossing", "time_s": time_s})
            previous_pendulum_offset = offset
        if index == steps:
            break
        y_new = _rk4_step(s, case, plan, time_s, y, dt)
        left_new, right_new, _ = _states(s, case, plan, time_s + dt, y_new)
        actuator_work += 0.5 * (
            left.actuator_power_w + right.actuator_power_w + left_new.actuator_power_w + right_new.actuator_power_w
        ) * dt
        cable_loss += 0.5 * (
            left.damping_power_w + right.damping_power_w + left_new.damping_power_w + right_new.damping_power_w
        ) * dt
        air_loss += 0.5 * s.air_drag_n_s_per_m * (
            y[2] * y[2] + y[3] * y[3] + y_new[2] * y_new[2] + y_new[3] * y_new[3]
        ) * dt
        y = y_new
    final = samples[-1]
    target_error = -1.0
    if case.target_position_m is not None:
        target_error = math.hypot(final.position_x_m - case.target_position_m[0], final.position_y_m - case.target_position_m[1])
    summary: dict[str, float | str | bool] = {
        "case": case.name,
        "terminal_state": "COMPLETED",
        "feasible": True,
        "final_position_x_m": final.position_x_m,
        "final_position_y_m": final.position_y_m,
        "target_position_error_m": target_error,
        "maximum_absolute_x_m": max(abs(row.position_x_m) for row in samples),
        "peak_speed_m_per_s": max(math.hypot(row.velocity_x_m_per_s, row.velocity_y_m_per_s) for row in samples),
        "peak_acceleration_m_per_s2": max(math.hypot(row.acceleration_x_m_per_s2, row.acceleration_y_m_per_s2) for row in samples),
        "peak_left_tension_n": max(row.left_tension_n for row in samples),
        "peak_right_tension_n": max(row.right_tension_n for row in samples),
        "minimum_left_tension_n": min(row.left_tension_n for row in samples),
        "minimum_right_tension_n": min(row.right_tension_n for row in samples),
        "peak_commanded_reel_speed_m_per_s": max(max(abs(row.left_rest_length_rate_m_per_s), abs(row.right_rest_length_rate_m_per_s)) for row in samples),
        "left_slack_ever": any(not row.left_taut for row in samples),
        "right_slack_ever": any(not row.right_taut for row in samples),
        "peak_left_anchor_load_n": max(math.hypot(row.left_anchor_load_x_n, row.left_anchor_load_y_n) for row in samples),
        "peak_right_anchor_load_n": max(math.hypot(row.right_anchor_load_x_n, row.right_anchor_load_y_n) for row in samples),
        "actuator_work_j": final.cumulative_actuator_work_j,
        "cable_damping_loss_j": final.cumulative_cable_damping_loss_j,
        "cut_release_energy_j": final.cumulative_cut_release_energy_j,
        "maximum_absolute_energy_residual_j": max(abs(row.energy_residual_j) for row in samples),
        "pendulum_half_period_s": -1.0 if pendulum_crossing_time is None else pendulum_crossing_time,
    }
    return Result(case, tuple(samples), tuple(events), summary)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def ballistic_hand_check(s: Scenario, result: Result) -> dict[str, float]:
    case = result.case
    initial_position = case.initial_position_m or s.initial_position_m
    initial_velocity = case.initial_velocity_m_per_s or s.initial_velocity_m_per_s
    duration = case.duration_s or 0.0
    expected_x = initial_position[0] + initial_velocity[0] * duration
    expected_y = initial_position[1] + initial_velocity[1] * duration - 0.5 * s.gravity_m_per_s2 * duration * duration
    final = result.samples[-1]
    return {
        "expected_x_m": expected_x,
        "expected_y_m": expected_y,
        "position_error_m": math.hypot(final.position_x_m - expected_x, final.position_y_m - expected_y),
    }


def pendulum_hand_check(s: Scenario, result: Result) -> dict[str, float]:
    case = result.case
    position = case.initial_position_m or s.initial_position_m
    length = _geometry(s.left_anchor_m, position)[0]
    expected_half_period = math.pi * math.sqrt(length / s.gravity_m_per_s2)
    simulated = float(result.summary["pendulum_half_period_s"])
    return {
        "expected_small_angle_half_period_s": expected_half_period,
        "simulated_half_period_s": simulated,
        "absolute_error_s": abs(simulated - expected_half_period),
    }


def convergence_check(s: Scenario) -> dict[str, float]:
    case = next(row for row in s.cases if row.name == "symmetric_vertical_lift")
    base = simulate_case(s, case)
    fine = simulate_case(s, case, dt_s=s.physics_dt_s / 2.0)
    return {
        "final_position_difference_m": math.hypot(
            float(base.summary["final_position_x_m"]) - float(fine.summary["final_position_x_m"]),
            float(base.summary["final_position_y_m"]) - float(fine.summary["final_position_y_m"]),
        ),
        "peak_left_tension_difference_n": abs(float(base.summary["peak_left_tension_n"]) - float(fine.summary["peak_left_tension_n"])),
        "actuator_work_difference_j": abs(float(base.summary["actuator_work_j"]) - float(fine.summary["actuator_work_j"])),
    }


def evaluate_acceptance(s: Scenario, results: dict[str, Result]) -> dict[str, bool]:
    symmetric = results["symmetric_vertical_lift"].summary
    right = results["lateral_target_right"].summary
    left = results["lateral_target_left_mirror"].summary
    cut = results["right_line_cut_during_lift"].summary
    pendulum = results["single_left_line_pendulum"]
    ballistic = results["both_lines_slack_ballistic"]
    infeasible = results["outside_tension_cone_target"].summary
    ballistic_check = ballistic_hand_check(s, ballistic)
    pendulum_check = pendulum_hand_check(s, pendulum)
    convergence = convergence_check(s)
    dynamic = [row.summary for row in results.values() if row.samples]
    return {
        "symmetric_case_remains_on_vertical_axis": float(symmetric["maximum_absolute_x_m"]) < 1e-6,
        "symmetric_case_settles_at_target": float(symmetric["target_position_error_m"]) < 0.01,
        "mirrored_lateral_targets_are_symmetric": abs(float(right["final_position_x_m"]) + float(left["final_position_x_m"])) < 1e-6 and abs(float(right["final_position_y_m"]) - float(left["final_position_y_m"])) < 1e-6 and abs(float(right["peak_left_tension_n"]) - float(left["peak_right_tension_n"])) < 0.1,
        "lateral_cases_settle_at_targets": float(right["target_position_error_m"]) < 0.01 and float(left["target_position_error_m"]) < 0.01,
        "right_line_cut_is_explicit_and_goes_slack": bool(cut["right_slack_ever"]),
        "all_two_line_operational_tensions_respect_boundary": all(max(float(row["peak_left_tension_n"]), float(row["peak_right_tension_n"])) <= s.maximum_tension_n for row in dynamic),
        "all_commanded_reel_speeds_respect_limit": all(float(row["peak_commanded_reel_speed_m_per_s"]) <= s.maximum_reel_speed_m_per_s + 1e-9 for row in dynamic),
        "ballistic_slack_case_matches_hand_solution": ballistic_check["position_error_m"] < 1e-5 and bool(ballistic.summary["left_slack_ever"]) and bool(ballistic.summary["right_slack_ever"]),
        "single_line_case_matches_small_angle_pendulum": pendulum_check["absolute_error_s"] < 0.03,
        "outside_tension_cone_target_is_rejected": str(infeasible["terminal_state"]) == "INFEASIBLE_STATIC_TARGET",
        "energy_ledgers_close": all(float(row["maximum_absolute_energy_residual_j"]) < 0.10 for row in dynamic),
        "time_step_refinement_is_converged": convergence["final_position_difference_m"] < 0.001 and convergence["peak_left_tension_difference_n"] < 5.0 and convergence["actuator_work_difference_j"] < 0.2,
    }
