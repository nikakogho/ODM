"""Stage 11B sensing, fault injection, and supervisory-state campaign.

This is deliberately a replay-layer model.  It evaluates sensor and supervisory
logic against the sealed Stage 10B motion history; response commands are not fed
back into the mechanical integrator.  Consequently, brake feedback is a logic
observation, not proof of physical stopping performance.
"""

from __future__ import annotations

from bisect import bisect_right
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from . import stage11a_environment_structure_contacts as stage11a

INJECTIONS = frozenset({
    "none", "remote_timeout", "remote_timeout_with_brake_failure", "left_encoder_dropout",
    "both_tension_dropout", "left_tension_bias", "tension_sensor_saturation", "common_power_loss",
    "supply_brownout", "controller_watchdog_freeze", "left_axis_heartbeat_loss", "sensor_latency",
    "timestamp_jitter_excursion", "command_counter_replay", "cable_snag_overload", "left_cable_cut",
    "slack_pickup_rate_spike", "motor_stuck_on", "keeper_retention_loss", "limiter_failure_overload",
    "capstan_slip", "storage_jam", "regen_reject_full_pack", "motor_overtemperature",
    "battery_overtemperature", "unexpected_ground_contact", "obstacle_intrusion",
    "excessive_crosswind_displacement", "marginal_attachment_quality",
})


