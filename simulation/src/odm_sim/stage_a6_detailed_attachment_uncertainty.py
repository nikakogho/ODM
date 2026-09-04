"""Stage A6 detailed target/contact/keeper uncertainty development model.

This is a bounded simulation model, not a hardware qualification.  It imports
the exact nominal A5B contact geometry, replaces the binary receiver predicate
with an explicit geometric and compliant-contact screen, and reports failure
regions instead of converting every contact into a capture.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any


class StageA6Error(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _integrity(document: dict[str, Any]) -> str:
    unsigned = deepcopy(document)
    unsigned.pop("integrity_sha256", None)
    encoded = json.dumps(unsigned, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _resolve(root: Path, value: str) -> Path:
    path = Path(value)
    return path.resolve() if path.is_absolute() else (root / path).resolve()


def _finite_positive(value: Any, name: str, *, allow_zero: bool = False) -> float:
    x = float(value)
    if not math.isfinite(x) or (x < 0.0 if allow_zero else x <= 0.0):
        raise StageA6Error(f"{name} must be finite and {'nonnegative' if allow_zero else 'positive'}")
    return x


@dataclass(frozen=True)
class Scenario:
    source_path: Path
    root: Path
    raw: dict[str, Any]
    dependency_paths: dict[str, Path]
    a5b_summary: dict[str, Any]
    a5b_snapshot: dict[str, Any]
    a5b_nominal_history: list[dict[str, Any]]

    @property
    def target(self) -> dict[str, Any]:
        return self.raw["candidate_target"]

    @property
    def keeper(self) -> dict[str, Any]:
        return self.raw["keeper_and_retention"]

    @property
    def imported(self) -> dict[str, Any]:
        return self.raw["imported_nominal_contact"]

    @property
    def solver(self) -> dict[str, Any]:
        return self.raw["solver"]

    @property
    def gates(self) -> dict[str, Any]:
        return self.raw["acceptance_gates"]

    @property
    def not_modeled(self) -> tuple[str, ...]:
        return tuple(self.raw["not_modeled"])


def load_scenario(path: str | Path) -> Scenario:
    source = Path(path).resolve()
    raw = json.loads(source.read_text(encoding="utf-8"))
    root = source.parent.parent
    if raw.get("schema_version") != 1 or raw.get("hardware_predictive") is not False:
        raise StageA6Error("Stage A6 must remain schema 1 and non-hardware-predictive")
    if raw.get("motion_authorized") is not False or raw.get("support_release_authorized") is not False:
        raise StageA6Error("Stage A6 cannot authorize motion or support release")
    dependencies = {name: _resolve(root, value) for name, value in raw["dependencies"].items()}
    for name, dependency in dependencies.items():
        if not dependency.is_file():
            raise StageA6Error(f"missing dependency {name}: {dependency}")
    summary = json.loads(dependencies["a5b_summary"].read_text(encoding="utf-8"))
    snapshot = json.loads(dependencies["a5b_snapshot"].read_text(encoding="utf-8"))
    history = json.loads(dependencies["a5b_nominal_history"].read_text(encoding="utf-8"))
    if summary.get("scenario_sha256") != _sha(dependencies["a5b_scenario"]):
        raise StageA6Error("A5B scenario hash is stale")
    if summary.get("model_sha256") != _sha(dependencies["a5b_model"]):
        raise StageA6Error("A5B model hash is stale")
    if snapshot.get("integrity_sha256") != _integrity(snapshot):
        raise StageA6Error("A5B snapshot integrity mismatch")
    if snapshot.get("status") != "READY_FOR_I2_SNAPSHOT" or snapshot.get("hardware_predictive") is not False:
        raise StageA6Error("A5B snapshot boundary is invalid")
    try:
        first_stored_contact = next(row for row in history if row["left"]["state"] == "RECEIVER_CONTACT")
        stored_normal_speed = float(first_stored_contact["left"]["velocity_m_per_s"][2])
    except (StopIteration, KeyError, IndexError, TypeError, ValueError) as exc:
        raise StageA6Error("A5B nominal history lacks a valid first stored contact state") from exc
    if abs(stored_normal_speed - float(raw["imported_nominal_contact"]["normal_approach_speed_m_per_s"])) > 1e-12:
        raise StageA6Error("imported nominal normal speed is not field-exact with A5B history")

    target = raw["candidate_target"]
    positive_target = (
        "projectile_head_radius_m", "throat_half_width_m", "throat_half_height_m",
        "maximum_axis_misalignment_deg", "maximum_incidence_deg",
        "minimum_normal_approach_speed_m_per_s", "maximum_normal_approach_speed_m_per_s",
        "marginal_clearance_m", "marginal_angle_margin_deg", "marginal_speed_margin_m_per_s",
        "pocket_depth_m", "contact_hertz_coefficient_n_per_m_3_over_2",
        "impact_force_screen_n", "maximum_total_penetration_m",
    )
    for key in positive_target:
        _finite_positive(target[key], f"candidate_target.{key}")
    _finite_positive(target["contact_damping_n_s_per_m_5_over_2"], "contact damping", allow_zero=True)
    if target["throat_half_width_m"] <= target["projectile_head_radius_m"] or target["throat_half_height_m"] <= target["projectile_head_radius_m"]:
        raise StageA6Error("candidate throat cannot admit the projectile head")
    if target["minimum_normal_approach_speed_m_per_s"] >= target["maximum_normal_approach_speed_m_per_s"]:
        raise StageA6Error("target speed window is reversed")
    if not raw["wall_layers"]:
        raise StageA6Error("at least one wall layer is required")
    names: set[str] = set()
    for row in raw["wall_layers"]:
        if not row.get("name") or row["name"] in names:
            raise StageA6Error("wall layer names must be unique and nonempty")
        names.add(row["name"])
        for key in ("hertz_coefficient_n_per_m_3_over_2", "energy_screen_j", "maximum_deflection_m"):
            _finite_positive(row[key], f"wall layer {row['name']}.{key}")
    keeper = raw["keeper_and_retention"]
    for key in (
        "close_delay_s", "actuation_response_s", "capture_grace_after_separation_s",
        "stiffness_n_per_m", "capacity_n", "development_pull_load_n",
        "required_development_capacity_factor", "demand_scale_from_a5b",
        "retention_dynamic_factor", "reference_cycles", "maximum_proof_deflection_m",
    ):
        _finite_positive(keeper[key], f"keeper.{key}", allow_zero=key == "capture_grace_after_separation_s")
    loss = float(keeper["capacity_loss_at_reference_cycles_fraction"])
    if not math.isfinite(loss) or not 0.0 <= loss < 1.0:
        raise StageA6Error("keeper cycle capacity loss must be in [0,1)")
    solver = raw["solver"]
    for key in ("contact_time_step_s", "contact_refined_time_step_s", "maximum_contact_duration_s"):
        _finite_positive(solver[key], f"solver.{key}")
    if solver["contact_refined_time_step_s"] >= solver["contact_time_step_s"]:
        raise StageA6Error("refined contact step must be smaller")
    campaign = raw["uncertainty_campaign"]
    if int(campaign["halton_samples"]) < 128:
        raise StageA6Error("uncertainty campaign is too small")
    for name, values in campaign.items():
        if name.startswith("grid_") and (not values or not all(math.isfinite(float(v)) for v in values)):
            raise StageA6Error(f"invalid uncertainty grid {name}")
    for name, bounds in campaign["halton_bounds"].items():
        if len(bounds) != 2 or not all(math.isfinite(float(v)) for v in bounds) or bounds[0] >= bounds[1]:
            raise StageA6Error(f"invalid Halton bounds {name}")
    return Scenario(source, root, raw, dependencies, summary, snapshot, history)


def effective_hertz_coefficient(coefficients: list[float]) -> float:
    """Series reduction for F=k*delta^(3/2), summing component deflections."""
    if not coefficients or any(not math.isfinite(k) or k <= 0.0 for k in coefficients):
        raise StageA6Error("Hertz coefficients must be finite and positive")
    compliance = sum(k ** (-2.0 / 3.0) for k in coefficients)
    return compliance ** (-1.5)


def geometry_screen(target: dict[str, Any], *, lateral_m: float, vertical_m: float,
                    alignment_deg: float, incidence_deg: float, speed_m_per_s: float,
                    maximum_speed_override: bool = False) -> dict[str, Any]:
    values = (lateral_m, vertical_m, alignment_deg, incidence_deg, speed_m_per_s)
    if not all(math.isfinite(float(v)) for v in values) or speed_m_per_s < 0.0:
        raise StageA6Error("contact geometry values must be finite and speed nonnegative")
    radius = float(target["projectile_head_radius_m"])
    lateral_clearance = float(target["throat_half_width_m"]) - radius - abs(lateral_m)
    vertical_clearance = float(target["throat_half_height_m"]) - radius - abs(vertical_m)
    alignment_margin = float(target["maximum_axis_misalignment_deg"]) - abs(alignment_deg)
    incidence_margin = float(target["maximum_incidence_deg"]) - abs(incidence_deg)
    low_speed_margin = speed_m_per_s - float(target["minimum_normal_approach_speed_m_per_s"])
    high_speed_margin = float(target["maximum_normal_approach_speed_m_per_s"]) - speed_m_per_s
    geometric = min(lateral_clearance, vertical_clearance, alignment_margin, incidence_margin) >= 0.0
    speed_ok = low_speed_margin >= 0.0 and (high_speed_margin >= 0.0 or maximum_speed_override)
    eligible = geometric and speed_ok
    marginal = eligible and (
        min(lateral_clearance, vertical_clearance) <= float(target["marginal_clearance_m"])
        or min(alignment_margin, incidence_margin) <= float(target["marginal_angle_margin_deg"])
        or min(low_speed_margin, high_speed_margin) <= float(target["marginal_speed_margin_m_per_s"])
    )
    return {
        "eligible": eligible, "geometric_fit": geometric, "speed_ok": speed_ok, "marginal": marginal,
        "lateral_clearance_m": lateral_clearance, "vertical_clearance_m": vertical_clearance,
        "alignment_margin_deg": alignment_margin, "incidence_margin_deg": incidence_margin,
        "low_speed_margin_m_per_s": low_speed_margin, "high_speed_margin_m_per_s": high_speed_margin,
    }


def _contact_force(delta: float, velocity: float, k: float, damping: float) -> tuple[float, float, float]:
    if delta <= 0.0:
        return 0.0, 0.0, 0.0
    elastic = k * delta ** 1.5
    # Hunt-Crossley-style penetration-scaled damping.  The elastic and damping
    # terms share delta^(3/2), avoiding an artificial force singularity at
    # first contact while retaining a power loss c*delta^(3/2)*v^2.
    damping_force = damping * delta ** 1.5 * velocity
    total = max(0.0, elastic + damping_force)
    return total, elastic, damping_force if total > 0.0 else 0.0


def simulate_contact(*, mass_kg: float, approach_speed_m_per_s: float,
                     hertz_coefficient: float, damping: float, dt_s: float,
                     maximum_duration_s: float) -> dict[str, Any]:
    for value, name in ((mass_kg, "mass"), (approach_speed_m_per_s, "speed"),
                        (hertz_coefficient, "Hertz coefficient"), (dt_s, "time step"),
                        (maximum_duration_s, "duration")):
        _finite_positive(value, name)
    _finite_positive(damping, "damping", allow_zero=True)

    # y = penetration, penetration velocity, dissipated energy, normal impulse.
    y = [0.0, approach_speed_m_per_s, 0.0, 0.0]
    time = 0.0
    peak_force = 0.0
    peak_penetration = 0.0
    peak_elastic_energy = 0.0
    history: list[dict[str, float]] = []
    steps = int(math.ceil(maximum_duration_s / dt_s))

    def derivative(state: list[float]) -> list[float]:
        delta, velocity = state[0], state[1]
        force, _, damping_force = _contact_force(delta, velocity, hertz_coefficient, damping)
        dissipation_rate = max(0.0, damping_force * velocity)
        return [velocity, -force / mass_kg, dissipation_rate, force]

    def add(a: list[float], b: list[float], scale: float) -> list[float]:
        return [a[i] + scale * b[i] for i in range(4)]

    stride = max(1, steps // 500)
    separated = False
    for step in range(steps):
        k1 = derivative(y)
        k2 = derivative(add(y, k1, 0.5 * dt_s))
        k3 = derivative(add(y, k2, 0.5 * dt_s))
        k4 = derivative(add(y, k3, dt_s))
        y = [y[i] + dt_s * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]) / 6.0 for i in range(4)]
        time += dt_s
        force, _, _ = _contact_force(y[0], y[1], hertz_coefficient, damping)
        peak_force = max(peak_force, force)
        peak_penetration = max(peak_penetration, y[0])
        peak_elastic_energy = max(peak_elastic_energy, hertz_coefficient * max(0.0, y[0]) ** 2.5 / 2.5)
        if step % stride == 0:
            history.append({"time_s": time, "penetration_m": max(0.0, y[0]), "velocity_m_per_s": y[1], "force_n": force, "dissipated_energy_j": y[2]})
        if time > 2.0 * dt_s and y[0] <= 0.0 and y[1] < 0.0:
            y[0] = 0.0
            separated = True
            break
    if not separated:
        raise StageA6Error("contact did not separate within maximum duration")
    history.append({"time_s": time, "penetration_m": 0.0, "velocity_m_per_s": y[1], "force_n": 0.0, "dissipated_energy_j": y[2]})
    initial_ke = 0.5 * mass_kg * approach_speed_m_per_s ** 2
    final_ke = 0.5 * mass_kg * y[1] ** 2
    energy_residual = initial_ke - final_ke - y[2]
    momentum_residual = y[3] - mass_kg * (approach_speed_m_per_s - y[1])
    return {
        "time_step_s": dt_s, "steps": step + 1, "contact_duration_s": time,
        "peak_force_n": peak_force, "peak_penetration_m": peak_penetration,
        "peak_elastic_energy_j": peak_elastic_energy,
        "initial_kinetic_energy_j": initial_ke, "final_rebound_energy_j": final_ke,
        "dissipated_energy_j": y[2], "normal_impulse_n_s": y[3],
        "separation_velocity_m_per_s": y[1], "coefficient_of_restitution": max(0.0, -y[1] / approach_speed_m_per_s),
        "energy_residual_j": energy_residual,
        "energy_relative_residual": abs(energy_residual) / initial_ke,
        "momentum_residual_n_s": momentum_residual,
        "momentum_relative_residual": abs(momentum_residual) / max(abs(y[3]), 1e-12),
        "history": history,
    }


def layer_response(force_n: float, target_coefficient: float, layers: list[dict[str, Any]], scale: float = 1.0) -> dict[str, Any]:
    _finite_positive(force_n, "layer force", allow_zero=True)
    _finite_positive(scale, "wall stiffness scale")
    rows: list[dict[str, Any]] = []
    components = [{"name": "target_contact", "hertz_coefficient_n_per_m_3_over_2": target_coefficient, "energy_screen_j": math.inf, "maximum_deflection_m": math.inf}]
    components += [dict(row, hertz_coefficient_n_per_m_3_over_2=float(row["hertz_coefficient_n_per_m_3_over_2"]) * scale) for row in layers]
    for row in components:
        k = float(row["hertz_coefficient_n_per_m_3_over_2"])
        delta = (force_n / k) ** (2.0 / 3.0) if force_n > 0.0 else 0.0
        energy = k * delta ** 2.5 / 2.5
        energy_screen = float(row["energy_screen_j"])
        deflection_screen = float(row["maximum_deflection_m"])
        rows.append({
            "name": row["name"], "coefficient": k, "deflection_m": delta, "elastic_energy_j": energy,
            "energy_screen_j": energy_screen, "maximum_deflection_m": deflection_screen,
            "energy_utilization": energy / energy_screen if math.isfinite(energy_screen) else 0.0,
            "deflection_utilization": delta / deflection_screen if math.isfinite(deflection_screen) else 0.0,
            "screen_passed": (not math.isfinite(energy_screen) or energy <= energy_screen) and (not math.isfinite(deflection_screen) or delta <= deflection_screen),
        })
    total_deflection = sum(row["deflection_m"] for row in rows)
    effective = effective_hertz_coefficient([row["coefficient"] for row in rows])
    identity_force = effective * total_deflection ** 1.5 if total_deflection > 0.0 else 0.0
    return {
        "components": rows, "total_deflection_m": total_deflection,
        "effective_hertz_coefficient": effective,
        "force_identity_residual_n": identity_force - force_n,
        "all_layer_screens_passed": all(row["screen_passed"] for row in rows),
    }


def degraded_keeper_capacity(keeper: dict[str, Any], cycles: int, capacity_override: float | None = None) -> float:
    if cycles < 0:
        raise StageA6Error("keeper cycles cannot be negative")
    capacity = float(keeper["capacity_n"] if capacity_override is None else capacity_override)
    _finite_positive(capacity, "keeper capacity")
    reference = float(keeper["reference_cycles"])
    loss = float(keeper["capacity_loss_at_reference_cycles_fraction"]) * math.sqrt(cycles / reference)
    return capacity * max(0.0, 1.0 - loss)


def _case_inputs(s: Scenario, overrides: dict[str, Any]) -> dict[str, Any]:
    base = {
        "lateral_offset_m": float(s.imported["lateral_offset_m"]),
        "vertical_offset_m": float(s.imported["vertical_offset_m"]),
        "axis_misalignment_deg": float(s.imported["axis_misalignment_deg"]),
        "incidence_deg": float(s.imported["incidence_deg"]),
        "normal_approach_speed_m_per_s": float(s.imported["normal_approach_speed_m_per_s"]),
        "keeper_close_delay_s": float(s.keeper["close_delay_s"]),
        "keeper_capacity_n": float(s.keeper["capacity_n"]),
        "wall_stiffness_scale": 1.0,
        "maximum_speed_override": False,
    }
    base.update(overrides)
    return base


def evaluate_case(s: Scenario, name: str, overrides: dict[str, Any], *, dt_s: float | None = None) -> dict[str, Any]:
    inputs = _case_inputs(s, overrides)
    geometry = geometry_screen(
        s.target, lateral_m=float(inputs["lateral_offset_m"]), vertical_m=float(inputs["vertical_offset_m"]),
        alignment_deg=float(inputs["axis_misalignment_deg"]), incidence_deg=float(inputs["incidence_deg"]),
        speed_m_per_s=float(inputs["normal_approach_speed_m_per_s"]), maximum_speed_override=bool(inputs["maximum_speed_override"]),
    )
    wall_scale = _finite_positive(inputs["wall_stiffness_scale"], "wall stiffness scale")
    coefficients = [float(s.target["contact_hertz_coefficient_n_per_m_3_over_2"])] + [float(row["hertz_coefficient_n_per_m_3_over_2"]) * wall_scale for row in s.raw["wall_layers"]]
    effective = effective_hertz_coefficient(coefficients)
    contact = simulate_contact(
        mass_kg=float(s.imported["projectile_mass_kg"]),
        approach_speed_m_per_s=float(inputs["normal_approach_speed_m_per_s"]),
        hertz_coefficient=effective,
        damping=float(s.target["contact_damping_n_s_per_m_5_over_2"]),
        dt_s=float(s.solver["contact_time_step_s"] if dt_s is None else dt_s),
        maximum_duration_s=float(s.solver["maximum_contact_duration_s"]),
    )
    layers = layer_response(contact["peak_force_n"], float(s.target["contact_hertz_coefficient_n_per_m_3_over_2"]), s.raw["wall_layers"], wall_scale)
    close_time = float(inputs["keeper_close_delay_s"]) + float(s.keeper["actuation_response_s"])
    keeper_timely = close_time <= contact["contact_duration_s"] + float(s.keeper["capture_grace_after_separation_s"])
    speed_ratio = float(inputs["normal_approach_speed_m_per_s"]) / float(s.imported["normal_approach_speed_m_per_s"])
    keeper_demand = max(float(s.imported["a5b_proof_tension_n"]), float(s.imported["a5b_peak_keeper_n"]) * max(speed_ratio, 0.0) ** 1.2 * float(s.keeper["demand_scale_from_a5b"]))
    capacity = degraded_keeper_capacity(s.keeper, int(s.keeper["reference_cycles"]), float(inputs["keeper_capacity_n"]))
    retention_required = keeper_demand * float(s.keeper["retention_dynamic_factor"])
    retention_passed = capacity >= retention_required
    development_factor = capacity / float(s.keeper["development_pull_load_n"])
    proof_deflection = float(s.imported["a5b_proof_tension_n"]) / float(s.keeper["stiffness_n_per_m"])
    impact_screen = contact["peak_force_n"] <= float(s.target["impact_force_screen_n"])
    penetration_screen = contact["peak_penetration_m"] <= float(s.target["maximum_total_penetration_m"])
    material_screen = layers["all_layer_screens_passed"] and impact_screen and penetration_screen
    if not geometry["eligible"]:
        classification = "GEOMETRY_MISS" if not geometry["geometric_fit"] else "SPEED_WINDOW_MISS"
    elif not material_screen:
        classification = "DAMAGE_SCREEN"
    elif not keeper_timely:
        classification = "BOUNCE_NO_CAPTURE"
    elif not retention_passed:
        classification = "PULLOUT"
    elif geometry["marginal"]:
        classification = "MARGINAL_RETAINED"
    else:
        classification = "CAPTURED_RETAINED"
    retained = classification in ("CAPTURED_RETAINED", "MARGINAL_RETAINED")
    return {
        "case": name, "inputs": inputs, "geometry": geometry, "contact": contact,
        "wall_layers": layers,
        "keeper": {
            "close_time_s": close_time, "timely": keeper_timely, "demand_n": keeper_demand,
            "retention_required_n": retention_required, "degraded_capacity_at_reference_cycles_n": capacity,
            "retention_passed": retention_passed, "development_capacity_factor": development_factor,
            "proof_deflection_m": proof_deflection,
        },
        "impact_force_screen_passed": impact_screen,
        "penetration_screen_passed": penetration_screen,
        "material_screen_passed": material_screen,
        "classification": classification, "retained": retained,
    }


def _radical_inverse(index: int, base: int) -> float:
    value = 0.0
    factor = 1.0 / base
    while index:
        index, digit = divmod(index, base)
        value += digit * factor
        factor /= base
    return value


def _scaled_halton(index: int, base: int, bounds: list[float]) -> float:
    u = _radical_inverse(index, base)
    return float(bounds[0]) + u * (float(bounds[1]) - float(bounds[0]))


def _fast_classification(s: Scenario, nominal_contact: dict[str, Any], inputs: dict[str, float]) -> str:
    geometry = geometry_screen(
        s.target, lateral_m=inputs["lateral_offset_m"], vertical_m=inputs["vertical_offset_m"],
        alignment_deg=inputs["axis_misalignment_deg"], incidence_deg=inputs["incidence_deg"],
        speed_m_per_s=inputs["normal_speed_m_per_s"],
    )
    if not geometry["eligible"]:
        return "GEOMETRY_MISS" if not geometry["geometric_fit"] else "SPEED_WINDOW_MISS"
    ratio = inputs["normal_speed_m_per_s"] / float(s.imported["normal_approach_speed_m_per_s"])
    peak_force = nominal_contact["peak_force_n"] * ratio ** 1.2
    duration = nominal_contact["contact_duration_s"] * ratio ** -0.2
    if peak_force > float(s.target["impact_force_screen_n"]):
        return "DAMAGE_SCREEN"
    close_time = float(s.keeper["actuation_response_s"]) + float(s.keeper["close_delay_s"]) * inputs["keeper_delay_scale"]
    if close_time > duration + float(s.keeper["capture_grace_after_separation_s"]):
        return "BOUNCE_NO_CAPTURE"
    return "MARGINAL_RETAINED" if geometry["marginal"] else "CAPTURED_RETAINED"


def uncertainty_campaign(s: Scenario, nominal_contact: dict[str, Any]) -> dict[str, Any]:
    campaign = s.raw["uncertainty_campaign"]
    grid_counts: dict[str, int] = {}
    grid_total = 0
    for lateral in campaign["grid_lateral_offsets_m"]:
        for vertical in campaign["grid_vertical_offsets_m"]:
            for alignment in campaign["grid_axis_misalignments_deg"]:
                for speed in campaign["grid_speeds_m_per_s"]:
                    label = _fast_classification(s, nominal_contact, {
                        "lateral_offset_m": float(lateral), "vertical_offset_m": float(vertical),
                        "axis_misalignment_deg": float(alignment), "incidence_deg": float(s.imported["incidence_deg"]),
                        "normal_speed_m_per_s": float(speed), "keeper_delay_scale": 1.0,
                    })
                    grid_counts[label] = grid_counts.get(label, 0) + 1
                    grid_total += 1
    bounds = campaign["halton_bounds"]
    names = ("lateral_offset_m", "vertical_offset_m", "axis_misalignment_deg", "incidence_deg", "normal_speed_m_per_s", "keeper_delay_scale")
    bases = (2, 3, 5, 7, 11, 13)
    halton_counts: dict[str, int] = {}
    samples: list[dict[str, Any]] = []
    for index in range(1, int(campaign["halton_samples"]) + 1):
        inputs = {name: _scaled_halton(index, base, bounds[name]) for name, base in zip(names, bases)}
        label = _fast_classification(s, nominal_contact, inputs)
        halton_counts[label] = halton_counts.get(label, 0) + 1
        if index <= 100 or index % 64 == 0:
            samples.append({"index": index, **inputs, "classification": label})
    successes = halton_counts.get("CAPTURED_RETAINED", 0) + halton_counts.get("MARGINAL_RETAINED", 0)
    return {
        "grid_total": grid_total, "grid_counts": grid_counts,
        "halton_total": int(campaign["halton_samples"]), "halton_counts": halton_counts,
        "halton_retained_fraction": successes / int(campaign["halton_samples"]),
        "stored_halton_samples": samples,
    }


def analyze(s: Scenario) -> tuple[dict[str, Any], dict[str, bool]]:
    nominal = evaluate_case(s, "nominal_a5b_geometry", {})
    refined = evaluate_case(s, "nominal_a5b_geometry_refined", {}, dt_s=float(s.solver["contact_refined_time_step_s"]))
    cases = {name: evaluate_case(s, name, overrides) for name, overrides in s.raw["cases"].items()}
    zero_damping = simulate_contact(
        mass_kg=float(s.imported["projectile_mass_kg"]), approach_speed_m_per_s=float(s.imported["normal_approach_speed_m_per_s"]),
        hertz_coefficient=nominal["wall_layers"]["effective_hertz_coefficient"], damping=0.0,
        dt_s=float(s.solver["contact_refined_time_step_s"]), maximum_duration_s=float(s.solver["maximum_contact_duration_s"]),
    )
    speed_rows = []
    for speed in (6.0, 8.0, 10.0, float(s.imported["normal_approach_speed_m_per_s"]), 12.0, 14.0, 16.0):
        detailed = simulate_contact(
            mass_kg=float(s.imported["projectile_mass_kg"]), approach_speed_m_per_s=speed,
            hertz_coefficient=nominal["wall_layers"]["effective_hertz_coefficient"],
            damping=float(s.target["contact_damping_n_s_per_m_5_over_2"]),
            dt_s=float(s.solver["contact_time_step_s"]), maximum_duration_s=float(s.solver["maximum_contact_duration_s"]),
        )
        ratio = speed / float(s.imported["normal_approach_speed_m_per_s"])
        estimated_force = nominal["contact"]["peak_force_n"] * ratio ** 1.2
        estimated_time = nominal["contact"]["contact_duration_s"] * ratio ** -0.2
        speed_rows.append({
            "speed_m_per_s": speed, "detailed_peak_force_n": detailed["peak_force_n"],
            "estimated_peak_force_n": estimated_force,
            "peak_force_relative_error": abs(estimated_force / detailed["peak_force_n"] - 1.0),
            "detailed_contact_duration_s": detailed["contact_duration_s"], "estimated_contact_duration_s": estimated_time,
            "contact_time_relative_error": abs(estimated_time / detailed["contact_duration_s"] - 1.0),
        })
    material: dict[str, Any] = {}
    for target_scale in (0.8, 1.0, 1.2):
        for wall_scale in (0.8, 1.0, 1.2):
            for damping_scale in (0.5, 1.0, 1.5):
                coefficients = [float(s.target["contact_hertz_coefficient_n_per_m_3_over_2"]) * target_scale] + [float(row["hertz_coefficient_n_per_m_3_over_2"]) * wall_scale for row in s.raw["wall_layers"]]
                result = simulate_contact(
                    mass_kg=float(s.imported["projectile_mass_kg"]), approach_speed_m_per_s=float(s.imported["normal_approach_speed_m_per_s"]),
                    hertz_coefficient=effective_hertz_coefficient(coefficients),
                    damping=float(s.target["contact_damping_n_s_per_m_5_over_2"]) * damping_scale,
                    dt_s=float(s.solver["contact_time_step_s"]), maximum_duration_s=float(s.solver["maximum_contact_duration_s"]),
                )
                material[f"target_{target_scale:.1f}_wall_{wall_scale:.1f}_damping_{damping_scale:.1f}"] = {
                    "target_scale": target_scale, "wall_scale": wall_scale, "damping_scale": damping_scale,
                    "effective_hertz_coefficient": effective_hertz_coefficient(coefficients),
                    "peak_force_n": result["peak_force_n"], "peak_penetration_m": result["peak_penetration_m"],
                    "restitution": result["coefficient_of_restitution"], "energy_relative_residual": result["energy_relative_residual"],
                }
    uncertainty = uncertainty_campaign(s, nominal["contact"])
    imported_case = s.a5b_summary["cases"]["nominal_supported_dual"]
    inherited_exact = all(abs(float(s.imported[key]) - float(imported_case["left_contact_geometry"][mapped])) <= 1e-12 for key, mapped in (
        ("lateral_offset_m", "lateral_m"), ("vertical_offset_m", "vertical_m"),
        ("axis_misalignment_deg", "alignment_deg"), ("incidence_deg", "incidence_deg"),
    ))
    peak_change = abs(refined["contact"]["peak_force_n"] / nominal["contact"]["peak_force_n"] - 1.0)
    penetration_change = abs(refined["contact"]["peak_penetration_m"] / nominal["contact"]["peak_penetration_m"] - 1.0)
    mirror_error = max(
        abs(cases["left_mirror_nominal"]["contact"][key] - nominal["contact"][key])
        for key in ("peak_force_n", "peak_penetration_m", "contact_duration_s", "coefficient_of_restitution")
    )
    audit = {
        "boundary": {
            "simulation_only": True, "hardware_predictive": False, "motion_authorized": False,
            "support_release_authorized": False, "continuous_timeline_advanced": False,
        },
        "dependency": {"a5b_imported_geometry_field_exact": inherited_exact, "a5b_snapshot_status": s.a5b_snapshot["status"]},
        "nominal": nominal, "refined_nominal": refined, "zero_damping_elastic_reference": zero_damping,
        "time_refinement": {"peak_force_change_fraction": peak_change, "penetration_change_fraction": penetration_change},
        "speed_reduction_benchmark": speed_rows, "cases": cases,
        "material_sensitivity": material, "uncertainty": uncertainty,
        "mirror_scalar_error": mirror_error,
    }
    g = s.gates
    maximum_force_error = max(row["peak_force_relative_error"] for row in speed_rows)
    maximum_time_error = max(row["contact_time_relative_error"] for row in speed_rows)
    classifications = set(uncertainty["grid_counts"]) | set(uncertainty["halton_counts"])
    nominal_keeper = nominal["keeper"]
    acceptance = {
        "a5b_dependency_hashes_integrity_and_boundary_are_fresh": inherited_exact and s.a5b_snapshot["status"] == "READY_FOR_I2_SNAPSHOT",
        "stage_a6_remains_simulation_only_without_advancing_or_releasing_support": all(value is False for value in (s.raw["hardware_predictive"], s.raw["motion_authorized"], s.raw["support_release_authorized"])) and not audit["boundary"]["continuous_timeline_advanced"],
        "series_hertz_layer_force_identity_closes": abs(nominal["wall_layers"]["force_identity_residual_n"]) <= 1e-8,
        "elastic_zero_damping_reference_returns_energy": zero_damping["energy_relative_residual"] <= g["maximum_contact_energy_relative_residual"] and abs(zero_damping["coefficient_of_restitution"] - 1.0) <= 5e-4,
        "nominal_contact_energy_and_momentum_ledgers_close": nominal["contact"]["energy_relative_residual"] <= g["maximum_contact_energy_relative_residual"] and nominal["contact"]["momentum_relative_residual"] <= g["maximum_contact_momentum_relative_residual"],
        "contact_timestep_refinement_is_bounded": peak_change <= g["maximum_refined_peak_force_change_fraction"] and penetration_change <= g["maximum_refined_penetration_change_fraction"],
        "hertz_speed_scaling_reduction_is_bounded_against_detailed_sweep": maximum_force_error <= g["maximum_reduced_speed_sweep_peak_force_error_fraction"] and maximum_time_error <= g["maximum_reduced_speed_sweep_contact_time_error_fraction"],
        "nominal_a5b_geometry_is_captured_retained_and_screened": nominal["classification"] == "CAPTURED_RETAINED" and nominal["material_screen_passed"],
        "geometry_speed_and_marginal_boundaries_are_explicit": cases["outside_right_lip"]["classification"] == "GEOMETRY_MISS" and cases["alignment_outside_gate"]["classification"] == "GEOMETRY_MISS" and cases["incidence_outside_gate"]["classification"] == "GEOMETRY_MISS" and cases["below_speed_gate"]["classification"] == "SPEED_WINDOW_MISS" and cases["above_speed_gate"]["classification"] == "SPEED_WINDOW_MISS" and cases["near_left_lip_marginal"]["classification"] == "MARGINAL_RETAINED",
        "late_keeper_produces_bounce_not_false_capture": cases["slow_keeper_bounce"]["classification"] == "BOUNCE_NO_CAPTURE",
        "weak_keeper_produces_pullout_not_false_retention": cases["weak_keeper_pullout"]["classification"] == "PULLOUT",
        "high_energy_and_soft_wall_damage_screens_trip": cases["high_energy_damage_screen"]["classification"] == "DAMAGE_SCREEN" and cases["soft_wall_damage_screen"]["classification"] == "DAMAGE_SCREEN",
        "stiff_wall_response_increases_peak_force": cases["stiff_wall_peak_force"]["contact"]["peak_force_n"] > nominal["contact"]["peak_force_n"],
        "keeper_cycle_degradation_and_development_factor_are_explicit": degraded_keeper_capacity(s.keeper, 0) > degraded_keeper_capacity(s.keeper, int(s.keeper["reference_cycles"])) and nominal_keeper["development_capacity_factor"] >= float(s.keeper["required_development_capacity_factor"]),
        "operational_proof_deflection_is_bounded_without_structural_proof_claim": nominal_keeper["proof_deflection_m"] <= float(s.keeper["maximum_proof_deflection_m"]),
        "grid_and_halton_campaigns_expose_multiple_failure_regions": len(classifications) >= int(g["minimum_uncertainty_classification_count"]) and uncertainty["halton_counts"].get("CAPTURED_RETAINED", 0) + uncertainty["halton_counts"].get("MARGINAL_RETAINED", 0) >= int(g["minimum_successful_uncertainty_samples"]),
        "all_27_material_rate_sensitivities_are_finite": len(material) == int(g["required_material_sensitivity_cases"]) and all(all(math.isfinite(float(row[key])) for key in ("effective_hertz_coefficient", "peak_force_n", "peak_penetration_m", "restitution", "energy_relative_residual")) for row in material.values()),
        "left_right_mirror_preserves_all_scalar_contact_results": mirror_error <= g["maximum_mirror_scalar_error"],
        "damage_outputs_remain_provisional_proxies_not_structural_validation": "mesh_resolved_stress_fracture_delamination_or_fastener_failure" in s.not_modeled and not s.raw["hardware_predictive"],
    }
    return audit, acceptance


def compact_audit(audit: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(audit)
    result["nominal"]["contact"].pop("history", None)
    result["refined_nominal"]["contact"].pop("history", None)
    result["zero_damping_elastic_reference"].pop("history", None)
    for row in result["cases"].values():
        row["contact"].pop("history", None)
    return result


def seal_checkpoint(s: Scenario, audit: dict[str, Any], acceptance: dict[str, bool]) -> dict[str, Any] | None:
    if not acceptance or not all(acceptance.values()):
        return None
    document = {
        "schema_version": 1,
        "status": "STAGE_A6_DETAILED_ATTACHMENT_UNCERTAINTY_PASSED",
        "acceptance_evaluated": True,
        "hardware_predictive": False, "motion_authorized": False, "support_release_authorized": False,
        "continuous_timeline_advanced": False,
        "provenance": {
            "scenario_sha256": _sha(s.source_path), "model_sha256": _sha(Path(__file__).resolve()),
            "a5b_scenario_sha256": _sha(s.dependency_paths["a5b_scenario"]),
            "a5b_model_sha256": _sha(s.dependency_paths["a5b_model"]),
            "a5b_summary_sha256": _sha(s.dependency_paths["a5b_summary"]),
            "a5b_snapshot_sha256": _sha(s.dependency_paths["a5b_snapshot"]),
            "a5b_nominal_history_sha256": _sha(s.dependency_paths["a5b_nominal_history"]),
            "a5b_snapshot_integrity_sha256": s.a5b_snapshot["integrity_sha256"],
        },
        "boundary_summary": {
            "nominal_classification": audit["nominal"]["classification"],
            "nominal_peak_force_n": audit["nominal"]["contact"]["peak_force_n"],
            "nominal_peak_penetration_m": audit["nominal"]["contact"]["peak_penetration_m"],
            "nominal_contact_duration_s": audit["nominal"]["contact"]["contact_duration_s"],
            "nominal_keeper_development_capacity_factor": audit["nominal"]["keeper"]["development_capacity_factor"],
            "halton_retained_fraction": audit["uncertainty"]["halton_retained_fraction"],
        },
        "acceptance": dict(acceptance), "not_modeled": list(s.not_modeled),
    }
    document["integrity_sha256"] = _integrity(document)
    return document


__all__ = [
    "StageA6Error", "Scenario", "load_scenario", "effective_hertz_coefficient",
    "geometry_screen", "simulate_contact", "layer_response", "degraded_keeper_capacity",
    "evaluate_case", "uncertainty_campaign", "analyze", "compact_audit", "seal_checkpoint", "_integrity",
]
