"""Track A3: reduced 2D contact, positive keeper, proof and payout handoff."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any


class AnchorA3Error(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value = float(item["value"])
        actual = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AnchorA3Error(f"invalid measurement {key!r}") from exc
    if actual != unit or not math.isfinite(value):
        raise AnchorA3Error(f"{key!r} must be finite and use {unit!r}")
    return value


@dataclass(frozen=True)
class Case:
    name: str
    normal_impact_speed_m_per_s: float
    tangential_impact_speed_m_per_s: float
    initial_tangential_offset_m: float
    initial_orientation_deg: float
    keeper_enabled: bool
    keeper_close_delay_s: float
    keeper_capacity_n: float
    output_brake_force_n: float
    proof_load_n: float

    def __post_init__(self) -> None:
        if self.normal_impact_speed_m_per_s <= 0.0 or self.keeper_close_delay_s < 0.0:
            raise AnchorA3Error("case impact speed and keeper delay are invalid")
        if min(self.keeper_capacity_n, self.output_brake_force_n, self.proof_load_n) < 0.0:
            raise AnchorA3Error("case capacities, brake and proof values cannot be negative")


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    projectile_mass_kg: float
    projectile_inertia_kg_m2: float
    normal_impact_speed_m_per_s: float
    tangential_impact_speed_m_per_s: float
    initial_tangential_offset_m: float
    initial_orientation_deg: float
    initial_angular_speed_rad_per_s: float
    deployed_tether_length_m: float
    payout_speed_m_per_s: float
    initial_tether_tension_n: float
    initial_tether_chord_length_m: float
    shared_tether_stiffness_n_per_m: float
    guide_base_x_m: float
    guide_base_y_m: float
    receiver_contact_x_m: float
    receiver_center_y_m: float
    recoil_x_m: float
    recoil_y_m: float
    recoil_vx_m_per_s: float
    recoil_vy_m_per_s: float
    recoil_mass_kg: float
    recoil_stiffness_n_per_m: float
    recoil_damping_n_s_per_m: float
    pocket_depth_m: float
    keeper_depth_m: float
    throat_half_height_m: float
    maximum_entry_orientation_deg: float
    normal_stiffness_n_per_m: float
    normal_damping_n_s_per_m: float
    tangential_stiffness_n_per_m: float
    tangential_damping_n_s_per_m: float
    friction_coefficient: float
    orientation_stiffness_n_m_per_rad: float
    orientation_damping_n_m_s_per_rad: float
    keeper_close_delay_s: float
    keeper_stiffness_n_per_m: float
    keeper_damping_n_s_per_m: float
    keeper_capacity_n: float
    receiver_impact_capacity_n: float
    structural_anchor_requirement_n: float
    total_tether_length_m: float
    payout_equivalent_mass_kg: float
    capstan_radius_m: float
    guide_drag_n: float
    payout_damping_n_s_per_m: float
    output_brake_force_n: float
    brake_delay_after_keeper_close_s: float
    proof_load_n: float
    proof_ramp_s: float
    proof_hold_s: float
    proof_start_delay_after_output_stop_s: float
    physics_dt_s: float
    output_interval_s: float
    maximum_duration_s: float
    cases: tuple[Case, ...]

    def __post_init__(self) -> None:
        positive = (
            self.projectile_mass_kg, self.projectile_inertia_kg_m2, self.normal_impact_speed_m_per_s,
            self.deployed_tether_length_m, self.pocket_depth_m, self.keeper_depth_m,
            self.throat_half_height_m, self.maximum_entry_orientation_deg,
            self.normal_stiffness_n_per_m, self.normal_damping_n_s_per_m,
            self.tangential_stiffness_n_per_m, self.tangential_damping_n_s_per_m,
            self.keeper_stiffness_n_per_m, self.keeper_damping_n_s_per_m,
            self.keeper_capacity_n, self.receiver_impact_capacity_n,
            self.total_tether_length_m, self.payout_equivalent_mass_kg, self.capstan_radius_m,
            self.physics_dt_s, self.output_interval_s, self.maximum_duration_s,
        )
        if any(v <= 0.0 for v in positive):
            raise AnchorA3Error("positive geometry, masses, properties and solver settings are required")
        if self.keeper_depth_m >= self.pocket_depth_m:
            raise AnchorA3Error("keeper depth must be inside the pocket")
        if self.deployed_tether_length_m >= self.total_tether_length_m:
            raise AnchorA3Error("impact handoff has no remaining tether")
        ratio = self.output_interval_s / self.physics_dt_s
        if abs(ratio - round(ratio)) > 1e-9:
            raise AnchorA3Error("physics step must divide output interval")


@dataclass(frozen=True)
class Sample:
    time_s: float
    state: str
    normal_position_m: float
    normal_velocity_m_per_s: float
    tangential_offset_m: float
    tangential_velocity_m_per_s: float
    orientation_deg: float
    angular_speed_rad_per_s: float
    normal_contact_force_n: float
    tangential_contact_force_n: float
    keeper_force_n: float
    proof_force_n: float
    deployed_tether_length_m: float
    payout_speed_m_per_s: float
    capstan_output_speed_rpm: float
    added_slack_after_impact_m: float
    bumper_damping_loss_j: float
    output_brake_work_j: float
    keeper_closed: bool
    capture_eligible: bool
    recoil_x_m: float
    recoil_y_m: float
    recoil_vx_m_per_s: float
    recoil_vy_m_per_s: float
    endpoint_chord_length_m: float


@dataclass(frozen=True)
class Result:
    case: Case
    samples: tuple[Sample, ...]
    events: tuple[dict[str, float | str], ...]
    summary: dict[str, float | str | bool]


def load_anchor_a3_scenario(path: str | Path) -> Scenario:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not str(data.get("anchor_a2_status", "")).startswith("approved"):
        raise AnchorA3Error("approved A2 impact handoff is required")
    h, recoil, r, p, proof, solver = data["a2_impact_handoff"], data["body_recoil_handoff"], data["engineered_receiver"], data["post_contact_payout"], data["proof_state"], data["solver"]
    guide = [float(v) for v in recoil["guide_base_world_position"]["value"]]
    recoil_position = [float(v) for v in recoil["recoil_position"]["value"]]
    recoil_velocity = [float(v) for v in recoil["recoil_velocity"]["value"]]
    centre = _m(h, "receiver_centre_height", "m")
    baseline = {
        "vn": _m(h, "normal_impact_speed", "m_per_s"),
        "vt": _m(h, "tangential_impact_speed", "m_per_s"),
        "offset": _m(h, "impact_height", "m") - centre,
        "angle": _m(h, "projectile_orientation_to_receiver", "deg"),
        "delay": _m(r, "keeper_close_delay", "s"),
        "capacity": _m(r, "keeper_capacity", "N"),
        "brake": _m(p, "post_flight_output_brake_force", "N"),
        "proof": _m(proof, "prescribed_single_line_transient_load", "N"),
    }
    cases = tuple(Case(
        name=name,
        normal_impact_speed_m_per_s=float(o.get("normal_impact_speed_m_per_s", baseline["vn"])),
        tangential_impact_speed_m_per_s=float(o.get("tangential_impact_speed_m_per_s", baseline["vt"])),
        initial_tangential_offset_m=float(o.get("initial_tangential_offset_m", baseline["offset"])),
        initial_orientation_deg=float(o.get("initial_orientation_deg", baseline["angle"])),
        keeper_enabled=bool(o.get("keeper_enabled", True)),
        keeper_close_delay_s=float(o.get("keeper_close_delay_s", baseline["delay"])),
        keeper_capacity_n=float(o.get("keeper_capacity_n", baseline["capacity"])),
        output_brake_force_n=float(o.get("output_brake_force_n", baseline["brake"])),
        proof_load_n=float(o.get("proof_load_n", baseline["proof"])),
    ) for name, o in data["cases"].items())
    return Scenario(
        scenario_id=str(data["scenario_id"]), projectile_mass_kg=_m(h, "projectile_mass", "kg"),
        projectile_inertia_kg_m2=_m(h, "projectile_planar_inertia", "kg_m2"),
        normal_impact_speed_m_per_s=baseline["vn"], tangential_impact_speed_m_per_s=baseline["vt"],
        initial_tangential_offset_m=baseline["offset"], initial_orientation_deg=baseline["angle"],
        initial_angular_speed_rad_per_s=_m(h, "projectile_angular_speed", "rad_per_s"),
        deployed_tether_length_m=_m(h, "deployed_tether_length", "m"),
        payout_speed_m_per_s=_m(h, "payout_speed", "m_per_s"),
        initial_tether_tension_n=_m(h, "tether_tension", "N"),
        initial_tether_chord_length_m=_m(h, "tether_chord_length", "m"),
        shared_tether_stiffness_n_per_m=_m(h, "shared_tether_stiffness", "N_per_m"),
        guide_base_x_m=guide[0], guide_base_y_m=guide[1],
        receiver_contact_x_m=_m(recoil, "receiver_contact_centre_x", "m"),
        receiver_center_y_m=centre,
        recoil_x_m=recoil_position[0], recoil_y_m=recoil_position[1],
        recoil_vx_m_per_s=recoil_velocity[0], recoil_vy_m_per_s=recoil_velocity[1],
        recoil_mass_kg=_m(recoil, "effective_recoil_mass", "kg"),
        recoil_stiffness_n_per_m=_m(recoil, "support_stiffness", "N_per_m"),
        recoil_damping_n_s_per_m=_m(recoil, "support_damping", "N_s_per_m"),
        pocket_depth_m=_m(r, "pocket_depth", "m"), keeper_depth_m=_m(r, "keeper_depth", "m"),
        throat_half_height_m=_m(r, "throat_half_height", "m"),
        maximum_entry_orientation_deg=_m(r, "maximum_entry_orientation", "deg"),
        normal_stiffness_n_per_m=_m(r, "normal_bumper_stiffness", "N_per_m"),
        normal_damping_n_s_per_m=_m(r, "normal_bumper_damping", "N_s_per_m"),
        tangential_stiffness_n_per_m=_m(r, "funnel_tangential_stiffness", "N_per_m"),
        tangential_damping_n_s_per_m=_m(r, "funnel_tangential_damping", "N_s_per_m"),
        friction_coefficient=_m(r, "funnel_friction_coefficient", "one"),
        orientation_stiffness_n_m_per_rad=_m(r, "orientation_stiffness", "N_m_per_rad"),
        orientation_damping_n_m_s_per_rad=_m(r, "orientation_damping", "N_m_s_per_rad"),
        keeper_close_delay_s=baseline["delay"], keeper_stiffness_n_per_m=_m(r, "keeper_stiffness", "N_per_m"),
        keeper_damping_n_s_per_m=_m(r, "keeper_damping", "N_s_per_m"), keeper_capacity_n=baseline["capacity"],
        receiver_impact_capacity_n=_m(r, "receiver_peak_impact_capacity", "N"),
        structural_anchor_requirement_n=_m(r, "structural_anchor_requirement_from_stage_4b", "N"),
        total_tether_length_m=_m(p, "total_stored_tether", "m"), payout_equivalent_mass_kg=_m(p, "open_output_equivalent_mass", "kg"),
        capstan_radius_m=_m(p, "capstan_radius", "m"), guide_drag_n=_m(p, "guide_drag", "N"),
        payout_damping_n_s_per_m=_m(p, "payout_damping", "N_s_per_m"), output_brake_force_n=baseline["brake"],
        brake_delay_after_keeper_close_s=_m(p, "brake_engage_delay_after_keeper_close", "s"), proof_load_n=baseline["proof"],
        proof_ramp_s=_m(proof, "proof_ramp_duration", "s"), proof_hold_s=_m(proof, "proof_hold_duration", "s"),
        proof_start_delay_after_output_stop_s=_m(proof, "proof_start_delay_after_output_stop", "s"),
        physics_dt_s=_m(solver, "physics_time_step", "s"), output_interval_s=_m(solver, "output_interval", "s"),
        maximum_duration_s=_m(solver, "maximum_duration", "s"), cases=cases,
    )


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def simulate_case(s: Scenario, case: Case, *, dt_s: float | None = None) -> Result:
    dt = s.physics_dt_s if dt_s is None else dt_s
    if dt <= 0.0 or abs(s.output_interval_s / dt - round(s.output_interval_s / dt)) > 1e-9:
        raise AnchorA3Error("time step must be positive and divide output interval")
    stride = round(s.output_interval_s / dt)
    q, qv = 0.0, case.normal_impact_speed_m_per_s
    z, zv = case.initial_tangential_offset_m, case.tangential_impact_speed_m_per_s
    theta, omega = math.radians(case.initial_orientation_deg), s.initial_angular_speed_rad_per_s
    length, payout_v = s.deployed_tether_length_m, s.payout_speed_m_per_s
    rx, ry = s.recoil_x_m, s.recoil_y_m
    rvx, rvy = s.recoil_vx_m_per_s, s.recoil_vy_m_per_s
    loss, brake_work = 0.0, 0.0
    keeper_closed = False
    keeper_close_time = math.inf
    output_stop_time = math.inf
    proof_start_time = math.inf
    capture_time = math.inf
    eligible = abs(z) <= s.throat_half_height_m and abs(case.initial_orientation_deg) <= s.maximum_entry_orientation_deg
    pocket_enter_time = math.inf
    state = "FIRST_CONTACT"
    events: list[dict[str, float | str]] = [{"event": "a2_impact_handoff", "time_s": 0.0}]
    samples: list[Sample] = []
    peak_fn = peak_ft = peak_keeper = 0.0
    normal_impulse = proof_impulse = 0.0
    proof_hold_accum = 0.0
    terminal = "TIMEOUT"

    def forces(time_s: float) -> tuple[float, float, float, float, float, bool]:
        contact_raw = s.normal_stiffness_n_per_m * max(q, 0.0) + s.normal_damping_n_s_per_m * qv
        fn = max(0.0, contact_raw) if q > 0.0 else 0.0
        desired_ft = -s.tangential_stiffness_n_per_m * z - s.tangential_damping_n_s_per_m * zv
        ft = _clamp(desired_ft, -s.friction_coefficient * fn, s.friction_coefficient * fn) if fn > 0.0 else 0.0
        desired_tau = -s.orientation_stiffness_n_m_per_rad * theta - s.orientation_damping_n_m_s_per_rad * omega
        tau_limit = s.friction_coefficient * fn * 0.035
        tau = _clamp(desired_tau, -tau_limit, tau_limit) if fn > 0.0 else 0.0
        latch_extension = max(0.0, s.keeper_depth_m - q)
        keeper = max(0.0, s.keeper_stiffness_n_per_m * latch_extension - s.keeper_damping_n_s_per_m * qv) if keeper_closed else 0.0
        proof_force = 0.0
        proof_active = time_s >= proof_start_time and case.proof_load_n > 0.0
        if proof_active:
            proof_force = case.proof_load_n * min(1.0, (time_s - proof_start_time) / s.proof_ramp_s)
        return fn, ft, tau, keeper, proof_force, proof_active

    def record(time_s: float, current_state: str) -> None:
        fn, ft, _tau, keeper, proof_force, _active = forces(time_s)
        chord = math.hypot(
            s.receiver_contact_x_m + q - (s.guide_base_x_m + rx),
            s.receiver_center_y_m + z - (s.guide_base_y_m + ry),
        )
        samples.append(Sample(
            time_s, current_state, q, qv, z, zv, math.degrees(theta), omega, fn, ft, keeper,
            proof_force, length, payout_v, payout_v / (2.0 * math.pi * s.capstan_radius_m) * 60.0,
            length - s.deployed_tether_length_m, loss, brake_work, keeper_closed, eligible,
            rx, ry, rvx, rvy, chord,
        ))

    record(0.0, state)
    steps = round(s.maximum_duration_s / dt)
    for index in range(1, steps + 1):
        time_s = index * dt
        fn, ft, tau, keeper, proof_force, proof_active = forces(time_s)
        if q >= s.keeper_depth_m and pocket_enter_time == math.inf:
            pocket_enter_time = time_s
            events.append({"event": "keeper_depth_crossed", "time_s": time_s})
        if case.keeper_enabled and eligible and pocket_enter_time < math.inf and not keeper_closed and time_s >= pocket_enter_time + case.keeper_close_delay_s and q >= s.keeper_depth_m:
            keeper_closed = True
            keeper_close_time = time_s
            state = "KEEPER_CLOSED"
            events.append({"event": "positive_keeper_closed", "time_s": time_s})
        brake_applied = keeper_closed and time_s >= keeper_close_time + s.brake_delay_after_keeper_close_s and case.output_brake_force_n > 0.0
        payout_resistance = s.guide_drag_n + s.payout_damping_n_s_per_m * payout_v + (case.output_brake_force_n if brake_applied else 0.0)
        payout_a = -payout_resistance / s.payout_equivalent_mass_kg if payout_v > 0.0 else 0.0
        old_payout_v = payout_v
        payout_v = max(0.0, payout_v + payout_a * dt)
        length = min(s.total_tether_length_m, length + payout_v * dt)
        if brake_applied:
            brake_work += case.output_brake_force_n * 0.5 * (old_payout_v + payout_v) * dt
        if old_payout_v > 0.0 and payout_v == 0.0 and output_stop_time == math.inf:
            output_stop_time = time_s
            proof_start_time = time_s + s.proof_start_delay_after_output_stop_s
            events.append({"event": "output_payout_stopped", "time_s": time_s})

        q_a = (-fn + keeper - proof_force) / s.projectile_mass_kg
        z_a = ft / s.projectile_mass_kg
        omega_a = tau / s.projectile_inertia_kg_m2
        qv += q_a * dt; q += qv * dt
        zv += z_a * dt; z += zv * dt
        omega += omega_a * dt; theta += omega * dt
        rax = (-s.recoil_stiffness_n_per_m * rx - s.recoil_damping_n_s_per_m * rvx) / s.recoil_mass_kg
        ray = (-s.recoil_stiffness_n_per_m * ry - s.recoil_damping_n_s_per_m * rvy) / s.recoil_mass_kg
        rvx += rax * dt; rx += rvx * dt
        rvy += ray * dt; ry += rvy * dt
        loss += (s.normal_damping_n_s_per_m * qv * qv if fn > 0.0 else 0.0) * dt
        normal_impulse += (-fn + keeper - proof_force) * dt
        proof_impulse += proof_force * dt
        peak_fn = max(peak_fn, fn); peak_ft = max(peak_ft, abs(ft)); peak_keeper = max(peak_keeper, keeper)

        if fn > s.receiver_impact_capacity_n:
            terminal = "RECEIVER_IMPACT_OVERLOAD"
            events.append({"event": "receiver_impact_capacity_exceeded", "time_s": time_s})
            state = terminal
            break
        if keeper > case.keeper_capacity_n:
            keeper_closed = False
            terminal = "KEEPER_CAPACITY_EXCEEDED_RELEASED"
            events.append({"event": "keeper_capacity_exceeded", "time_s": time_s})
            state = terminal
            break
        if keeper_closed and keeper > 0.0 and capture_time == math.inf:
            capture_time = time_s
            state = "CAPTURED_UNPROVEN"
            events.append({"event": "keeper_bearing_contact", "time_s": time_s})
        if not keeper_closed and q <= 0.0 and qv < 0.0 and time_s > 0.001:
            terminal = "BOUNCED_OR_RELEASED"
            state = terminal
            events.append({"event": "projectile_left_receiver", "time_s": time_s})
            break
        if proof_active and proof_force >= 0.999 * case.proof_load_n and keeper_closed:
            proof_hold_accum += dt
            state = "PROOF_HOLD"
            if proof_hold_accum >= s.proof_hold_s:
                terminal = "READY_FOR_I1_HANDOFF"
                state = terminal
                events.append({"event": "prescribed_receiver_proof_passed", "time_s": time_s})
                break
        if index % stride == 0:
            record(time_s, state)
    if terminal == "TIMEOUT":
        if keeper_closed and capture_time < math.inf and output_stop_time == math.inf:
            terminal = "CAPTURED_OUTPUT_STILL_MOVING"
        elif keeper_closed and capture_time < math.inf:
            terminal = "CAPTURED_UNPROVEN"
        elif not eligible:
            terminal = "GEOMETRY_REJECTED_NO_CAPTURE"
        state = terminal
    final_time = min(index * dt, s.maximum_duration_s)
    record(final_time, state)
    initial_normal_momentum = s.projectile_mass_kg * case.normal_impact_speed_m_per_s
    final_normal_momentum = s.projectile_mass_kg * qv
    momentum_residual = final_normal_momentum - initial_normal_momentum - normal_impulse
    final = samples[-1]
    endpoint_dx = s.receiver_contact_x_m + q - (s.guide_base_x_m + rx)
    endpoint_dy = s.receiver_center_y_m + z - (s.guide_base_y_m + ry)
    summary: dict[str, float | str | bool] = {
        "case": case.name, "terminal_state": terminal,
        "captured": terminal in {"READY_FOR_I1_HANDOFF", "CAPTURED_UNPROVEN", "CAPTURED_OUTPUT_STILL_MOVING"},
        "proof_passed": terminal == "READY_FOR_I1_HANDOFF", "ready_for_i1_handoff": terminal == "READY_FOR_I1_HANDOFF",
        "terminal_time_s": final_time, "peak_normal_contact_force_n": peak_fn,
        "peak_tangential_contact_force_n": peak_ft, "peak_keeper_force_n": peak_keeper,
        "maximum_normal_penetration_m": max(row.normal_position_m for row in samples),
        "maximum_tangential_offset_m": max(abs(row.tangential_offset_m) for row in samples),
        "maximum_orientation_deg": max(abs(row.orientation_deg) for row in samples),
        "final_normal_velocity_m_per_s": qv, "final_tangential_velocity_m_per_s": zv,
        "normal_impulse_n_s": normal_impulse, "proof_impulse_n_s": proof_impulse,
        "normal_momentum_residual_kg_m_per_s": momentum_residual,
        "bumper_damping_loss_j": loss, "output_brake_work_j": brake_work,
        "impact_normal_kinetic_energy_j": 0.5 * s.projectile_mass_kg * case.normal_impact_speed_m_per_s ** 2,
        "initial_capstan_output_speed_rpm": s.payout_speed_m_per_s / (2.0 * math.pi * s.capstan_radius_m) * 60.0,
        "final_capstan_output_speed_rpm": final.capstan_output_speed_rpm,
        "added_slack_after_impact_m": final.added_slack_after_impact_m,
        "handoff_deployed_tether_length_m": final.deployed_tether_length_m,
        "handoff_payout_speed_m_per_s": final.payout_speed_m_per_s,
        "handoff_initial_tether_tension_n": s.initial_tether_tension_n,
        "handoff_endpoint_chord_length_m": final.endpoint_chord_length_m,
        "handoff_endpoint_horizontal_offset_m": endpoint_dx,
        "handoff_endpoint_vertical_offset_m": endpoint_dy,
        "handoff_free_slack_m": max(0.0, final.deployed_tether_length_m - final.endpoint_chord_length_m),
        "handoff_recoil_x_m": final.recoil_x_m, "handoff_recoil_y_m": final.recoil_y_m,
        "handoff_recoil_vx_m_per_s": final.recoil_vx_m_per_s,
        "handoff_recoil_vy_m_per_s": final.recoil_vy_m_per_s,
        "shared_tether_stiffness_n_per_m": s.shared_tether_stiffness_n_per_m,
        "keeper_capacity_n": case.keeper_capacity_n, "proof_load_n": case.proof_load_n,
        "structural_anchor_requirement_n": s.structural_anchor_requirement_n,
        "structural_anchor_requirement_demonstrated": False,
    }
    return Result(case, tuple(samples), tuple(events), summary)


def run_all_cases(s: Scenario, *, dt_s: float | None = None) -> dict[str, Result]:
    return {case.name: simulate_case(s, case, dt_s=dt_s) for case in s.cases}


def convergence_check(s: Scenario) -> dict[str, float]:
    case = next(c for c in s.cases if c.name == "nominal_engineered_receiver")
    base = simulate_case(s, case)
    fine = simulate_case(s, case, dt_s=s.physics_dt_s / 2.0)
    return {
        "peak_contact_force_difference_n": abs(float(base.summary["peak_normal_contact_force_n"]) - float(fine.summary["peak_normal_contact_force_n"])),
        "peak_keeper_force_difference_n": abs(float(base.summary["peak_keeper_force_n"]) - float(fine.summary["peak_keeper_force_n"])),
        "added_slack_difference_m": abs(float(base.summary["added_slack_after_impact_m"]) - float(fine.summary["added_slack_after_impact_m"])),
    }


def evaluate_acceptance(s: Scenario, results: dict[str, Result]) -> dict[str, bool]:
    nominal = results["nominal_engineered_receiver"].summary
    return {
        "nominal_reaches_proved_i1_handoff": bool(nominal["ready_for_i1_handoff"]),
        "nominal_proof_stays_within_keeper_capacity": float(nominal["peak_keeper_force_n"]) <= float(nominal["keeper_capacity_n"]),
        "flat_wall_never_becomes_capture": not bool(results["flat_wall_no_receiver"].summary["captured"]),
        "slow_keeper_bounces_or_releases": not bool(results["keeper_too_slow"].summary["captured"]),
        "bad_offset_and_orientation_do_not_capture": not bool(results["outside_receiver_throat"].summary["captured"]) and not bool(results["bad_head_orientation"].summary["captured"]),
        "weak_keeper_fails_under_proof": str(results["weak_keeper"].summary["terminal_state"]) == "KEEPER_CAPACITY_EXCEEDED_RELEASED",
        "impact_overload_is_explicit": str(results["receiver_impact_overload"].summary["terminal_state"]) == "RECEIVER_IMPACT_OVERLOAD",
        "missing_output_brake_blocks_ready_state": str(results["no_output_brake"].summary["terminal_state"]) == "CAPTURED_OUTPUT_STILL_MOVING",
        "missing_proof_load_blocks_ready_state": str(results["no_proof_load"].summary["terminal_state"]) == "CAPTURED_UNPROVEN",
        "nominal_handoff_preserves_slack_and_stopped_output": float(nominal["added_slack_after_impact_m"]) > 0.0 and abs(float(nominal["handoff_payout_speed_m_per_s"])) < 1e-12,
        "normal_impulse_momentum_ledger_closes": all(abs(float(r.summary["normal_momentum_residual_kg_m_per_s"])) < 1e-8 for r in results.values()),
        "time_step_refinement_is_converged": convergence_check(s)["peak_contact_force_difference_n"] < 10.0 and convergence_check(s)["peak_keeper_force_difference_n"] < 10.0 and convergence_check(s)["added_slack_difference_m"] < 0.001,
    }