class Stage11BError(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _integrity(document: dict[str, Any]) -> str:
    unsigned = deepcopy(document)
    unsigned.pop("integrity_sha256", None)
    encoded = json.dumps(unsigned, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def _resolve(root: Path, value: str) -> Path:
    path = Path(value)
    return path.resolve() if path.is_absolute() else (root / path).resolve()


def _finite_positive(value: Any, name: str, *, allow_zero: bool = False) -> float:
    result = float(value)
    if not math.isfinite(result) or (result < 0 if allow_zero else result <= 0):
        raise Stage11BError(f"{name} must be finite and {'nonnegative' if allow_zero else 'positive'}")
    return result


@dataclass(frozen=True)
class Scenario:
    source_path: Path
    root: Path
    raw: dict[str, Any]
    dependency_paths: dict[str, Path]
    stage11a_checkpoint: dict[str, Any]
    stage10b_checkpoint: dict[str, Any]
    stage_a6_checkpoint: dict[str, Any]
    motion_history: list[dict[str, Any]]

    @property
    def supervision(self) -> dict[str, Any]:
        return self.raw["supervision"]

    @property
    def cases(self) -> dict[str, Any]:
        return self.raw["cases"]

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
    if raw.get("schema_version") != 1:
        raise Stage11BError("Stage 11B requires schema version 1")
    if any(raw.get(key) is not False for key in ("hardware_predictive", "motion_authorized", "support_release_authorized")):
        raise Stage11BError("Stage 11B must remain nonpredictive and non-authorizing")
    paths = {name: _resolve(root, value) for name, value in raw["dependencies"].items()}
    for name, dependency in paths.items():
        if not dependency.is_file():
            raise Stage11BError(f"missing dependency {name}: {dependency}")
    eleven = json.loads(paths["stage11a_checkpoint"].read_text(encoding="utf-8"))
    ten = json.loads(paths["stage10b_checkpoint"].read_text(encoding="utf-8"))
    a6 = json.loads(paths["stage_a6_checkpoint"].read_text(encoding="utf-8"))
    expected = (
        (eleven, "STAGE_11A_ENVIRONMENT_STRUCTURE_CONTACTS_PASSED", "Stage 11A"),
        (ten, "STAGE_10B_GUIDES_TERMINATIONS_CAPSTAN_STORAGE_PASSED", "Stage 10B"),
        (a6, "STAGE_A6_DETAILED_ATTACHMENT_UNCERTAINTY_PASSED", "Stage A6"),
    )
    for checkpoint, status, label in expected:
        if checkpoint.get("integrity_sha256") != _integrity(checkpoint) or checkpoint.get("status") != status:
            raise Stage11BError(f"{label} checkpoint is stale, tampered, or failed")
    if eleven["provenance"]["scenario_sha256"] != _sha(paths["stage11a_scenario"]):
        raise Stage11BError("Stage 11A scenario provenance mismatch")
    if eleven["provenance"]["model_sha256"] != _sha(paths["stage11a_model"]):
        raise Stage11BError("Stage 11A model provenance mismatch")
    upstream = stage11a.load_scenario(paths["stage11a_scenario"])
    for name, dependency in upstream.dependency_paths.items():
        if eleven["provenance"].get(name + "_sha256") != _sha(dependency):
            raise Stage11BError(f"Stage 11A sealed dependency changed: {name}")
    for name in ("stage10b_checkpoint", "stage10b_motion_history", "stage_a6_checkpoint"):
        if eleven["provenance"].get(name + "_sha256") != _sha(paths[name]):
            raise Stage11BError(f"replay dependency differs from sealed Stage 11A: {name}")
    history = json.loads(paths["stage10b_motion_history"].read_text(encoding="utf-8"))
    if len(history) < 500 or float(history[-1]["rise_m"]) < 0.49:
        raise Stage11BError("Stage 10B motion history is incomplete")
    times = [float(row["elapsed_i2_2c_s"]) for row in history]
    if any(not math.isfinite(value) for value in times):
        raise Stage11BError("Stage 10B motion timestamps must be finite")
    # Stage 10B intentionally stores both the pre-command and post-command
    # state at elapsed time zero.  Keep the latter for interpolation while
    # rejecting every other duplicate or reversal.
    if len(history) >= 2 and times[0] == times[1] == 0.0:
        history = history[1:]
        times = times[1:]
    if any(b <= a for a, b in zip(times, times[1:])):
        raise Stage11BError("normalized Stage 10B motion timestamps must be strictly increasing")
    supervisor = raw["supervision"]
    for key, value in raw["nominal_signal_fixture"].items():
        _finite_positive(value, f"nominal_signal_fixture.{key}")
    for key, value in supervisor.items():
        if isinstance(value, (int, float)):
            _finite_positive(value, f"supervision.{key}", allow_zero=False)
    if supervisor["fault_trigger_time_s"] >= supervisor["duration_s"]:
        raise Stage11BError("fault trigger must occur inside the supervisory replay")
    if supervisor["duration_s"] > times[-1] + 1e-9:
        raise Stage11BError("replay cannot extend beyond measured source history")
    if supervisor["time_step_s"] > min(supervisor["encoder_dropout_debounce_s"], supervisor["tension_dropout_debounce_s"]):
        raise Stage11BError("time step must resolve the shortest debounce")
    if supervisor["duration_s"] - supervisor["fault_trigger_time_s"] < supervisor["maximum_detection_latency_s"] + supervisor["brake_feedback_delay_s"] + 2 * supervisor["time_step_s"]:
        raise Stage11BError("insufficient replay time to classify fault response")
    for name, value in raw["campaigns"].items():
        if isinstance(value, list):
            for entry in value:
                _finite_positive(entry, name, allow_zero=True)
        elif not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise Stage11BError(f"{name} must be a positive integer")
    if supervisor["tension_sensor_saturation_n"] <= supervisor["load_limit_n"]:
        raise Stage11BError("sensor range must resolve the declared overload threshold")
    if int(raw["campaigns"]["nominal_noise_seed_count"]) != int(raw["acceptance_gates"]["required_nominal_noise_seed_count"]):
        raise Stage11BError("nominal noise campaign count differs from gate")
    if int(raw["campaigns"]["halton_detector_samples"]) != int(raw["acceptance_gates"]["required_halton_detector_samples"]):
        raise Stage11BError("Halton campaign count differs from gate")
    if len(raw["cases"]) != int(raw["acceptance_gates"]["required_fault_case_count"]):
        raise Stage11BError("fault case count differs from gate")
    required_case_keys = {"category", "injection", "expected_detector", "expected_terminal", "expected_hazardous"}
    for name, case in raw["cases"].items():
        if set(case) != required_case_keys or not isinstance(case["expected_hazardous"], bool):
            raise Stage11BError(f"invalid case declaration: {name}")
        if case["injection"] not in INJECTIONS:
            raise Stage11BError(f"unknown injection: {case['injection']}")
    return Scenario(source, root, raw, paths, eleven, ten, a6, history)


def gaussian_sequence(count: int, seed: int) -> list[float]:
    """Deterministic LCG plus Box-Muller reference sequence."""
    if not isinstance(count, int) or count <= 0 or not isinstance(seed, int):
        raise Stage11BError("Gaussian sequence count must be positive integer and seed integral")
    state = seed & 0xFFFFFFFF

    def uniform() -> float:
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (state + 0.5) / 4294967296.0

    result: list[float] = []
    while len(result) < count:
        u1, u2 = uniform(), uniform()
        radius = math.sqrt(-2.0 * math.log(u1))
        angle = 2.0 * math.pi * u2
        result.extend((radius * math.cos(angle), radius * math.sin(angle)))
    return result[:count]


def noise_statistics(values: list[float]) -> dict[str, float]:
    if not values or not all(math.isfinite(value) for value in values):
        raise Stage11BError("noise statistics require a nonempty finite sequence")
    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / len(values)
    return {"count": len(values), "mean": mean, "standard_deviation": math.sqrt(variance)}


def exact_low_pass_step(*, initial: float, target: float, time_constant_s: float, time_step_s: float, steps: int) -> dict[str, float]:
    for value, name in ((initial, "initial"), (target, "target")):
        if not math.isfinite(value):
            raise Stage11BError(f"{name} must be finite")
    _finite_positive(time_constant_s, "time constant")
    _finite_positive(time_step_s, "time step")
    if not isinstance(steps, int) or steps <= 0:
        raise Stage11BError("steps must be a positive integer")
    alpha = math.exp(-time_step_s / time_constant_s)
    value = initial
    for _ in range(steps):
        value = target + (value - target) * alpha
    analytic = target + (initial - target) * math.exp(-steps * time_step_s / time_constant_s)
    return {"computed": value, "analytic": analytic, "absolute_error": abs(value - analytic), "alpha": alpha}


def sampled_delay(times: list[float], values: list[float], time_s: float, delay_s: float) -> float:
    """Read a timestamped history with linear interpolation and initial hold."""
    if not times or len(times) != len(values) or any(b <= a for a, b in zip(times, times[1:])):
        raise Stage11BError("delay history must be nonempty with strictly increasing times")
    if not all(math.isfinite(x) for x in [*times, *values, time_s, delay_s]) or delay_s < 0:
        raise Stage11BError("delay history and query must be finite with nonnegative delay")
    target = time_s - delay_s
    upper = bisect_right(times, target)
    if upper == 0:
        return values[0]
    if upper == len(times):
        return values[-1]
    fraction = (target - times[upper - 1]) / (times[upper] - times[upper - 1])
    return values[upper - 1] * (1 - fraction) + values[upper] * fraction


def threshold_crossed(value: float, threshold: float, *, inclusive: bool = True) -> bool:
    if not math.isfinite(value) or not math.isfinite(threshold):
        raise Stage11BError("threshold comparison values must be finite")
    return value >= threshold if inclusive else value > threshold


def _interpolate(history: list[dict[str, Any]], time_s: float) -> dict[str, Any]:
    times = [float(row["elapsed_i2_2c_s"]) for row in history]
    def normalized(row: dict[str, Any]) -> dict[str, Any]:
        return {
            "rise_m": float(row["rise_m"]),
            "left_tension_n": float(row["left_tension_n"]),
            "right_tension_n": float(row["right_tension_n"]),
            "left_retrieval_speed_m_per_s": float(row["left_retrieval_speed_m_per_s"]),
            "right_retrieval_speed_m_per_s": float(row["right_retrieval_speed_m_per_s"]),
            "bus_voltage_v": float(row["bus_voltage_v"]),
            "left_phase_current_a": float(row["left_phase_current_a"]),
            "right_phase_current_a": float(row["right_phase_current_a"]),
            "ground_normal_n": float(row["ground_normal_n"]),
            "battery_soc": float(row["battery_soc"]),
            "left_receiver_seated": bool(row["receiver"]["left"]["seated"]),
            "right_receiver_seated": bool(row["receiver"]["right"]["seated"]),
        }
    if time_s <= times[0]:
        return normalized(history[0])
    if time_s >= times[-1]:
        return normalized(history[-1])
    upper = bisect_right(times, time_s)
    a, b = history[upper - 1], history[upper]
    fraction = (time_s - times[upper - 1]) / (times[upper] - times[upper - 1])

    def lerp(key: str) -> float:
        return float(a[key]) + fraction * (float(b[key]) - float(a[key]))

    return {
        "rise_m": lerp("rise_m"),
        "left_tension_n": lerp("left_tension_n"),
        "right_tension_n": lerp("right_tension_n"),
        "left_retrieval_speed_m_per_s": lerp("left_retrieval_speed_m_per_s"),
        "right_retrieval_speed_m_per_s": lerp("right_retrieval_speed_m_per_s"),
        "bus_voltage_v": lerp("bus_voltage_v"),
        "left_phase_current_a": lerp("left_phase_current_a"),
        "right_phase_current_a": lerp("right_phase_current_a"),
        "ground_normal_n": lerp("ground_normal_n"),
        "battery_soc": lerp("battery_soc"),
        "left_receiver_seated": bool(a["receiver"]["left"]["seated"] and b["receiver"]["left"]["seated"]),
        "right_receiver_seated": bool(a["receiver"]["right"]["seated"] and b["receiver"]["right"]["seated"]),
    }


def _signals(s: Scenario, time_s: float, index: int, noise: list[float]) -> dict[str, Any]:
    base = _interpolate(s.motion_history, time_s)
    tension_sigma = float(s.supervision["noise_standard_deviation_tension_n"])
    speed_sigma = float(s.supervision["noise_standard_deviation_speed_m_per_s"])
    fixture = s.raw["nominal_signal_fixture"]
    environment = s.stage11a_checkpoint["boundary_summary"]
    attachment = s.stage_a6_checkpoint["boundary_summary"]
    return {
        "remote_age_s": 0.0,
        "controller_heartbeat_age_s": 0.0,
        "left_axis_heartbeat_age_s": 0.0,
        "right_axis_heartbeat_age_s": 0.0,
        "sensor_timestamp_age_s": 0.0,
        "command_counter_valid": True,
        "left_encoder_m_per_s": base["left_retrieval_speed_m_per_s"] + speed_sigma * noise[4 * index + 2],
        "right_encoder_m_per_s": base["right_retrieval_speed_m_per_s"] + speed_sigma * noise[4 * index + 3],
        "left_tension_n": base["left_tension_n"] + tension_sigma * noise[4 * index],
        "right_tension_n": base["right_tension_n"] + tension_sigma * noise[4 * index + 1],
        "expected_tension_difference_n": base["left_tension_n"] - base["right_tension_n"],
        "bus_voltage_v": base["bus_voltage_v"],
        "motor_command_fraction": 1.0 if max(abs(base["left_retrieval_speed_m_per_s"]), abs(base["right_retrieval_speed_m_per_s"])) > fixture["motor_motion_threshold_m_per_s"] else 0.0,
        "left_receiver_seated": base["left_receiver_seated"] and attachment["nominal_classification"] == "CAPTURED_RETAINED",
        "right_receiver_seated": base["right_receiver_seated"] and attachment["nominal_classification"] == "CAPTURED_RETAINED",
        "limiter_ok": True,
        "capstan_traction_margin": s.stage10b_checkpoint["boundary_summary"]["nominal_capstan_traction_margin"],
        "storage_command_m_per_s": abs(base["left_retrieval_speed_m_per_s"]),
        "storage_motion_m_per_s": abs(base["left_retrieval_speed_m_per_s"]),
        "regen_requested": False,
        "motor_temperature_deg_c": fixture["motor_temperature_deg_c"],
        "battery_temperature_deg_c": fixture["battery_temperature_deg_c"],
        "ground_normal_n": base["ground_normal_n"],
        "obstacle_clearance_m": environment["nominal_obstacle_clearance_m"],
        "lateral_displacement_m": environment["maximum_crosswind_displacement_m"],
        "attachment_quality": attachment["nominal_keeper_development_capacity_factor"] / fixture["attachment_reference_capacity_factor"],
        "brake_feedback_available": True,
    }


def _inject(injection: str, signals: dict[str, Any], time_s: float, index: int, trigger_s: float, cfg: dict[str, Any]) -> None:
    if injection not in INJECTIONS:
        raise Stage11BError(f"unknown injection: {injection}")
    if time_s + 1e-12 < trigger_s or injection == "none":
        return
    if injection in ("remote_timeout", "remote_timeout_with_brake_failure"):
        signals["remote_age_s"] = time_s - trigger_s
    if injection == "remote_timeout_with_brake_failure":
        signals["brake_feedback_available"] = False
    elif injection == "left_encoder_dropout":
        signals["left_encoder_m_per_s"] = None
    elif injection == "both_tension_dropout":
        signals["left_tension_n"] = signals["right_tension_n"] = None
    elif injection == "left_tension_bias":
        signals["left_tension_n"] += 250.0
    elif injection == "tension_sensor_saturation":
        signals["left_tension_n"] = signals["right_tension_n"] = cfg["tension_sensor_saturation_n"]
    elif injection == "common_power_loss":
        signals["bus_voltage_v"] = 0.0
        signals["brake_feedback_available"] = False
    elif injection == "supply_brownout":
        signals["bus_voltage_v"] = 35.0
    elif injection == "controller_watchdog_freeze":
        signals["controller_heartbeat_age_s"] = time_s - trigger_s
    elif injection == "left_axis_heartbeat_loss":
        signals["left_axis_heartbeat_age_s"] = time_s - trigger_s
    elif injection == "sensor_latency":
        signals["sensor_timestamp_age_s"] = 0.12
    elif injection == "timestamp_jitter_excursion":
        signals["sensor_timestamp_age_s"] = 0.12 if index % 3 == 0 else 0.04
    elif injection == "command_counter_replay":
        signals["command_counter_valid"] = False
    elif injection == "cable_snag_overload":
        signals["left_tension_n"] = signals["right_tension_n"] = 3000.0
    elif injection == "left_cable_cut":
        signals["left_tension_n"], signals["right_tension_n"] = 10.0, 800.0
    elif injection == "slack_pickup_rate_spike":
        signals["left_tension_n"] = signals["right_tension_n"] = 1800.0
    elif injection == "motor_stuck_on":
        signals["left_encoder_m_per_s"] = signals["right_encoder_m_per_s"] = 0.50
        signals["motor_command_fraction"] = 0.0
    elif injection == "keeper_retention_loss":
        signals["left_receiver_seated"] = False
    elif injection == "limiter_failure_overload":
        signals["left_tension_n"] = signals["right_tension_n"] = 3500.0
        signals["limiter_ok"] = False
    elif injection == "capstan_slip":
        signals["capstan_traction_margin"] = 0.80
    elif injection == "storage_jam":
        signals["storage_command_m_per_s"], signals["storage_motion_m_per_s"] = 0.15, 0.0
    elif injection == "regen_reject_full_pack":
        signals["bus_voltage_v"], signals["regen_requested"] = 59.5, True
    elif injection == "motor_overtemperature":
        signals["motor_temperature_deg_c"] = 105.0
    elif injection == "battery_overtemperature":
        signals["battery_temperature_deg_c"] = 65.0
    elif injection == "unexpected_ground_contact":
        signals["ground_normal_n"] = 100.0
    elif injection == "obstacle_intrusion":
        signals["obstacle_clearance_m"] = -0.10
    elif injection == "excessive_crosswind_displacement":
        signals["lateral_displacement_m"] = 0.025
    elif injection == "marginal_attachment_quality":
        signals["attachment_quality"] = 0.70


def _raw_detector(signals: dict[str, Any], previous: dict[str, Any] | None, dt: float, cfg: dict[str, Any]) -> str:
    if any(isinstance(value, (int, float)) and not math.isfinite(value) for value in signals.values()):
        return "SIGNAL_INVALID"
    left_t, right_t = signals["left_tension_n"], signals["right_tension_n"]
    if signals["bus_voltage_v"] < cfg["power_loss_voltage_v"]:
        return "COMMON_POWER_LOSS"
    if signals["bus_voltage_v"] < cfg["minimum_bus_voltage_v"]:
        return "SUPPLY_BROWNOUT"
    if signals["remote_age_s"] > cfg["remote_timeout_s"]:
        return "REMOTE_TIMEOUT"
    if signals["controller_heartbeat_age_s"] > cfg["heartbeat_timeout_s"]:
        return "CONTROLLER_WATCHDOG_TIMEOUT"
    if max(signals["left_axis_heartbeat_age_s"], signals["right_axis_heartbeat_age_s"]) > cfg["heartbeat_timeout_s"]:
        return "AXIS_HEARTBEAT_TIMEOUT"
    if signals["left_encoder_m_per_s"] is None or signals["right_encoder_m_per_s"] is None:
        return "ENCODER_DROPOUT"
    if left_t is None or right_t is None:
        return "TENSION_SENSOR_DROPOUT"
    if max(left_t, right_t) >= cfg["tension_sensor_saturation_n"]:
        return "TENSION_SENSOR_SATURATION"
    if not signals["limiter_ok"] and max(left_t, right_t) >= cfg["load_limit_n"]:
        return "LOAD_OVERLIMIT_WITH_LIMITER_FAILURE"
    if (min(left_t, right_t) < cfg["cable_cut_low_tension_n"] and max(left_t, right_t) > cfg["cable_cut_other_tension_n"]):
        return "CABLE_CUT_OR_COMPLETE_UNLOAD"
    if max(left_t, right_t) >= cfg["load_limit_n"]:
        return "LOAD_OVERLIMIT"
    if abs(left_t - right_t - signals["expected_tension_difference_n"]) >= cfg["tension_disagreement_n"]:
        return "TENSION_REDUNDANCY_DISAGREEMENT"
    if previous is not None and previous["left_tension_n"] is not None and previous["right_tension_n"] is not None:
        rate = max(abs(left_t - previous["left_tension_n"]), abs(right_t - previous["right_tension_n"])) / dt
        if rate >= cfg["tension_rate_limit_n_per_s"]:
            return "TENSION_RATE_SPIKE"
    if signals["sensor_timestamp_age_s"] < 0:
        return "SIGNAL_INVALID"
    if signals["sensor_timestamp_age_s"] > cfg["sensor_stale_timeout_s"]:
        return "SENSOR_TIMESTAMP_STALE"
    if not signals["command_counter_valid"]:
        return "COMMAND_COUNTER_INVALID"
    if max(abs(signals["left_encoder_m_per_s"]), abs(signals["right_encoder_m_per_s"])) >= cfg["overspeed_m_per_s"] and signals["motor_command_fraction"] == 0.0:
        return "UNCOMMANDED_OVERSPEED"
    if not signals["left_receiver_seated"] or not signals["right_receiver_seated"]:
        return "RECEIVER_RETENTION_LOSS"
    if signals["capstan_traction_margin"] < cfg["minimum_capstan_traction_margin"]:
        return "CAPSTAN_TRACTION_LOSS"
    if signals["storage_command_m_per_s"] >= cfg["storage_jam_minimum_command_m_per_s"] and signals["storage_motion_m_per_s"] <= cfg["storage_jam_maximum_motion_m_per_s"]:
        return "STORAGE_JAM"
    if signals["regen_requested"] and signals["bus_voltage_v"] >= cfg["regen_reject_voltage_v"]:
        return "REGEN_REJECT"
    if signals["motor_temperature_deg_c"] >= cfg["maximum_motor_temperature_deg_c"]:
        return "MOTOR_OVERTEMPERATURE"
    if signals["battery_temperature_deg_c"] >= cfg["maximum_battery_temperature_deg_c"]:
        return "BATTERY_OVERTEMPERATURE"
    if signals["ground_normal_n"] > 0:
        return "UNEXPECTED_GROUND_CONTACT"
    if signals["obstacle_clearance_m"] < 0:
        return "OBSTACLE_INTRUSION"
    if abs(signals["lateral_displacement_m"]) >= cfg["maximum_lateral_displacement_m"]:
        return "LATERAL_ENVELOPE_EXCEEDED"
    if signals["attachment_quality"] < cfg["minimum_attachment_quality"]:
        return "ATTACHMENT_QUALITY_LOW"
    return "NONE"


class Supervisor:
    """Latching observation-driven monitor, independent of fault-case labels."""

    def __init__(self, cfg: dict[str, Any]):
        self.cfg = cfg
        self.primary = "NONE"
        self.detection_time: float | None = None
        self.candidate = "NONE"
        self.candidate_start = 0.0
        self.previous: dict[str, Any] | None = None
        self.previous_time: float | None = None
        self.brake_command = False
        self.brake_feedback = False
        self.hazard_latched = False
        self.secondary: list[str] = []
        self.events: list[dict[str, Any]] = []

    def update(self, time_s: float, signals: dict[str, Any], *, brake_feedback: bool = False) -> None:
        if not math.isfinite(time_s) or time_s < 0 or (self.previous_time is not None and time_s <= self.previous_time):
            raise Stage11BError("supervisor time must be finite, nonnegative and strictly increasing")
        dt = self.cfg["time_step_s"] if self.previous_time is None else time_s - self.previous_time
        raw = _raw_detector(signals, self.previous, dt, self.cfg)
        if raw != self.candidate:
            self.candidate, self.candidate_start = raw, time_s
        if self.primary == "NONE" and raw != "NONE" and time_s - self.candidate_start + 1e-12 >= _debounce(raw, self.cfg):
            self.primary, self.detection_time, self.brake_command = raw, time_s, True
            self.events += [{"time_s": time_s, "event": "FAULT_DETECTED", "detector": raw}, {"time_s": time_s, "event": "BOTH_AXES_STOP_AND_BRAKE_COMMAND_LATCHED"}]
        if raw != "NONE" and raw != self.primary and raw not in self.secondary:
            self.secondary.append(raw)
        # Hazard classification reads observations, never injection names or
        # expected outcomes.  A failed signal alone cannot certify safety.
        tensions = [signals[k] for k in ("left_tension_n", "right_tension_n") if signals[k] is not None and math.isfinite(signals[k])]
        physical_hazard = (
            any(t >= self.cfg["load_limit_n"] for t in tensions)
            or (len(tensions) == 2 and min(tensions) < self.cfg["cable_cut_low_tension_n"] and max(tensions) > self.cfg["cable_cut_other_tension_n"])
            or not signals["left_receiver_seated"] or not signals["right_receiver_seated"]
            or signals["ground_normal_n"] > 0 or signals["obstacle_clearance_m"] < 0
            or signals["capstan_traction_margin"] < self.cfg["minimum_capstan_traction_margin"]
        )
        self.hazard_latched |= physical_hazard
        self.brake_feedback = bool(brake_feedback and signals["brake_feedback_available"] and self.brake_command)
        if self.detection_time is not None and time_s >= self.detection_time + self.cfg["brake_feedback_delay_s"] + dt - 1e-12 and not self.brake_feedback:
            if "BRAKE_FEEDBACK_MISMATCH" not in self.secondary:
                self.secondary.append("BRAKE_FEEDBACK_MISMATCH")
                self.events.append({"time_s": time_s, "event": "SECONDARY_FAULT", "detector": "BRAKE_FEEDBACK_MISMATCH"})
        self.previous = deepcopy(signals)
        self.previous_time = time_s

    @property
    def terminal(self) -> str:
        if self.hazard_latched:
            return "EXTERNAL_SUPPORT_REQUIRED_PHYSICAL_HAZARD"
        if self.primary == "NONE":
            return "RUN_COMPLETE_NO_FAULT"
        if not self.brake_feedback or "BRAKE_FEEDBACK_MISMATCH" in self.secondary:
            return "EXTERNAL_SUPPORT_REQUIRED_BRAKE_UNCONFIRMED"
        return "SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED"


def _debounce(detector: str, cfg: dict[str, Any]) -> float:
    return {
        "ENCODER_DROPOUT": cfg["encoder_dropout_debounce_s"],
        "TENSION_SENSOR_DROPOUT": cfg["tension_dropout_debounce_s"],
        "TENSION_REDUNDANCY_DISAGREEMENT": cfg["tension_disagreement_debounce_s"],
    }.get(detector, 0.0)


def simulate_case(s: Scenario, name: str, case: dict[str, Any], *, seed: int = 1) -> dict[str, Any]:
    cfg = s.supervision
    dt, duration, trigger = float(cfg["time_step_s"]), float(cfg["duration_s"]), float(cfg["fault_trigger_time_s"])
    steps = int(round(duration / dt))
    noise = gaussian_sequence(4 * (steps + 1), seed)
    monitor = Supervisor(cfg)
    events = [{"time_s": 0.0, "event": "RUN_STARTED"}]
    maxima = {"tension_n": 0.0, "speed_m_per_s": 0.0, "timestamp_age_s": 0.0}
    for index in range(steps + 1):
        time_s = index * dt
        signals = _signals(s, time_s, index, noise)
        _inject(case["injection"], signals, time_s, index, trigger, cfg)
        # This is an explicitly assumed feedback fixture, not a brake dynamics
        # model. Common supply loss removes its feedback channel as well.
        feedback = monitor.detection_time is not None and time_s >= monitor.detection_time + cfg["brake_feedback_delay_s"] - 1e-12
        monitor.update(time_s, signals, brake_feedback=feedback)
        finite_tensions = [value for value in (signals["left_tension_n"], signals["right_tension_n"]) if value is not None]
        finite_speeds = [value for value in (signals["left_encoder_m_per_s"], signals["right_encoder_m_per_s"]) if value is not None]
        maxima["tension_n"] = max(maxima["tension_n"], *(finite_tensions or [0.0]))
        maxima["speed_m_per_s"] = max(maxima["speed_m_per_s"], *(abs(value) for value in finite_speeds), 0.0)
        maxima["timestamp_age_s"] = max(maxima["timestamp_age_s"], signals["sensor_timestamp_age_s"])
    primary, detection_time = monitor.primary, monitor.detection_time
    terminal = monitor.terminal
    hazardous = terminal.startswith("EXTERNAL_SUPPORT_REQUIRED")
    latency = None if detection_time is None else detection_time - trigger
    campaign_pass = (
        primary == case["expected_detector"]
        and terminal == case["expected_terminal"]
        and hazardous is case["expected_hazardous"]
        and (latency is None or latency <= cfg["maximum_detection_latency_s"] + 1e-12)
    )
    events.extend(monitor.events)
    events.append({"time_s": duration, "event": "TERMINAL_CLASSIFICATION", "terminal": terminal})
    return {
        "case": name,
        "category": case["category"],
        "injection": case["injection"],
        "trigger_time_s": None if case["injection"] == "none" else trigger,
        "detector": primary,
        "detection_time_s": detection_time,
        "detection_latency_s": latency,
        "response_command": "NONE" if primary == "NONE" else "STOP_AND_BRAKE_LATCHED",
        "brake_feedback_confirmed": monitor.brake_feedback,
        "secondary_detectors": monitor.secondary,
        "terminal": terminal,
        "hazardous_outcome": hazardous,
        "support_release_commanded": False,
        "left_motor_enable": not monitor.brake_command,
        "right_motor_enable": not monitor.brake_command,
        "left_brake_command": monitor.brake_command,
        "right_brake_command": monitor.brake_command,
        "physical_stop_proven": False,
        "mechanical_response_status": "NOT_INTEGRATED",
        "campaign_pass": campaign_pass,
        "maxima": maxima,
        "events": events,
    }


def halton(index: int, base: int) -> float:
    if not isinstance(index, int) or index <= 0 or not isinstance(base, int) or base < 2:
        raise Stage11BError("Halton index must be positive and base at least two")
    result, fraction = 0.0, 1.0
    while index:
        fraction /= base
        index, digit = divmod(index, base)
        result += digit * fraction
    return result


def detector_uncertainty_campaign(s: Scenario) -> dict[str, Any]:
    cfg = s.supervision
    rows, counts = [], {}
    total = int(s.raw["campaigns"]["halton_detector_samples"])
    for index in range(1, total + 1):
        bias = 500.0 * (halton(index, 2) - 0.5)
        dropout = 0.12 * halton(index, 3)
        latency = 0.20 * halton(index, 5)
        noise = 100.0 * halton(index, 7)
        monitor = Supervisor(cfg)
        base = _signals(s, 2.5, 0, [0.0] * 4)
        stream = gaussian_sequence(48, index)
        for step in range(24):
            time_s = step * cfg["time_step_s"]
            signals = deepcopy(base)
            if step > 0:
                signals["left_tension_n"] += bias + noise * stream[2 * step]
                signals["right_tension_n"] += noise * stream[2 * step + 1]
                signals["sensor_timestamp_age_s"] = latency
                if time_s < dropout:
                    signals["left_tension_n"] = None
            monitor.update(time_s, signals, brake_feedback=True)
        classification = monitor.primary
        counts[classification] = counts.get(classification, 0) + 1
        rows.append({"sample": index, "bias_n": bias, "dropout_duration_s": dropout, "latency_s": latency, "noise_scale_n": noise, "classification": classification, "detection_time_s": monitor.detection_time})
    return {"sample_count": total, "classification_counts": counts, "rows": rows}


def analyze(s: Scenario) -> tuple[dict[str, Any], dict[str, bool]]:
    cfg, campaigns = s.supervision, s.raw["campaigns"]
    noise = gaussian_sequence(int(campaigns["noise_benchmark_samples"]), 20260904)
    noise_stats = noise_statistics(noise)
    filter_benchmark = exact_low_pass_step(initial=0.0, target=1.0, time_constant_s=cfg["low_pass_time_constant_s"], time_step_s=cfg["time_step_s"], steps=100)
    delay_cases = []
    for delay in (0.0, 0.03, 0.08, 0.125):
        times = [i * 0.02 for i in range(101)]
        observed = sampled_delay(times, [2.5 * t - 0.4 for t in times], 1.0, delay)
        expected = -0.4 + 2.5 * max(0.0, 1.0 - delay)
        delay_cases.append({"delay_s": delay, "observed": observed, "expected": expected, "absolute_error": abs(observed - expected)})
    cases = {name: simulate_case(s, name, case, seed=1000 + index) for index, (name, case) in enumerate(s.cases.items())}
    nominal_seeds = []
    nominal_case = s.cases["nominal_sensor_noise"]
    for seed in range(int(campaigns["nominal_noise_seed_count"])):
        row = simulate_case(s, f"nominal_seed_{seed}", nominal_case, seed=seed)
        nominal_seeds.append({"seed": seed, "detector": row["detector"], "terminal": row["terminal"], "campaign_pass": row["campaign_pass"], "maxima": row["maxima"]})
    latency_sweep = []
    for latency in campaigns["latency_sweep_s"]:
        monitor = Supervisor(cfg)
        signals = _signals(s, 2.5, 0, [0.0] * 4)
        signals["sensor_timestamp_age_s"] = latency
        monitor.update(0.0, signals)
        latency_sweep.append({"injected_latency_s": float(latency), "detector": monitor.primary})
    halton_campaign = detector_uncertainty_campaign(s)
    categories = sorted({row["category"] for row in cases.values()})
    hazardous = [name for name, row in cases.items() if row["hazardous_outcome"]]
    safe_stop_logic = [name for name, row in cases.items() if row["terminal"] == "SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED"]
    audit = {
        "boundary": {
            "simulation_only": True,
            "supervisory_replay_layer": True,
            "fault_response_fed_back_into_mechanics": False,
            "physical_stop_proven": False,
            "support_release_authorized": False,
        },
        "dependencies": {
            "stage11a_status": s.stage11a_checkpoint["status"],
            "stage10b_status": s.stage10b_checkpoint["status"],
            "stage_a6_status": s.stage_a6_checkpoint["status"],
        },
        "noise_benchmark": noise_stats,
        "filter_benchmark": filter_benchmark,
        "delay_benchmark": delay_cases,
        "threshold_boundary": {
            "below": threshold_crossed(9.999, 10.0),
            "equal_inclusive": threshold_crossed(10.0, 10.0),
            "equal_exclusive": threshold_crossed(10.0, 10.0, inclusive=False),
            "above": threshold_crossed(10.001, 10.0),
        },
        "fault_cases": cases,
        "fault_categories": categories,
        "hazardous_cases": hazardous,
        "logic_stop_cases": safe_stop_logic,
        "nominal_noise_seeds": nominal_seeds,
        "latency_sweep": latency_sweep,
        "detector_uncertainty_campaign": halton_campaign,
    }
    g = s.gates
    fault_rows = [row for name, row in cases.items() if name != "nominal_sensor_noise"]
    acceptance = {
        "stage11a_stage10b_and_a6_dependencies_are_fresh_integrity_checked_and_passed": all(value.endswith("PASSED") for value in audit["dependencies"].values()),
        "stage11b_is_a_non_authorizing_supervisory_replay_not_a_mechanical_stop_proof": audit["boundary"]["supervisory_replay_layer"] and not audit["boundary"]["fault_response_fed_back_into_mechanics"] and not audit["boundary"]["physical_stop_proven"] and not s.raw["hardware_predictive"],
        "deterministic_noise_mean_and_standard_deviation_match_reference_limits": abs(noise_stats["mean"]) <= g["maximum_noise_mean_fraction_of_sigma"] and abs(noise_stats["standard_deviation"] - 1.0) <= g["maximum_noise_std_relative_error"],
        "exact_low_pass_update_matches_closed_form": filter_benchmark["absolute_error"] <= g["maximum_filter_analytic_error"],
        "delay_operator_matches_analytic_ramp": max(row["absolute_error"] for row in delay_cases) <= g["maximum_delay_ramp_error"],
        "threshold_inclusion_and_exclusion_boundaries_are_explicit": audit["threshold_boundary"] == {"below": False, "equal_inclusive": True, "equal_exclusive": False, "above": True},
        "all_named_fault_cases_match_detector_terminal_and_hazard_expectations": all(row["campaign_pass"] for row in cases.values()),
        "all_faults_are_detected_inside_declared_latency_limit": all(row["detector"] != "NONE" and row["detection_latency_s"] is not None and row["detection_latency_s"] <= g["maximum_detector_latency_s"] + 1e-12 for row in fault_rows),
        "nominal_case_does_not_false_trip": cases["nominal_sensor_noise"]["detector"] == "NONE" and cases["nominal_sensor_noise"]["terminal"] == "RUN_COMPLETE_NO_FAULT",
        "all_nominal_noise_seeds_complete_without_false_trip": len(nominal_seeds) == int(g["required_nominal_noise_seed_count"]) and all(row["campaign_pass"] and row["detector"] == "NONE" for row in nominal_seeds),
        "communications_controller_and_command_faults_latch_coordinated_stop": all(not cases[name]["left_motor_enable"] and not cases[name]["right_motor_enable"] and cases[name]["left_brake_command"] and cases[name]["right_brake_command"] for name in ("remote_timeout", "controller_watchdog_freeze", "left_axis_heartbeat_loss", "command_counter_replay")),
        "sensor_dropout_bias_saturation_and_timing_faults_are_distinguished": len({cases[name]["detector"] for name in ("left_encoder_dropout", "both_tension_dropout", "left_tension_bias", "tension_sensor_saturation", "sensor_latency")}) == 5,
        "cable_actuator_traction_and_storage_faults_are_distinguished": len({cases[name]["detector"] for name in ("cable_snag_overload", "left_cable_cut", "slack_pickup_rate_spike", "motor_stuck_on", "capstan_slip", "storage_jam")}) == 6,
        "power_and_thermal_faults_are_distinguished": len({cases[name]["detector"] for name in ("common_power_loss", "supply_brownout", "regen_reject_full_pack", "motor_overtemperature", "battery_overtemperature")}) == 5,
        "environment_and_attachment_faults_are_distinguished": len({cases[name]["detector"] for name in ("keeper_retention_loss", "unexpected_ground_contact", "obstacle_intrusion", "excessive_crosswind_displacement", "marginal_attachment_quality")}) == 5,
        "compound_brake_failure_is_reported_as_secondary_and_not_safe": "BRAKE_FEEDBACK_MISMATCH" in cases["remote_timeout_with_brake_failure"]["secondary_detectors"] and cases["remote_timeout_with_brake_failure"]["hazardous_outcome"],
        "common_power_loss_does_not_assume_electrically_confirmed_braking": not cases["common_power_loss"]["brake_feedback_confirmed"] and cases["common_power_loss"]["hazardous_outcome"],
        "physical_hazards_are_reported_honestly_even_when_detection_passes": len(hazardous) >= 5 and all(cases[name]["campaign_pass"] and cases[name]["hazardous_outcome"] for name in hazardous),
        "no_case_commands_support_release": all(not row["support_release_commanded"] for row in cases.values()),
        "fault_campaign_has_declared_case_and_category_coverage": len(cases) == int(g["required_fault_case_count"]) and len(categories) >= int(g["required_fault_category_count"]),
        "latency_sweep_changes_only_above_the_strict_staleness_threshold": all(row["detector"] == ("SENSOR_TIMESTAMP_STALE" if row["injected_latency_s"] > cfg["sensor_stale_timeout_s"] else "NONE") for row in latency_sweep),
        "halton_detector_campaign_is_complete_finite_and_multiclass": halton_campaign["sample_count"] == int(g["required_halton_detector_samples"]) and len(halton_campaign["classification_counts"]) >= int(g["minimum_halton_class_count"]) and sum(halton_campaign["classification_counts"].values()) == halton_campaign["sample_count"],
        "sensing_and_fault_results_remain_provisional_not_hardware_validation": "hardware_in_the_loop_timing_scheduler_or_bus_arbitration" in s.not_modeled and "physical_stop_distance_after_a_supervisory_brake_command" in s.not_modeled and not s.raw["hardware_predictive"],
    }
    return audit, acceptance


def compact_audit(audit: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(audit)
    result["detector_uncertainty_campaign"].pop("rows", None)
    return result


def seal_checkpoint(s: Scenario, audit: dict[str, Any], acceptance: dict[str, bool]) -> dict[str, Any] | None:
    if not acceptance or not all(acceptance.values()):
        return None
    verified_scenario = load_scenario(s.source_path)
    verified_audit, verified_acceptance = analyze(verified_scenario)
    if s.raw != verified_scenario.raw or audit != verified_audit or acceptance != verified_acceptance or not all(verified_acceptance.values()):
        return None
    cases = audit["fault_cases"]
    document = {
        "schema_version": 1,
        "status": "STAGE_11B_SENSING_FAULT_SUPERVISION_PASSED",
        "acceptance_evaluated": True,
        "hardware_predictive": False,
        "motion_authorized": False,
        "support_release_authorized": False,
        "fault_response_fed_back_into_mechanics": False,
        "physical_stop_proven": False,
        "provenance": {
            "scenario_sha256": _sha(s.source_path),
            "model_sha256": _sha(Path(__file__).resolve()),
            **{name + "_sha256": _sha(path) for name, path in s.dependency_paths.items()},
            "stage11a_integrity_sha256": s.stage11a_checkpoint["integrity_sha256"],
            "stage10b_integrity_sha256": s.stage10b_checkpoint["integrity_sha256"],
            "stage_a6_integrity_sha256": s.stage_a6_checkpoint["integrity_sha256"],
        },
        "campaign_summary": {
            "case_count": len(cases),
            "category_count": len(audit["fault_categories"]),
            "hazardous_case_count": len(audit["hazardous_cases"]),
            "logic_stop_case_count": len(audit["logic_stop_cases"]),
            "nominal_noise_seed_count": len(audit["nominal_noise_seeds"]),
            "halton_detector_sample_count": audit["detector_uncertainty_campaign"]["sample_count"],
            "maximum_detection_latency_s": max(row["detection_latency_s"] or 0.0 for row in cases.values()),
        },
        "acceptance": dict(acceptance),
        "not_modeled": list(s.not_modeled),
    }
    document["integrity_sha256"] = _integrity(document)
    return document


__all__ = [
    "Stage11BError", "Scenario", "load_scenario", "gaussian_sequence", "noise_statistics",
    "exact_low_pass_step", "sampled_delay", "threshold_crossed", "simulate_case", "halton", "Supervisor",
    "detector_uncertainty_campaign", "analyze", "compact_audit", "seal_checkpoint", "_integrity", "_sha",
]
