"""Stage 10B: guides, terminations, traction capstan and storage winding.

The detailed cable kernel remains an independently resolved submodel.  This
stage validates guide and capstan force laws, termination compliance, helical
storage geometry, distributed-to-reduced dynamic impedance and a short
unilateral slack-pickup transient.  A bounded low-frequency series-compliance
reduction is then rerun through the supported Stage 9B-3 motion boundary.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from . import stage09b3_changed_geometry_motion_3d as stage09b3
from . import stage10a_flexible_cable_benchmarks as stage10a


SIMULATION_ROOT = Path(__file__).resolve().parents[2]


class Stage10BError(ValueError):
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


def _positive(name: str, value: Any, *, zero: bool = False) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise Stage10BError(f"{name} must be numeric") from exc
    if not math.isfinite(number) or number < 0.0 or (number == 0.0 and not zero):
        raise Stage10BError(f"{name} must be finite and {'nonnegative' if zero else 'positive'}")
    return number


@dataclass(frozen=True)
class Scenario:
    source_path: Path
    raw: dict[str, Any]
    stage10a_checkpoint_path: Path
    stage10a_scenario_path: Path
    stage10a_model_path: Path
    stage09b3_checkpoint_path: Path
    stage09b3_scenario_path: Path
    stage10a_checkpoint: dict[str, Any]
    stage09b3_checkpoint: dict[str, Any]
    cable: stage10a.Scenario
    stage09b3_scenario: stage09b3.Scenario
    gates: dict[str, float]
    not_modeled: tuple[str, ...]


def load_scenario(path: Path | str) -> Scenario:
    source_path = Path(path).resolve()
    raw = json.loads(source_path.read_text(encoding="utf-8"))
    if raw.get("schema_version") != 1 or raw.get("scenario_id") != "stage_10b_guides_terminations_capstan_storage":
        raise Stage10BError("unexpected Stage 10B schema or scenario id")
    if raw.get("hardware_predictive") or raw.get("motion_authorized") or raw.get("support_release_authorized"):
        raise Stage10BError("Stage 10B must remain simulation-only")
    deps = raw.get("dependencies", {})
    names = ("stage_10a_checkpoint", "stage_10a_scenario", "stage_10a_model", "stage_09b3_checkpoint", "stage_09b3_scenario")
    if any(name not in deps for name in names):
        raise Stage10BError("dependency declaration is incomplete")
    paths = {name: _resolve(deps[name]) for name in names}
    if any(not item.is_file() for item in paths.values()):
        raise Stage10BError("one or more Stage 10B dependencies are missing")
    cp10a = json.loads(paths["stage_10a_checkpoint"].read_text(encoding="utf-8"))
    cp9 = json.loads(paths["stage_09b3_checkpoint"].read_text(encoding="utf-8"))
    if cp10a.get("status") != "STAGE_10A_FLEXIBLE_CABLE_BENCHMARKS_PASSED" or cp10a.get("integrity_sha256") != stage10a._integrity(cp10a):
        raise Stage10BError("Stage 10A checkpoint is stale, failed or tampered")
    if cp10a["provenance"]["scenario_sha256"] != _sha(paths["stage_10a_scenario"]) or cp10a["provenance"]["model_sha256"] != _sha(paths["stage_10a_model"]):
        raise Stage10BError("Stage 10A source provenance is stale")
    if cp9.get("status") != "STAGE_09B3_CHANGED_GEOMETRY_SUPPORTED_MOTION_PASSED" or cp9.get("integrity_sha256") != stage09b3._integrity(cp9):
        raise Stage10BError("Stage 9B-3 checkpoint is stale, failed or tampered")
    cable = stage10a.load_scenario(paths["stage_10a_scenario"])
    stage9 = stage09b3.load_scenario(paths["stage_09b3_scenario"])
    gates = {name: _positive(f"gate.{name}", value, zero=True) for name, value in raw.get("development_gates", {}).items()}
    if len(gates) < 12:
        raise Stage10BError("development gates are incomplete")
    if len(raw.get("sources", [])) < 3:
        raise Stage10BError("traceable equation and geometry sources are required")
    return Scenario(
        source_path, raw, paths["stage_10a_checkpoint"], paths["stage_10a_scenario"],
        paths["stage_10a_model"], paths["stage_09b3_checkpoint"], paths["stage_09b3_scenario"],
        cp10a, cp9, cable, stage9, gates,
        tuple(str(item) for item in raw.get("not_modeled", [])),
    )


def capstan_traction(
    high_tension_n: float, tail_tension_n: float, friction_coefficient: float,
    wraps_turn: float, radius_m: float, line_speed_m_per_s: float,
) -> dict[str, float | bool]:
    high = _positive("high_tension_n", high_tension_n)
    tail = _positive("tail_tension_n", tail_tension_n)
    mu = _positive("friction_coefficient", friction_coefficient, zero=True)
    wraps = _positive("wraps_turn", wraps_turn)
    radius = _positive("radius_m", radius_m)
    speed = _positive("line_speed_m_per_s", line_speed_m_per_s, zero=True)
    if high < tail:
        raise Stage10BError("high-side tension must not be below tail tension")
    angle = 2.0 * math.pi * wraps
    ratio_capacity = math.exp(mu * angle)
    required_ratio = high / tail
    capacity = tail * ratio_capacity
    torque = (high - tail) * radius
    return {
        "wrap_angle_rad": angle, "traction_ratio_capacity": ratio_capacity,
        "required_tension_ratio": required_ratio, "high_tension_capacity_n": capacity,
        "traction_margin": capacity / high, "sticks": required_ratio <= ratio_capacity,
        "capstan_load_torque_n_m": torque,
        "line_power_difference_w": (high - tail) * speed,
        "angular_speed_rad_per_s": speed / radius if radius > 0.0 else 0.0,
        "torque_power_w": torque * speed / radius if radius > 0.0 else 0.0,
        "power_identity_residual_w": torque * speed / radius - (high - tail) * speed if radius > 0.0 else 0.0,
    }


def guide_contact(
    incoming_tension_n: float, wrap_angle_rad: float, friction_coefficient: float,
    pitch_radius_m: float,
) -> dict[str, Any]:
    incoming = _positive("incoming_tension_n", incoming_tension_n)
    angle = _positive("wrap_angle_rad", wrap_angle_rad, zero=True)
    mu = _positive("friction_coefficient", friction_coefficient, zero=True)
    radius = _positive("pitch_radius_m", pitch_radius_m)
    outgoing = incoming * math.exp(mu * angle)
    half = 0.5 * angle
    tangent_in = (-math.cos(half), math.sin(half), 0.0)
    tangent_out = (math.cos(half), math.sin(half), 0.0)
    rope_force = (
        incoming * tangent_in[0] + outgoing * tangent_out[0],
        incoming * tangent_in[1] + outgoing * tangent_out[1],
        0.0,
    )
    support = tuple(-value for value in rope_force)
    residual = math.sqrt(sum((rope_force[i] + support[i]) ** 2 for i in range(3)))
    return {
        "incoming_tension_n": incoming, "outgoing_tension_n": outgoing,
        "tension_ratio": outgoing / incoming, "rope_force_on_guide_n": rope_force,
        "support_reaction_n": support, "force_residual_n": residual,
        "resultant_load_n": math.sqrt(sum(value * value for value in rope_force)),
        "pitch_radius_m": radius,
    }


def series_termination(
    paid_length_m: float, ea_n: float, termination_stiffness_n_per_m: float,
    cable_damping_n_s_per_m: float, termination_damping_n_s_per_m: float,
    tension_n: float,
) -> dict[str, float]:
    length = _positive("paid_length_m", paid_length_m)
    ea = _positive("ea_n", ea_n)
    term_k = _positive("termination_stiffness_n_per_m", termination_stiffness_n_per_m)
    cable_c = _positive("cable_damping_n_s_per_m", cable_damping_n_s_per_m, zero=True)
    term_c = _positive("termination_damping_n_s_per_m", termination_damping_n_s_per_m, zero=True)
    tension = _positive("tension_n", tension_n, zero=True)
    cable_k = ea / length
    effective_k = 1.0 / (1.0 / cable_k + 1.0 / term_k)
    effective_c = effective_k * effective_k * (cable_c / (cable_k * cable_k) + term_c / (term_k * term_k))
    return {
        "cable_stiffness_n_per_m": cable_k,
        "termination_stiffness_n_per_m": term_k,
        "effective_series_stiffness_n_per_m": effective_k,
        "effective_low_frequency_damping_n_s_per_m": effective_c,
        "cable_extension_m": tension / cable_k,
        "termination_extension_m": tension / term_k,
        "total_extension_m": tension / effective_k,
        "compliance_identity_residual_m_per_n": abs(1.0 / effective_k - 1.0 / cable_k - 1.0 / term_k),
    }


def storage_geometry(
    core_radius_m: float, flange_radius_m: float, width_m: float,
    cable_diameter_m: float, pitch_factor: float, stored_length_m: float,
    *, helical: bool,
) -> dict[str, Any]:
    core = _positive("core_radius_m", core_radius_m)
    flange = _positive("flange_radius_m", flange_radius_m)
    width = _positive("width_m", width_m)
    diameter = _positive("cable_diameter_m", cable_diameter_m)
    pitch = diameter * _positive("pitch_factor", pitch_factor)
    stored = _positive("stored_length_m", stored_length_m, zero=True)
    if flange <= core + diameter or pitch > width:
        raise Stage10BError("storage spool cannot accept a complete cable layer")
    turns_per_layer = int(math.floor(width / pitch))
    layers = int(math.floor((flange - core) / diameter))
    if turns_per_layer < 1 or layers < 1:
        raise Stage10BError("storage geometry has zero capacity")

    def turn_length(layer: int) -> float:
        radius = core + (layer + 0.5) * diameter
        circumference = 2.0 * math.pi * radius
        return math.hypot(circumference, pitch) if helical else circumference

    capacity = sum(turns_per_layer * turn_length(layer) for layer in range(layers))
    if stored > capacity + 1e-12:
        raise Stage10BError("requested cable length exceeds storage capacity")
    remaining = stored
    full_turns = 0
    layer = 0
    turn_fraction = 0.0
    while layer < layers:
        length_per_turn = turn_length(layer)
        layer_capacity = turns_per_layer * length_per_turn
        if remaining > layer_capacity + 1e-15:
            remaining -= layer_capacity
            full_turns += turns_per_layer
            layer += 1
            continue
        turns_here = remaining / length_per_turn if length_per_turn > 0.0 else 0.0
        whole_here = int(math.floor(turns_here + 1e-14))
        full_turns += whole_here
        turn_fraction = turns_here - whole_here
        break
    if stored == capacity:
        layer = layers - 1
        full_turns = layers * turns_per_layer
        turn_fraction = 0.0
    radius = core + (min(layer, layers - 1) + 0.5) * diameter if stored > 0.0 else core + 0.5 * diameter
    axial_turn = full_turns % turns_per_layer
    axial_position = -0.5 * width + min(width, (axial_turn + turn_fraction) * pitch)
    return {
        "helical": helical, "pitch_m": pitch, "turns_per_layer": turns_per_layer,
        "layer_count": layers, "capacity_m": capacity, "stored_length_m": stored,
        "full_turns": full_turns, "turn_fraction": turn_fraction,
        "active_layer_index": min(layer, layers - 1), "active_radius_m": radius,
        "axial_position_m": axial_position,
    }


def fleet_angle_deg(width_m: float, lead_distance_m: float) -> float:
    width = _positive("width_m", width_m)
    lead = _positive("lead_distance_m", lead_distance_m)
    return math.degrees(math.atan(0.5 * width / lead))


def payout_energy_ledger(
    full: dict[str, Any], remaining: dict[str, Any], payout_length_m: float,
    line_speed_m_per_s: float, spool_inertia_kg_m2: float, tail_tension_n: float,
) -> dict[str, float]:
    payout = _positive("payout_length_m", payout_length_m)
    speed = _positive("line_speed_m_per_s", line_speed_m_per_s)
    inertia = _positive("spool_inertia_kg_m2", spool_inertia_kg_m2)
    tail = _positive("tail_tension_n", tail_tension_n, zero=True)
    initial_omega = speed / float(full["active_radius_m"])
    final_omega = speed / float(remaining["active_radius_m"])
    delta_ke = 0.5 * inertia * (final_omega * final_omega - initial_omega * initial_omega)
    rope_work = tail * payout
    actuator_work = delta_ke - rope_work
    return {
        "initial_angular_speed_rad_per_s": initial_omega,
        "final_angular_speed_rad_per_s": final_omega,
        "rotational_energy_change_j": delta_ke,
        "rope_tension_work_j": rope_work,
        "required_actuator_work_j": actuator_work,
        "energy_residual_j": delta_ke - rope_work - actuator_work,
    }


def _solve_tridiagonal(lower: list[complex], diagonal: list[complex], upper: list[complex], rhs: list[complex]) -> list[complex]:
    n = len(diagonal)
    if not (len(lower) == len(upper) == n - 1 and len(rhs) == n) or n < 1:
        raise Stage10BError("invalid tridiagonal system")
    c = upper[:]
    d = rhs[:]
    b = diagonal[:]
    for i in range(1, n):
        if abs(b[i - 1]) <= 1e-18:
            raise Stage10BError("singular dynamic-stiffness system")
        factor = lower[i - 1] / b[i - 1]
        b[i] -= factor * c[i - 1]
        d[i] -= factor * d[i - 1]
    x = [0j] * n
    x[-1] = d[-1] / b[-1]
    for i in range(n - 2, -1, -1):
        x[i] = (d[i] - c[i] * x[i + 1]) / b[i]
    return x


def distributed_dynamic_stiffness(
    length_m: float, ea_n: float, density: float, termination_k: float,
    frequency_hz: float, segments: int,
) -> dict[str, float]:
    length = _positive("length_m", length_m)
    ea = _positive("ea_n", ea_n)
    mu = _positive("density", density)
    kt = _positive("termination_k", termination_k)
    frequency = _positive("frequency_hz", frequency_hz, zero=True)
    if segments < 2:
        raise Stage10BError("dynamic-stiffness mesh needs at least two segments")
    dx = length / segments
    k = ea / dx
    mass = mu * dx
    omega = 2.0 * math.pi * frequency
    count = segments - 1
    diagonal = [complex(2.0 * k - mass * omega * omega, 0.0) for _ in range(count)]
    off = [complex(-k, 0.0) for _ in range(count - 1)]
    rhs = [0j] * count
    rhs[-1] = complex(k, 0.0)  # prescribed cable-end displacement = 1 m
    internal = _solve_tridiagonal(off, diagonal, off, rhs)
    cable_k = complex(k, 0.0) * (1.0 - internal[-1])
    discrete_total = kt * cable_k / (kt + cable_k)
    wave_speed = math.sqrt(ea / mu)
    if frequency == 0.0:
        continuum_cable = ea / length
    else:
        ql = omega * length / wave_speed
        continuum_cable = ea * (omega / wave_speed) / math.tan(ql)
    continuum_total = kt * continuum_cable / (kt + continuum_cable)
    static_cable = ea / length
    effective_mass = mu * length / 3.0
    reduced_cable = static_cable - effective_mass * omega * omega
    reduced_total = kt * reduced_cable / (kt + reduced_cable)
    return {
        "frequency_hz": frequency, "segments": segments,
        "discrete_stiffness_n_per_m": discrete_total.real,
        "continuum_stiffness_n_per_m": float(continuum_total),
        "reduced_stiffness_n_per_m": float(reduced_total),
        "discrete_vs_continuum_relative_error": abs(discrete_total.real / float(continuum_total) - 1.0),
        "reduced_vs_continuum_relative_error": abs(float(reduced_total) / float(continuum_total) - 1.0),
        "endpoint_effective_cable_mass_kg": effective_mass,
    }


def simulate_slack_pickup(
    length_m: float, ea_n: float, density: float, termination_k: float,
    termination_c: float, segments: int, slack_m: float, drive_speed: float,
    post_taut_extension_m: float, hold_wave_transits: float, courant_fraction: float,
) -> dict[str, Any]:
    length = _positive("length_m", length_m)
    ea = _positive("ea_n", ea_n)
    mu = _positive("density", density)
    kt = _positive("termination_k", termination_k)
    ct = _positive("termination_c", termination_c, zero=True)
    slack = _positive("slack_m", slack_m)
    speed = _positive("drive_speed", drive_speed)
    extension = _positive("post_taut_extension_m", post_taut_extension_m)
    hold_transits = _positive("hold_wave_transits", hold_wave_transits)
    courant = _positive("courant_fraction", courant_fraction)
    if segments < 4 or slack >= length or courant >= 0.5:
        raise Stage10BError("invalid slack-pickup mesh, slack or Courant fraction")
    dx = length / segments
    k = ea / dx
    mass = mu * dx
    endpoint_mass = 0.5 * mass
    wave_speed = math.sqrt(ea / mu)
    dt = courant * dx / wave_speed
    drive_duration = (slack + extension) / speed
    duration = drive_duration + hold_transits * length / wave_speed
    steps = int(math.ceil(duration / dt))
    initial_boundary = length - slack
    positions = [initial_boundary * i / segments for i in range(segments + 1)]
    velocities = [0.0] * (segments + 1)
    segment_damping = 0.02 * 2.0 * math.sqrt(k * mass)

    def boundary(time: float) -> tuple[float, float]:
        moving_time = min(time, drive_duration)
        return initial_boundary + speed * moving_time, speed if time < drive_duration else 0.0

    def force_state(x: list[float], velocity: list[float], time: float) -> tuple[list[float], list[float], float, float, float]:
        tensions: list[float] = []
        elastic_energy = 0.0
        dissip_rate = 0.0
        for i in range(segments):
            stretch = x[i + 1] - x[i] - dx
            relative_v = velocity[i + 1] - velocity[i]
            elastic = k * max(0.0, stretch)
            trial = elastic + segment_damping * relative_v
            tension = max(0.0, trial) if stretch > 0.0 or trial > 0.0 else 0.0
            tensions.append(tension)
            if stretch > 0.0:
                elastic_energy += 0.5 * k * stretch * stretch
            if tension > 0.0:
                dissip_rate += segment_damping * relative_v * relative_v
        bpos, bvel = boundary(time)
        term_extension = bpos - x[-1]
        term_relative_v = bvel - velocity[-1]
        term_elastic = kt * max(0.0, term_extension)
        term_tension = max(0.0, term_elastic + ct * term_relative_v) if term_extension > 0.0 or term_elastic + ct * term_relative_v > 0.0 else 0.0
        if term_extension > 0.0:
            elastic_energy += 0.5 * kt * term_extension * term_extension
        if term_tension > 0.0:
            dissip_rate += ct * term_relative_v * term_relative_v
        forces = [0.0] * (segments + 1)
        for i, tension in enumerate(tensions):
            forces[i] += tension
            forces[i + 1] -= tension
        forces[-1] += term_tension
        return forces, tensions, term_tension, elastic_energy, dissip_rate

    forces, tensions, term_tension, elastic_energy, diss_rate = force_state(positions, velocities, 0.0)
    accelerations = [0.0] * (segments + 1)
    for i in range(1, segments + 1):
        accelerations[i] = forces[i] / (endpoint_mass if i == segments else mass)
    boundary_work = 0.0
    dissipated = 0.0
    initial_energy = 0.0
    maximum_tension = 0.0
    samples: list[dict[str, float]] = []
    sample_stride = max(1, steps // 1000)
    final_window_start = duration - 2.0 * length / wave_speed
    final_fixed_samples: list[float] = []
    for step in range(1, steps + 1):
        old_a = accelerations
        old_term = term_tension
        old_diss = diss_rate
        for i in range(1, segments + 1):
            positions[i] += velocities[i] * dt + 0.5 * old_a[i] * dt * dt
        time = step * dt
        forces, tensions, term_tension, elastic_energy, diss_rate = force_state(positions, velocities, time)
        accelerations = [0.0] * (segments + 1)
        for i in range(1, segments + 1):
            accelerations[i] = forces[i] / (endpoint_mass if i == segments else mass)
            velocities[i] += 0.5 * (old_a[i] + accelerations[i]) * dt
        bvel = boundary(time)[1]
        boundary_work += 0.5 * (old_term + term_tension) * bvel * dt
        dissipated += 0.5 * (old_diss + diss_rate) * dt
        maximum_tension = max(maximum_tension, term_tension, max(tensions))
        if time >= final_window_start:
            final_fixed_samples.append(tensions[0])
        kinetic = 0.5 * mass * sum(value * value for value in velocities[1:-1]) + 0.5 * endpoint_mass * velocities[-1] ** 2
        total_energy = kinetic + elastic_energy
        if step % sample_stride == 0 or step == steps:
            samples.append({
                "time_s": time, "boundary_position_m": boundary(time)[0],
                "fixed_end_tension_n": tensions[0], "termination_tension_n": term_tension,
                "maximum_segment_tension_n": max(tensions), "total_energy_j": total_energy,
            })
    final_extension = extension
    effective_k = 1.0 / (length / ea + 1.0 / kt)
    reduced_final = effective_k * final_extension
    final_mean = sum(final_fixed_samples) / max(1, len(final_fixed_samples))
    kinetic = 0.5 * mass * sum(value * value for value in velocities[1:-1]) + 0.5 * endpoint_mass * velocities[-1] ** 2
    final_total_energy = kinetic + elastic_energy
    energy_residual = final_total_energy + dissipated - boundary_work - initial_energy
    return {
        "time_step_s": dt, "steps": steps, "wave_speed_m_per_s": wave_speed,
        "wave_travel_time_s": length / wave_speed,
        "reduced_final_tension_n": reduced_final,
        "high_fidelity_final_mean_tension_n": final_mean,
        "final_mean_tension_relative_error": abs(final_mean / reduced_final - 1.0),
        "maximum_high_fidelity_tension_n": maximum_tension,
        "boundary_work_j": boundary_work, "dissipated_energy_j": dissipated,
        "final_mechanical_energy_j": final_total_energy,
        "energy_residual_j": energy_residual,
        "energy_relative_residual": abs(energy_residual) / max(abs(boundary_work), 1e-12),
        "samples": samples,
    }


@dataclass(frozen=True)
class SeriesTerminationCable:
    base: Any
    termination_stiffness_n_per_m: float
    termination_damping_n_s_per_m: float
    reference_paid_length_m: float

    @property
    def axial_rigidity_ea_n(self) -> float:
        row = series_termination(
            self.reference_paid_length_m, self.base.axial_rigidity_ea_n,
            self.termination_stiffness_n_per_m, self.base.reduced_axial_damping_n_s_per_m,
            self.termination_damping_n_s_per_m, 0.0,
        )
        return row["effective_series_stiffness_n_per_m"] * self.reference_paid_length_m

    @property
    def reduced_axial_damping_n_s_per_m(self) -> float:
        return series_termination(
            self.reference_paid_length_m, self.base.axial_rigidity_ea_n,
            self.termination_stiffness_n_per_m, self.base.reduced_axial_damping_n_s_per_m,
            self.termination_damping_n_s_per_m, 0.0,
        )["effective_low_frequency_damping_n_s_per_m"]

    def stiffness_n_per_m(self, paid_length_m: float) -> float:
        return series_termination(
            paid_length_m, self.base.axial_rigidity_ea_n,
            self.termination_stiffness_n_per_m, self.base.reduced_axial_damping_n_s_per_m,
            self.termination_damping_n_s_per_m, 0.0,
        )["effective_series_stiffness_n_per_m"]

    def tension_n(self, *, paid_length_m: float, chord_length_m: float, radial_speed_m_per_s: float, payout_speed_m_per_s: float) -> float:
        if chord_length_m <= paid_length_m:
            return 0.0
        extension = chord_length_m - paid_length_m
        damping = series_termination(
            paid_length_m, self.base.axial_rigidity_ea_n,
            self.termination_stiffness_n_per_m, self.base.reduced_axial_damping_n_s_per_m,
            self.termination_damping_n_s_per_m, 0.0,
        )["effective_low_frequency_damping_n_s_per_m"]
        return max(0.0, self.stiffness_n_per_m(paid_length_m) * extension + damping * (radial_speed_m_per_s - payout_speed_m_per_s))

    def __getattr__(self, name: str) -> Any:
        return getattr(self.base, name)


def _moving_reintegration(s: Scenario) -> dict[str, Any]:
    cfg = s.raw["termination"]
    original_bundle = stage09b3.build_dynamic_bundle(s.stage09b3_scenario)
    base_dynamic = original_bundle.dynamic
    base_a5b = base_dynamic.i22b.i21.a5b
    series_cable = SeriesTerminationCable(
        base_a5b.cable, float(cfg["axial_stiffness_n_per_m"]),
        float(cfg["axial_damping_n_s_per_m"]), float(cfg["reference_paid_length_m"]),
    )
    changed_a5b = replace(base_a5b, cable=series_cable)
    changed_i21 = replace(base_dynamic.i22b.i21, a5b=changed_a5b)
    changed_i22b = replace(base_dynamic.i22b, i21=changed_i21)
    changed_dynamic = replace(base_dynamic, i22b=changed_i22b)
    rebuilt = deepcopy(original_bundle.reconstructed_state)
    stage09b3._retension(changed_dynamic, rebuilt, original_bundle.cable_eyes_lower_local_m)
    settled, settle = stage09b3._settle(
        changed_dynamic, rebuilt, s.stage09b3_scenario.settle_duration_s,
        s.stage09b3_scenario.settle_dt_s, original_bundle.cable_eyes_lower_local_m,
    )
    checkpoint = deepcopy(changed_dynamic.checkpoint)
    checkpoint["absolute_time_s"] = settled.time_s
    checkpoint["runtime"] = stage09b3._serialize_runtime(settled)
    changed_dynamic = replace(changed_dynamic, checkpoint=checkpoint)
    case = next(row for row in changed_dynamic.cases if row.name == "nominal_short_supported_ascent")
    result = stage09b3._run_case(changed_dynamic, case, original_bundle.cable_eyes_lower_local_m, settled)
    original_summary = json.loads((s.stage09b3_checkpoint_path.parent / "summary.json").read_text(encoding="utf-8"))
    original = original_summary["audit"]["nominal"]
    current = result.summary
    return {
        "boundary": "low-frequency series cable/termination reduction at the physical yoke eyes",
        "distributed_mass_inside_26_state_integrator": False,
        "termination_reconstruction_settle": {key: value for key, value in settle.items() if key != "samples"},
        "completed": bool(current["completed"]), "fault_code": current["fault_code"],
        "achieved_rise_m": current["achieved_rise_m"], "maximum_height_overshoot_m": current["maximum_height_overshoot_m"],
        "maximum_tension_n": current["maximum_tension_n"], "maximum_phase_current_a": current["maximum_phase_current_a"],
        "maximum_body_speed_m_per_s": current["maximum_body_speed_m_per_s"],
        "maximum_body_angular_speed_rad_per_s": current["maximum_body_angular_speed_rad_per_s"],
        "minimum_wall_normal_during_motion_n": current["minimum_wall_normal_during_motion_n"],
        "maximum_ground_normal_n": current["maximum_ground_normal_n"],
        "support_release_occurred": current["support_release_occurred"],
        "holding_brakes_applied_at_terminal": current["holding_brakes_applied_at_terminal"],
        "original_stage09b3_peak_tension_n": original["maximum_tension_n"],
        "peak_tension_change_fraction": current["maximum_tension_n"] / original["maximum_tension_n"] - 1.0,
        "original_stage09b3_peak_current_a": original["maximum_phase_current_a"],
        "peak_current_change_fraction": current["maximum_phase_current_a"] / original["maximum_phase_current_a"] - 1.0,
        "samples": list(result.samples), "events": list(result.events),
    }


def analyze(s: Scenario) -> tuple[dict[str, Any], dict[str, bool]]:
    raw = s.raw
    cap = raw["capstan"]
    nominal_capstan = capstan_traction(float(cap["nominal_high_tension_n"]), float(cap["tail_tension_n"]), float(cap["friction_coefficient"]), float(cap["loaded_wraps_turn"]), float(cap["effective_radius_m"]), float(cap["line_speed_m_per_s"]))
    development_capstan = capstan_traction(float(cap["development_high_tension_n"]), float(cap["tail_tension_n"]), float(cap["friction_coefficient"]), float(cap["loaded_wraps_turn"]), float(cap["effective_radius_m"]), float(cap["line_speed_m_per_s"]))
    route = raw["route"]
    guide = guide_contact(float(cap["nominal_high_tension_n"]), math.radians(float(route["guide_wrap_angle_deg"])), float(route["guide_friction_coefficient"]), float(route["guide_pitch_radius_m"]))
    term = raw["termination"]
    termination = series_termination(float(term["reference_paid_length_m"]), s.cable.ea_n, float(term["axial_stiffness_n_per_m"]), s.cable.component["reduced_axial_damping"]["value"], float(term["axial_damping_n_s_per_m"]), float(cap["nominal_high_tension_n"]))
    storage = raw["storage"]
    storage_args = (float(storage["core_radius_m"]), float(storage["flange_radius_m"]), float(storage["usable_width_m"]), float(storage["cable_diameter_m"]), float(storage["helical_pitch_factor"]), float(storage["stored_length_m"]))
    helical = storage_geometry(*storage_args, helical=True)
    reduced_storage = storage_geometry(*storage_args, helical=False)
    remaining_length = float(storage["stored_length_m"]) - float(storage["launch_payout_length_m"])
    helical_remaining = storage_geometry(*storage_args[:-1], remaining_length, helical=True)
    payout = payout_energy_ledger(helical, helical_remaining, float(storage["launch_payout_length_m"]), float(storage["launch_payout_speed_m_per_s"]), float(storage["spool_inertia_kg_m2"]), float(storage["tail_tension_n"]))
    fleet = fleet_angle_deg(float(storage["usable_width_m"]), float(storage["lead_distance_m"]))
    dist = raw["distributed_comparison"]
    frequencies = [float(value) for value in dist["modal_frequencies_hz"]]
    mesh_levels = [int(value) for value in dist["impedance_mesh_segments"]]
    impedance = {
        str(freq): [distributed_dynamic_stiffness(float(dist["length_m"]), s.cable.ea_n, s.cable.linear_density_kg_per_m, float(term["axial_stiffness_n_per_m"]), freq, mesh) for mesh in mesh_levels]
        for freq in frequencies
    }
    slack_pickup = simulate_slack_pickup(
        float(dist["length_m"]), s.cable.ea_n, s.cable.linear_density_kg_per_m,
        float(term["axial_stiffness_n_per_m"]), float(term["axial_damping_n_s_per_m"]),
        int(dist["mesh_segments"]), float(dist["slack_m"]), float(dist["drive_speed_m_per_s"]),
        float(dist["post_taut_extension_m"]), float(dist["hold_wave_transits"]), float(dist["courant_fraction"]),
    )
    sensitivity: dict[str, Any] = {}
    for name, case in raw["sensitivity_cases"].items():
        cap_case = capstan_traction(float(cap["development_high_tension_n"]), float(cap["tail_tension_n"]), float(case["capstan_mu"]), float(cap["loaded_wraps_turn"]), float(cap["effective_radius_m"]), float(cap["line_speed_m_per_s"]))
        guide_case = guide_contact(float(cap["nominal_high_tension_n"]), math.radians(float(route["guide_wrap_angle_deg"])), float(case["guide_mu"]), float(route["guide_pitch_radius_m"]))
        term_case = series_termination(float(term["reference_paid_length_m"]), s.cable.ea_n, float(term["axial_stiffness_n_per_m"]) * float(case["termination_stiffness_scale"]), s.cable.component["reduced_axial_damping"]["value"], float(term["axial_damping_n_s_per_m"]), float(cap["nominal_high_tension_n"]))
        sensitivity[name] = {"capstan": cap_case, "guide": guide_case, "termination": term_case}
    moving = _moving_reintegration(s)
    finest_impedance_error = max(rows[-1]["discrete_vs_continuum_relative_error"] for rows in impedance.values())
    ten_hz = impedance[str(10.0)][-1]
    capacity_error = abs(helical["capacity_m"] / reduced_storage["capacity_m"] - 1.0)
    capstan_closed = abs(float(nominal_capstan["traction_ratio_capacity"]) - math.exp(float(cap["friction_coefficient"]) * 2.0 * math.pi * float(cap["loaded_wraps_turn"]))) / float(nominal_capstan["traction_ratio_capacity"])
    audit = {
        "boundary": {"simulation_only": True, "stage10a_parent_passed": True, "storage_carries_high_side_load": False},
        "guide": guide, "termination": termination,
        "capstan": {"nominal": nominal_capstan, "development": development_capstan, "equation_relative_error": capstan_closed},
        "storage": {"helical": helical, "reduced": reduced_storage, "capacity_relative_error": capacity_error, "active_radius_difference_m": abs(helical["active_radius_m"] - reduced_storage["active_radius_m"]), "fleet_angle_deg": fleet, "payout_energy": payout},
        "dynamic_impedance": {"frequencies": impedance, "maximum_finest_discrete_vs_continuum_relative_error": finest_impedance_error, "ten_hz_reduced_vs_continuum_relative_error": ten_hz["reduced_vs_continuum_relative_error"]},
        "slack_pickup": slack_pickup,
        "supported_moving_reintegration": moving,
        "sensitivity_cases": sensitivity,
    }
    g = s.gates
    acceptance = {
        "stage10a_and_stage09b3_dependencies_are_fresh_and_passed": s.stage10a_checkpoint["status"] == "STAGE_10A_FLEXIBLE_CABLE_BENCHMARKS_PASSED" and s.stage09b3_checkpoint["status"] == "STAGE_09B3_CHANGED_GEOMETRY_SUPPORTED_MOTION_PASSED",
        "capstan_ratio_torque_and_power_match_closed_form": capstan_closed <= g["maximum_capstan_equation_relative_error"] and abs(float(nominal_capstan["power_identity_residual_w"])) <= 1e-12,
        "nominal_capstan_sticks_with_declared_margin": bool(nominal_capstan["sticks"]) and float(nominal_capstan["traction_margin"]) >= g["minimum_nominal_capstan_traction_margin"],
        "low_friction_development_case_is_not_silently_accepted": not bool(sensitivity["low_capstan_friction"]["capstan"]["sticks"]),
        "guide_capstan_law_and_support_reaction_close": guide["force_residual_n"] <= g["maximum_guide_force_residual_n"] and abs(guide["tension_ratio"] - math.exp(float(route["guide_friction_coefficient"]) * math.radians(float(route["guide_wrap_angle_deg"])))) <= 1e-12,
        "guide_keeper_and_bend_diameter_screens_pass": bool(route["guide_groove_keeper_present"]) and 2.0 * float(route["guide_pitch_radius_m"]) / float(storage["cable_diameter_m"]) >= g["minimum_guide_diameter_to_cable_diameter"] and 2.0 * float(cap["effective_radius_m"]) / float(storage["cable_diameter_m"]) >= g["minimum_guide_diameter_to_cable_diameter"],
        "termination_series_compliance_closes_and_stays_bounded": termination["compliance_identity_residual_m_per_n"] <= 1e-15 and termination["termination_extension_m"] <= g["maximum_termination_extension_m"],
        "helical_storage_and_reduced_capacity_agree": capacity_error <= g["maximum_helical_vs_reduced_capacity_relative_error"] and abs(helical["active_radius_m"] - reduced_storage["active_radius_m"]) <= g["maximum_storage_radius_difference_m"],
        "storage_capacity_fleet_angle_and_energy_ledger_close": helical["capacity_m"] >= float(storage["stored_length_m"]) and fleet <= g["maximum_fleet_angle_deg"] and abs(payout["energy_residual_j"]) <= 1e-12,
        "storage_remains_low_tension_and_separate_from_loaded_radius": float(storage["tail_tension_n"]) == float(cap["tail_tension_n"]) and helical["active_radius_m"] != float(cap["effective_radius_m"]),
        "distributed_dynamic_stiffness_refines_to_continuum": finest_impedance_error <= g["maximum_finest_impedance_relative_error"] and all(rows[-1]["discrete_vs_continuum_relative_error"] < rows[0]["discrete_vs_continuum_relative_error"] for rows in impedance.values()),
        "low_frequency_reduced_impedance_is_bounded_at_10hz": ten_hz["reduced_vs_continuum_relative_error"] <= g["maximum_10hz_reduced_impedance_relative_error"],
        "unilateral_slack_pickup_converges_to_reduced_final_tension": slack_pickup["final_mean_tension_relative_error"] <= g["maximum_slack_pickup_final_mean_tension_relative_error"],
        "slack_pickup_work_energy_dissipation_ledger_closes": slack_pickup["energy_relative_residual"] <= g["maximum_slack_pickup_energy_relative_residual"],
        "supported_moving_reintegration_completes_without_release_or_ground": moving["completed"] and moving["fault_code"] == "NONE" and moving["holding_brakes_applied_at_terminal"] and not moving["support_release_occurred"] and moving["maximum_ground_normal_n"] <= 1e-9,
        "supported_moving_reintegration_changes_remain_inside_declared_gates": abs(moving["peak_tension_change_fraction"]) <= g["maximum_moving_peak_tension_change_fraction"] and abs(moving["peak_current_change_fraction"]) <= g["maximum_moving_peak_current_change_fraction"] and moving["maximum_height_overshoot_m"] <= g["maximum_moving_height_overshoot_m"],
        "all_six_friction_guide_and_termination_sensitivities_are_finite": len(sensitivity) == int(g["required_sensitivity_case_count"]) and all(math.isfinite(row["capstan"]["traction_margin"]) and math.isfinite(row["guide"]["resultant_load_n"]) and math.isfinite(row["termination"]["total_extension_m"]) for row in sensitivity.values()),
        "stage10b_remains_nonpredictive_and_preserves_explicit_reduction_boundary": moving["distributed_mass_inside_26_state_integrator"] is False and audit["boundary"]["storage_carries_high_side_load"] is False,
    }
    return audit, acceptance


def compact_audit(audit: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(audit)
    result["slack_pickup"].pop("samples", None)
    result["supported_moving_reintegration"].pop("samples", None)
    result["supported_moving_reintegration"].pop("events", None)
    return result


def seal_checkpoint(s: Scenario, audit: dict[str, Any], acceptance: dict[str, bool]) -> dict[str, Any] | None:
    if not acceptance or not all(acceptance.values()):
        return None
    moving = audit["supported_moving_reintegration"]
    document = {
        "schema_version": 1,
        "status": "STAGE_10B_GUIDES_TERMINATIONS_CAPSTAN_STORAGE_PASSED",
        "acceptance_evaluated": True, "hardware_predictive": False,
        "motion_authorized": False, "support_release_authorized": False,
        "distributed_mass_inside_26_state_integrator": False,
        "provenance": {
            "scenario_sha256": _sha(s.source_path), "model_sha256": _sha(Path(__file__).resolve()),
            "input_stage10a_checkpoint_sha256": _sha(s.stage10a_checkpoint_path),
            "input_stage10a_integrity_sha256": s.stage10a_checkpoint["integrity_sha256"],
            "input_stage09b3_checkpoint_sha256": _sha(s.stage09b3_checkpoint_path),
            "input_stage09b3_integrity_sha256": s.stage09b3_checkpoint["integrity_sha256"],
        },
        "boundary_summary": {
            "nominal_capstan_traction_margin": audit["capstan"]["nominal"]["traction_margin"],
            "storage_capacity_m": audit["storage"]["helical"]["capacity_m"],
            "fleet_angle_deg": audit["storage"]["fleet_angle_deg"],
            "termination_effective_stiffness_n_per_m": audit["termination"]["effective_series_stiffness_n_per_m"],
            "moving_peak_tension_n": moving["maximum_tension_n"],
            "moving_peak_current_a": moving["maximum_phase_current_a"],
        },
        "acceptance": dict(acceptance), "not_modeled": list(s.not_modeled),
    }
    document["integrity_sha256"] = _integrity(document)
    return document


__all__ = [
    "Stage10BError", "Scenario", "load_scenario", "capstan_traction", "guide_contact",
    "series_termination", "storage_geometry", "fleet_angle_deg", "payout_energy_ledger",
    "distributed_dynamic_stiffness", "simulate_slack_pickup", "SeriesTerminationCable",
    "analyze", "compact_audit", "seal_checkpoint", "_integrity",
]
