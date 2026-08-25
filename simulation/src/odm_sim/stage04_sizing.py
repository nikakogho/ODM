"""Input-driven Stage 4A feasibility sizing for the dual-winch system.

This is deliberately algebraic. It checks whether a candidate parameter set can
meet declared 1D load cases at the empty and full drum radii. It does not claim
that a passing candidate is safe or dynamically validated.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any


class Stage04SizingError(ValueError):
    pass


def _measure(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value = float(item["value"])
        actual_unit = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage04SizingError(f"invalid measurement {key!r}") from exc
    if actual_unit != unit or not math.isfinite(value):
        raise Stage04SizingError(f"{key!r} must be finite and use {unit!r}")
    return value


def _range(data: dict[str, Any], key: str, unit: str) -> tuple[float, float]:
    try:
        item = data[key]
        values = tuple(float(value) for value in item["value"])
        actual_unit = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage04SizingError(f"invalid range {key!r}") from exc
    if len(values) != 2 or actual_unit != unit or not all(map(math.isfinite, values)):
        raise Stage04SizingError(f"{key!r} must contain two finite {unit!r} values")
    if values[0] >= values[1]:
        raise Stage04SizingError(f"{key!r} must be increasing")
    return values[0], values[1]


@dataclass(frozen=True)
class LoadCase:
    name: str
    active_lines: int
    upward_acceleration_m_per_s2: float
    line_speed_m_per_s: float
    transient_load_multiplier: float

    def __post_init__(self) -> None:
        if self.active_lines not in (1, 2):
            raise Stage04SizingError("active_lines must be 1 or 2")
        if self.upward_acceleration_m_per_s2 < 0.0:
            raise Stage04SizingError("upward acceleration must be non-negative")
        if self.line_speed_m_per_s < 0.0:
            raise Stage04SizingError("line speed must be non-negative")
        if self.transient_load_multiplier < 1.0:
            raise Stage04SizingError("transient multiplier must be at least one")


@dataclass(frozen=True)
class Requirements:
    maximum_person_mass_kg: float
    carried_system_mass_kg: float
    gravity_m_per_s2: float
    required_stored_cable_per_side_m: float
    load_cases: tuple[LoadCase, ...]

    @property
    def moving_mass_kg(self) -> float:
        return self.maximum_person_mass_kg + self.carried_system_mass_kg

    def __post_init__(self) -> None:
        if self.maximum_person_mass_kg < 120.0:
            raise Stage04SizingError("maximum person mass must be at least 120 kg")
        if self.carried_system_mass_kg < 0.0 or self.gravity_m_per_s2 <= 0.0:
            raise Stage04SizingError("masses and gravity are invalid")
        if self.required_stored_cable_per_side_m <= 0.0 or not self.load_cases:
            raise Stage04SizingError("cable requirement and load cases are required")


@dataclass(frozen=True)
class Motor:
    quantity: int
    torque_constant_n_m_per_a: float
    no_load_current_a: float
    equivalent_resistance_ohm: float
    back_emf_constant_v_s_per_rad: float
    current_limit_a: float
    speed_limit_rpm: float

    def current_for_torque(self, torque_n_m: float) -> float:
        return self.no_load_current_a + torque_n_m / self.torque_constant_n_m_per_a

    def __post_init__(self) -> None:
        values = (
            self.torque_constant_n_m_per_a,
            self.equivalent_resistance_ohm,
            self.back_emf_constant_v_s_per_rad,
            self.current_limit_a,
            self.speed_limit_rpm,
        )
        if self.quantity != 2 or any(value <= 0.0 for value in values):
            raise Stage04SizingError("invalid motor parameters")
        if self.no_load_current_a < 0.0:
            raise Stage04SizingError("invalid no-load current")


@dataclass(frozen=True)
class ESC:
    channel_count: int
    current_limit_a: float
    min_bus_voltage_v: float
    max_bus_voltage_v: float
    modulation_utilization: float
    efficiency: float
    idle_power_per_channel_w: float

    def __post_init__(self) -> None:
        if self.channel_count != 2 or self.current_limit_a <= 0.0:
            raise Stage04SizingError("invalid ESC channels/current")
        if not 0.0 < self.modulation_utilization <= 1.0:
            raise Stage04SizingError("invalid modulation utilization")
        if not 0.0 < self.efficiency <= 1.0 or self.idle_power_per_channel_w < 0.0:
            raise Stage04SizingError("invalid ESC efficiency/loss")


@dataclass(frozen=True)
class Battery:
    series_cells: int
    min_ocv_v: float
    max_ocv_v: float
    resistance_ohm: float
    current_limit_a: float

    def terminal_state(self, power_w: float) -> tuple[float, float, bool]:
        if power_w <= 0.0:
            return 0.0, self.min_ocv_v, False
        discriminant = self.min_ocv_v**2 - 4.0 * self.resistance_ohm * power_w
        if discriminant < 0.0:
            return self.current_limit_a, max(
                self.min_ocv_v - self.resistance_ohm * self.current_limit_a, 0.0
            ), True
        current = (
            power_w / self.min_ocv_v
            if self.resistance_ohm == 0.0
            else (self.min_ocv_v - math.sqrt(discriminant)) / (2.0 * self.resistance_ohm)
        )
        limited = current > self.current_limit_a
        current = min(current, self.current_limit_a)
        return current, self.min_ocv_v - self.resistance_ohm * current, limited

    def __post_init__(self) -> None:
        if self.series_cells <= 0 or self.min_ocv_v <= 0.0 or self.max_ocv_v <= self.min_ocv_v:
            raise Stage04SizingError("invalid battery voltage")
        if self.resistance_ohm < 0.0 or self.current_limit_a <= 0.0:
            raise Stage04SizingError("invalid battery resistance/current")


@dataclass(frozen=True)
class Gearbox:
    ratio: float
    efficiency: float
    input_speed_limit_rpm: float
    output_torque_limit_n_m: float

    def __post_init__(self) -> None:
        if self.ratio <= 0.0 or not 0.0 < self.efficiency <= 1.0:
            raise Stage04SizingError("invalid gearbox ratio/efficiency")
        if self.input_speed_limit_rpm <= 0.0 or self.output_torque_limit_n_m <= 0.0:
            raise Stage04SizingError("invalid gearbox limits")


@dataclass(frozen=True)
class Drum:
    core_radius_m: float
    flange_radius_m: float
    usable_width_m: float
    packing_factor: float

    def __post_init__(self) -> None:
        if self.core_radius_m <= 0.0 or self.flange_radius_m <= self.core_radius_m:
            raise Stage04SizingError("invalid drum radii")
        if self.usable_width_m <= 0.0 or not 0.0 < self.packing_factor <= 1.0:
            raise Stage04SizingError("invalid drum width/packing")


@dataclass(frozen=True)
class Cable:
    diameter_m: float
    working_load_limit_n: float
    minimum_bend_radius_m: float

    def __post_init__(self) -> None:
        if min(self.diameter_m, self.working_load_limit_n, self.minimum_bend_radius_m) <= 0.0:
            raise Stage04SizingError("invalid cable parameters")


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    hardware_predictive: bool
    requirements: Requirements
    motor: Motor
    esc: ESC
    battery: Battery
    gearbox: Gearbox
    drum: Drum
    cable: Cable
    unresolved_exact_inputs: tuple[str, ...]


def load_stage04_sizing_scenario(path: str | Path) -> Scenario:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    req = data["requirements"]
    cases = tuple(
        LoadCase(
            name=name,
            active_lines=int(row["active_lines"]),
            upward_acceleration_m_per_s2=_measure(row, "upward_acceleration", "m_per_s2"),
            line_speed_m_per_s=_measure(row, "line_speed", "m_per_s"),
            transient_load_multiplier=_measure(row, "transient_load_multiplier", "ratio"),
        )
        for name, row in req["load_cases"].items()
    )
    design = data["candidate_design"]
    motor_data = design["motor"]
    esc_data = design["esc"]
    battery_data = design["battery"]
    gearbox_data = design["gearbox"]
    drum_data = design["drum"]
    cable_data = design["cable"]
    esc_min, esc_max = _range(esc_data, "bus_voltage_range", "V")
    return Scenario(
        scenario_id=str(data["scenario_id"]),
        hardware_predictive=bool(data["hardware_predictive"]),
        requirements=Requirements(
            maximum_person_mass_kg=_measure(req, "maximum_person_mass", "kg"),
            carried_system_mass_kg=_measure(req, "carried_system_mass_allowance", "kg"),
            gravity_m_per_s2=_measure(req, "gravity", "m_per_s2"),
            required_stored_cable_per_side_m=_measure(req, "required_stored_cable_per_side", "m"),
            load_cases=cases,
        ),
        motor=Motor(
            quantity=int(motor_data["quantity"]),
            torque_constant_n_m_per_a=_measure(motor_data, "torque_constant", "N_m_per_A"),
            no_load_current_a=_measure(motor_data, "no_load_current", "A"),
            equivalent_resistance_ohm=_measure(motor_data, "equivalent_resistance", "ohm"),
            back_emf_constant_v_s_per_rad=_measure(motor_data, "back_emf_constant", "V_s_per_rad"),
            current_limit_a=_measure(motor_data, "operating_current_limit", "A"),
            speed_limit_rpm=_measure(motor_data, "speed_limit", "rpm"),
        ),
        esc=ESC(
            channel_count=int(esc_data["channel_count"]),
            current_limit_a=_measure(esc_data, "motor_current_limit_per_channel", "A"),
            min_bus_voltage_v=esc_min,
            max_bus_voltage_v=esc_max,
            modulation_utilization=_measure(esc_data, "modulation_utilization", "ratio"),
            efficiency=_measure(esc_data, "efficiency", "ratio"),
            idle_power_per_channel_w=_measure(esc_data, "idle_power_per_active_channel", "W"),
        ),
        battery=Battery(
            series_cells=int(battery_data["series_cells"]),
            min_ocv_v=_measure(battery_data, "minimum_open_circuit_voltage", "V"),
            max_ocv_v=_measure(battery_data, "maximum_open_circuit_voltage", "V"),
            resistance_ohm=_measure(battery_data, "internal_resistance", "ohm"),
            current_limit_a=_measure(battery_data, "discharge_current_limit", "A"),
        ),
        gearbox=Gearbox(
            ratio=_measure(gearbox_data, "ratio", "ratio"),
            efficiency=_measure(gearbox_data, "worst_case_motoring_efficiency", "ratio"),
            input_speed_limit_rpm=_measure(gearbox_data, "input_speed_limit", "rpm"),
            output_torque_limit_n_m=_measure(gearbox_data, "continuous_output_torque_limit", "N_m"),
        ),
        drum=Drum(
            core_radius_m=_measure(drum_data, "core_radius", "m"),
            flange_radius_m=_measure(drum_data, "flange_radius", "m"),
            usable_width_m=_measure(drum_data, "usable_width", "m"),
            packing_factor=_measure(drum_data, "packing_factor", "ratio"),
        ),
        cable=Cable(
            diameter_m=_measure(cable_data, "diameter", "m"),
            working_load_limit_n=_measure(cable_data, "working_load_limit", "N"),
            minimum_bend_radius_m=_measure(cable_data, "minimum_bend_radius", "m"),
        ),
        unresolved_exact_inputs=tuple(str(value) for value in data["unresolved_exact_inputs"]),
    )


def spool_capacity_m(scenario: Scenario) -> float:
    """Approximate level-wound capacity using discrete cable layers."""
    drum, cable = scenario.drum, scenario.cable
    radial_space = drum.flange_radius_m - drum.core_radius_m
    layers = math.floor(radial_space / cable.diameter_m)
    turns = math.floor(drum.usable_width_m / cable.diameter_m)
    raw = sum(
        turns * 2.0 * math.pi * (drum.core_radius_m + (layer + 0.5) * cable.diameter_m)
        for layer in range(layers)
    )
    return drum.packing_factor * raw


def evaluate_load_case(scenario: Scenario, case: LoadCase) -> dict[str, Any]:
    req, motor, esc = scenario.requirements, scenario.motor, scenario.esc
    gearbox, battery = scenario.gearbox, scenario.battery
    force_per_line = (
        req.moving_mass_kg
        * (req.gravity_m_per_s2 + case.upward_acceleration_m_per_s2)
        * case.transient_load_multiplier
        / case.active_lines
    )
    states: list[dict[str, float | bool | str]] = []
    total_dc_power_w = 0.0
    for label, radius in (
        ("empty_drum", scenario.drum.core_radius_m),
        ("full_drum", scenario.drum.flange_radius_m),
    ):
        motor_torque = force_per_line * radius / (gearbox.efficiency * gearbox.ratio)
        motor_current = motor.current_for_torque(motor_torque)
        motor_omega = gearbox.ratio * case.line_speed_m_per_s / radius
        motor_rpm = motor_omega * 60.0 / (2.0 * math.pi)
        motor_voltage = (
            motor.back_emf_constant_v_s_per_rad * motor_omega
            + motor.equivalent_resistance_ohm * motor_current
        )
        motor_power = motor_voltage * motor_current
        dc_power_per_line = motor_power / esc.efficiency + esc.idle_power_per_channel_w
        total_dc_power_w = max(total_dc_power_w, dc_power_per_line * case.active_lines)
        states.append(
            {
                "spool_state": label,
                "effective_radius_m": radius,
                "required_line_force_n": force_per_line,
                "required_gearbox_output_torque_n_m": force_per_line * radius,
                "required_motor_torque_n_m": motor_torque,
                "required_motor_current_a": motor_current,
                "motor_speed_rpm": motor_rpm,
                "required_motor_voltage_v": motor_voltage,
                "motor_current_ok": motor_current <= min(motor.current_limit_a, esc.current_limit_a),
                "motor_speed_ok": motor_rpm <= min(motor.speed_limit_rpm, gearbox.input_speed_limit_rpm),
                "gearbox_torque_ok": force_per_line * radius <= gearbox.output_torque_limit_n_m,
                "cable_load_ok": force_per_line <= scenario.cable.working_load_limit_n,
            }
        )
    battery_current, bus_voltage, battery_power_limited = battery.terminal_state(total_dc_power_w)
    for state in states:
        state["inverter_voltage_ok"] = float(state["required_motor_voltage_v"]) <= esc.modulation_utilization * bus_voltage
    return {
        "case": case.name,
        "active_lines": case.active_lines,
        "moving_mass_kg": req.moving_mass_kg,
        "required_force_per_line_n": force_per_line,
        "total_dc_power_w_conservative": total_dc_power_w,
        "battery_current_a": battery_current,
        "loaded_bus_voltage_v": bus_voltage,
        "battery_current_ok": not battery_power_limited and battery_current <= battery.current_limit_a,
        "states": states,
    }


def evaluate_design(scenario: Scenario) -> dict[str, Any]:
    cases = [evaluate_load_case(scenario, case) for case in scenario.requirements.load_cases]
    states = [state for case in cases for state in case["states"]]
    capacity = spool_capacity_m(scenario)
    checks = {
        "maximum_person_mass_is_at_least_120_kg": scenario.requirements.maximum_person_mass_kg >= 120.0,
        "all_load_cases_respect_motor_and_esc_current": all(bool(state["motor_current_ok"]) for state in states),
        "all_load_cases_respect_motor_and_gearbox_input_speed": all(bool(state["motor_speed_ok"]) for state in states),
        "all_load_cases_respect_gearbox_output_torque": all(bool(state["gearbox_torque_ok"]) for state in states),
        "all_load_cases_respect_candidate_cable_working_load": all(bool(state["cable_load_ok"]) for state in states),
        "all_load_cases_fit_inverter_voltage_budget_at_minimum_battery_ocv": all(bool(state["inverter_voltage_ok"]) for state in states),
        "all_load_cases_respect_candidate_battery_current": all(bool(case["battery_current_ok"]) for case in cases),
        "drum_stores_required_cable_length": capacity >= scenario.requirements.required_stored_cable_per_side_m,
        "drum_core_respects_cable_minimum_bend_radius": scenario.drum.core_radius_m >= scenario.cable.minimum_bend_radius_m,
        "battery_voltage_range_is_inside_candidate_esc_range": scenario.esc.min_bus_voltage_v <= scenario.battery.min_ocv_v < scenario.battery.max_ocv_v <= scenario.esc.max_bus_voltage_v,
        "unknown_exact_inputs_remain_explicit": len(scenario.unresolved_exact_inputs) > 0,
    }
    return {
        "scenario_id": scenario.scenario_id,
        "hardware_predictive": scenario.hardware_predictive,
        "development_checks_passed": all(checks.values()),
        "hardware_prediction_gate_passed": not scenario.unresolved_exact_inputs,
        "moving_mass_kg": scenario.requirements.moving_mass_kg,
        "spool_capacity_m": capacity,
        "checks": checks,
        "load_cases": cases,
        "unresolved_exact_inputs": list(scenario.unresolved_exact_inputs),
        "interpretation": "A pass means only that the algebraic candidate clears the declared provisional envelopes.",
    }
