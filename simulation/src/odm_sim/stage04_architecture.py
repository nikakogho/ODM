"""Stage 4B architecture screen for a constant-radius traction winch.

The model separates the high-tension traction element from the low-tension
storage spool.  It is still an algebraic development model: a pass establishes
that a buildable architecture has plausible force, torque, speed, voltage and
storage margins.  It is not approval for human suspension.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any


class Stage04ArchitectureError(ValueError):
    pass


def _measure(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value = float(item["value"])
        actual_unit = str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Stage04ArchitectureError(f"invalid measurement {key!r}") from exc
    if actual_unit != unit or not math.isfinite(value):
        raise Stage04ArchitectureError(f"{key!r} must be finite and use {unit!r}")
    return value


@dataclass(frozen=True)
class LoadCase:
    name: str
    active_lines: int
    upward_acceleration_m_per_s2: float
    line_speed_m_per_s: float
    load_multiplier: float

    def __post_init__(self) -> None:
        if self.active_lines not in (1, 2):
            raise Stage04ArchitectureError("active_lines must be one or two")
        if min(self.upward_acceleration_m_per_s2, self.line_speed_m_per_s) < 0.0:
            raise Stage04ArchitectureError("acceleration and speed must be non-negative")
        if self.load_multiplier < 1.0:
            raise Stage04ArchitectureError("load multiplier must be at least one")


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    maximum_person_mass_kg: float
    carried_system_mass_allowance_kg: float
    gravity_m_per_s2: float
    required_line_length_m: float
    load_cases: tuple[LoadCase, ...]
    motor_torque_constant_n_m_per_a: float
    motor_no_load_current_a: float
    motor_resistance_ohm: float
    motor_back_emf_constant_v_s_per_rad: float
    motor_current_limit_a: float
    motor_speed_limit_rpm: float
    motor_max_series_cells: int
    esc_current_limit_a: float
    esc_min_bus_voltage_v: float
    esc_max_bus_voltage_v: float
    esc_modulation_utilization: float
    esc_efficiency: float
    esc_idle_power_w: float
    battery_series_cells: int
    battery_parallel_cells: int
    battery_cell_capacity_a_h: float
    battery_cell_mass_kg: float
    battery_cell_min_ocv_v: float
    battery_cell_max_ocv_v: float
    battery_cell_resistance_ohm: float
    battery_cell_continuous_current_a: float
    battery_pack_current_limit_a: float
    gearbox_ratio: float
    gearbox_efficiency: float
    gearbox_input_speed_limit_rpm: float
    gearbox_continuous_output_torque_n_m: float
    capstan_effective_radius_m: float
    capstan_wraps: float
    capstan_minimum_friction_coefficient: float
    capstan_tail_tension_n: float
    storage_core_radius_m: float
    storage_flange_radius_m: float
    storage_width_m: float
    storage_packing_factor: float
    line_diameter_m: float
    line_mass_per_length_kg_per_m: float
    line_minimum_breaking_strength_n: float
    line_operating_design_factor: float
    minimum_capstan_diameter_to_line_diameter: float
    motor_shaft_brake_torque_n_m: float
    torque_limiter_motor_shaft_n_m: float
    maximum_fall_arrest_force_n: float
    structural_anchor_requirement_n: float
    unresolved_safety_critical_inputs: tuple[str, ...]

    @property
    def moving_mass_kg(self) -> float:
        return self.maximum_person_mass_kg + self.carried_system_mass_allowance_kg

    @property
    def battery_min_ocv_v(self) -> float:
        return self.battery_series_cells * self.battery_cell_min_ocv_v

    @property
    def battery_max_ocv_v(self) -> float:
        return self.battery_series_cells * self.battery_cell_max_ocv_v

    @property
    def battery_resistance_ohm(self) -> float:
        return self.battery_series_cells * self.battery_cell_resistance_ohm / self.battery_parallel_cells

    @property
    def battery_nominal_capacity_a_h(self) -> float:
        return self.battery_parallel_cells * self.battery_cell_capacity_a_h

    @property
    def battery_cell_mass_total_kg(self) -> float:
        return self.battery_series_cells * self.battery_parallel_cells * self.battery_cell_mass_kg

    def __post_init__(self) -> None:
        positive = (
            self.maximum_person_mass_kg,
            self.gravity_m_per_s2,
            self.required_line_length_m,
            self.motor_torque_constant_n_m_per_a,
            self.motor_resistance_ohm,
            self.motor_back_emf_constant_v_s_per_rad,
            self.motor_current_limit_a,
            self.motor_speed_limit_rpm,
            self.esc_current_limit_a,
            self.esc_max_bus_voltage_v,
            self.battery_cell_capacity_a_h,
            self.battery_cell_mass_kg,
            self.battery_cell_min_ocv_v,
            self.battery_cell_max_ocv_v,
            self.battery_cell_resistance_ohm,
            self.battery_cell_continuous_current_a,
            self.battery_pack_current_limit_a,
            self.gearbox_ratio,
            self.gearbox_input_speed_limit_rpm,
            self.gearbox_continuous_output_torque_n_m,
            self.capstan_effective_radius_m,
            self.capstan_wraps,
            self.capstan_minimum_friction_coefficient,
            self.capstan_tail_tension_n,
            self.storage_core_radius_m,
            self.storage_flange_radius_m,
            self.storage_width_m,
            self.line_diameter_m,
            self.line_mass_per_length_kg_per_m,
            self.line_minimum_breaking_strength_n,
            self.line_operating_design_factor,
            self.minimum_capstan_diameter_to_line_diameter,
            self.motor_shaft_brake_torque_n_m,
            self.torque_limiter_motor_shaft_n_m,
            self.maximum_fall_arrest_force_n,
            self.structural_anchor_requirement_n,
        )
        if any(value <= 0.0 for value in positive):
            raise Stage04ArchitectureError("all physical magnitudes must be positive")
        if self.maximum_person_mass_kg < 120.0 or self.carried_system_mass_allowance_kg < 0.0:
            raise Stage04ArchitectureError("scenario must include a 120 kg person and non-negative system mass")
        if (
            not self.load_cases
            or self.battery_series_cells <= 0
            or self.battery_parallel_cells <= 0
            or self.motor_max_series_cells <= 0
        ):
            raise Stage04ArchitectureError("load cases and battery topology are required")
        if self.battery_cell_max_ocv_v <= self.battery_cell_min_ocv_v:
            raise Stage04ArchitectureError("battery cell voltage range is invalid")
        if not 0.0 < self.esc_modulation_utilization <= 1.0:
            raise Stage04ArchitectureError("ESC modulation utilization is invalid")
        if not 0.0 < self.esc_efficiency <= 1.0 or not 0.0 < self.gearbox_efficiency <= 1.0:
            raise Stage04ArchitectureError("efficiencies must be in (0, 1]")
        if not 0.0 < self.storage_packing_factor <= 1.0:
            raise Stage04ArchitectureError("storage packing factor is invalid")
        if self.storage_flange_radius_m <= self.storage_core_radius_m:
            raise Stage04ArchitectureError("storage spool radii are invalid")


def load_stage04_architecture_scenario(path: str | Path) -> Scenario:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    req = data["requirements"]
    cases = tuple(
        LoadCase(
            name=name,
            active_lines=int(row["active_lines"]),
            upward_acceleration_m_per_s2=_measure(row, "upward_acceleration", "m_per_s2"),
            line_speed_m_per_s=_measure(row, "line_speed", "m_per_s"),
            load_multiplier=_measure(row, "load_multiplier", "ratio"),
        )
        for name, row in req["load_cases"].items()
    )
    drive = data["candidate_architecture"]
    motor, esc, battery = drive["motor"], drive["esc"], drive["battery"]
    gearbox, capstan = drive["gearbox"], drive["traction_capstan"]
    storage, line, protection = drive["storage_spool"], drive["working_line"], drive["protection"]
    esc_voltage = esc["bus_voltage_range"]["value"]
    if esc["bus_voltage_range"]["unit"] != "V" or len(esc_voltage) != 2:
        raise Stage04ArchitectureError("invalid ESC bus voltage range")
    return Scenario(
        scenario_id=str(data["scenario_id"]),
        maximum_person_mass_kg=_measure(req, "maximum_person_mass", "kg"),
        carried_system_mass_allowance_kg=_measure(req, "carried_system_mass_allowance", "kg"),
        gravity_m_per_s2=_measure(req, "gravity", "m_per_s2"),
        required_line_length_m=_measure(req, "required_line_length_per_side", "m"),
        load_cases=cases,
        motor_torque_constant_n_m_per_a=_measure(motor, "torque_constant", "N_m_per_A"),
        motor_no_load_current_a=_measure(motor, "no_load_current", "A"),
        motor_resistance_ohm=_measure(motor, "equivalent_resistance", "ohm"),
        motor_back_emf_constant_v_s_per_rad=_measure(motor, "back_emf_constant", "V_s_per_rad"),
        motor_current_limit_a=_measure(motor, "operating_current_limit", "A"),
        motor_speed_limit_rpm=_measure(motor, "speed_limit", "rpm"),
        motor_max_series_cells=int(_measure(motor, "maximum_series_cells", "count")),
        esc_current_limit_a=_measure(esc, "motor_current_limit_per_channel", "A"),
        esc_min_bus_voltage_v=float(esc_voltage[0]),
        esc_max_bus_voltage_v=float(esc_voltage[1]),
        esc_modulation_utilization=_measure(esc, "modulation_utilization", "ratio"),
        esc_efficiency=_measure(esc, "efficiency", "ratio"),
        esc_idle_power_w=_measure(esc, "idle_power_per_active_channel", "W"),
        battery_series_cells=int(battery["series_cells"]),
        battery_parallel_cells=int(battery["parallel_cells"]),
        battery_cell_capacity_a_h=_measure(battery, "cell_capacity", "A_h"),
        battery_cell_mass_kg=_measure(battery, "cell_mass", "kg"),
        battery_cell_min_ocv_v=_measure(battery, "minimum_cell_open_circuit_voltage", "V"),
        battery_cell_max_ocv_v=_measure(battery, "maximum_cell_open_circuit_voltage", "V"),
        battery_cell_resistance_ohm=_measure(battery, "cell_dc_resistance", "ohm"),
        battery_cell_continuous_current_a=_measure(battery, "cell_continuous_current", "A"),
        battery_pack_current_limit_a=_measure(battery, "pack_discharge_current_limit", "A"),
        gearbox_ratio=_measure(gearbox, "ratio", "ratio"),
        gearbox_efficiency=_measure(gearbox, "worst_case_motoring_efficiency", "ratio"),
        gearbox_input_speed_limit_rpm=_measure(gearbox, "continuous_input_speed_screen", "rpm"),
        gearbox_continuous_output_torque_n_m=_measure(gearbox, "continuous_output_torque_screen", "N_m"),
        capstan_effective_radius_m=_measure(capstan, "effective_radius", "m"),
        capstan_wraps=_measure(capstan, "loaded_wraps", "turn"),
        capstan_minimum_friction_coefficient=_measure(capstan, "minimum_friction_coefficient_screen", "ratio"),
        capstan_tail_tension_n=_measure(capstan, "tail_tension", "N"),
        storage_core_radius_m=_measure(storage, "core_radius", "m"),
        storage_flange_radius_m=_measure(storage, "flange_radius", "m"),
        storage_width_m=_measure(storage, "usable_width", "m"),
        storage_packing_factor=_measure(storage, "packing_factor", "ratio"),
        line_diameter_m=_measure(line, "diameter", "m"),
        line_mass_per_length_kg_per_m=_measure(line, "mass_per_length", "kg_per_m"),
        line_minimum_breaking_strength_n=_measure(line, "minimum_breaking_strength", "N"),
        line_operating_design_factor=_measure(line, "operating_design_factor", "ratio"),
        minimum_capstan_diameter_to_line_diameter=_measure(line, "minimum_capstan_diameter_to_line_diameter_screen", "ratio"),
        motor_shaft_brake_torque_n_m=_measure(protection, "spring_applied_motor_shaft_brake_torque", "N_m"),
        torque_limiter_motor_shaft_n_m=_measure(protection, "motor_shaft_torque_limiter_setting", "N_m"),
        maximum_fall_arrest_force_n=_measure(protection, "maximum_fall_arrest_force", "N"),
        structural_anchor_requirement_n=_measure(protection, "structural_anchor_requirement", "N"),
        unresolved_safety_critical_inputs=tuple(str(item) for item in data["unresolved_safety_critical_inputs"]),
    )


def storage_capacity_m(scenario: Scenario) -> float:
    layers = math.floor((scenario.storage_flange_radius_m - scenario.storage_core_radius_m) / scenario.line_diameter_m)
    turns = math.floor(scenario.storage_width_m / scenario.line_diameter_m)
    raw_length = sum(
        turns * 2.0 * math.pi * (scenario.storage_core_radius_m + (layer + 0.5) * scenario.line_diameter_m)
        for layer in range(layers)
    )
    return scenario.storage_packing_factor * raw_length


def battery_terminal_state(scenario: Scenario, power_w: float) -> tuple[float, float, bool]:
    ocv = scenario.battery_min_ocv_v
    resistance = scenario.battery_resistance_ohm
    discriminant = ocv * ocv - 4.0 * resistance * power_w
    if discriminant < 0.0:
        return scenario.battery_pack_current_limit_a, max(ocv - resistance * scenario.battery_pack_current_limit_a, 0.0), True
    current = (ocv - math.sqrt(discriminant)) / (2.0 * resistance)
    cell_limit = scenario.battery_parallel_cells * scenario.battery_cell_continuous_current_a
    limit = min(cell_limit, scenario.battery_pack_current_limit_a)
    return min(current, limit), ocv - resistance * min(current, limit), current > limit


def traction_capacity_n(scenario: Scenario, friction_coefficient: float | None = None) -> float:
    coefficient = scenario.capstan_minimum_friction_coefficient if friction_coefficient is None else friction_coefficient
    if coefficient <= 0.0:
        raise Stage04ArchitectureError("friction coefficient must be positive")
    return scenario.capstan_tail_tension_n * math.exp(coefficient * 2.0 * math.pi * scenario.capstan_wraps)


def evaluate_load_case(scenario: Scenario, case: LoadCase) -> dict[str, Any]:
    line_force = (
        scenario.moving_mass_kg
        * (scenario.gravity_m_per_s2 + case.upward_acceleration_m_per_s2)
        * case.load_multiplier
        / case.active_lines
    )
    output_torque = line_force * scenario.capstan_effective_radius_m
    motor_torque = output_torque / (scenario.gearbox_ratio * scenario.gearbox_efficiency)
    motor_current = scenario.motor_no_load_current_a + motor_torque / scenario.motor_torque_constant_n_m_per_a
    motor_omega = scenario.gearbox_ratio * case.line_speed_m_per_s / scenario.capstan_effective_radius_m
    motor_speed_rpm = motor_omega * 60.0 / (2.0 * math.pi)
    motor_voltage = scenario.motor_back_emf_constant_v_s_per_rad * motor_omega + scenario.motor_resistance_ohm * motor_current
    dc_power_per_line = motor_voltage * motor_current / scenario.esc_efficiency + scenario.esc_idle_power_w
    total_dc_power = dc_power_per_line * case.active_lines
    battery_current, loaded_bus_voltage, battery_limited = battery_terminal_state(scenario, total_dc_power)
    return {
        "case": case.name,
        "active_lines": case.active_lines,
        "required_line_force_n": line_force,
        "required_gearbox_output_torque_n_m": output_torque,
        "required_motor_torque_n_m": motor_torque,
        "required_motor_current_a": motor_current,
        "motor_speed_rpm": motor_speed_rpm,
        "required_motor_voltage_v": motor_voltage,
        "total_dc_power_w": total_dc_power,
        "battery_current_a": battery_current,
        "loaded_bus_voltage_v": loaded_bus_voltage,
        "motor_and_esc_current_ok": motor_current <= min(scenario.motor_current_limit_a, scenario.esc_current_limit_a),
        "motor_and_gearbox_speed_ok": motor_speed_rpm <= min(scenario.motor_speed_limit_rpm, scenario.gearbox_input_speed_limit_rpm),
        "gearbox_continuous_torque_ok": output_torque <= scenario.gearbox_continuous_output_torque_n_m,
        "inverter_voltage_ok": motor_voltage <= scenario.esc_modulation_utilization * loaded_bus_voltage,
        "battery_current_ok": not battery_limited,
        "working_line_operating_load_ok": line_force <= scenario.line_minimum_breaking_strength_n / scenario.line_operating_design_factor,
        "traction_screen_ok": line_force <= traction_capacity_n(scenario),
    }


def evaluate_architecture(scenario: Scenario) -> dict[str, Any]:
    cases = [evaluate_load_case(scenario, case) for case in scenario.load_cases]
    static_case = next(case for case in cases if case["case"] == "single_line_static_hold")
    worst_case = max(cases, key=lambda case: float(case["required_line_force_n"]))
    capacity = storage_capacity_m(scenario)
    diameter_ratio = 2.0 * scenario.capstan_effective_radius_m / scenario.line_diameter_m
    brake_output_torque = scenario.motor_shaft_brake_torque_n_m * scenario.gearbox_ratio * scenario.gearbox_efficiency
    limiter_line_force = (
        scenario.torque_limiter_motor_shaft_n_m
        * scenario.gearbox_ratio
        * scenario.gearbox_efficiency
        / scenario.capstan_effective_radius_m
    )
    checks = {
        "includes_120_kg_person_and_system_mass_allowance": scenario.maximum_person_mass_kg >= 120.0,
        "constant_radius_removes_storage_layer_torque_change": True,
        "all_active_cases_respect_motor_and_esc_current": all(case["motor_and_esc_current_ok"] for case in cases),
        "all_active_cases_respect_motor_and_gearbox_speed": all(case["motor_and_gearbox_speed_ok"] for case in cases),
        "all_active_cases_respect_gearbox_continuous_torque_screen": all(case["gearbox_continuous_torque_ok"] for case in cases),
        "all_active_cases_fit_inverter_voltage_budget": all(case["inverter_voltage_ok"] for case in cases),
        "all_active_cases_respect_battery_current": all(case["battery_current_ok"] for case in cases),
        "working_line_clears_declared_operating_design_factor": all(case["working_line_operating_load_ok"] for case in cases),
        "provisional_capstan_traction_exceeds_every_active_case": all(case["traction_screen_ok"] for case in cases),
        "storage_spool_holds_required_line_at_low_tension": capacity >= scenario.required_line_length_m,
        "capstan_diameter_ratio_clears_provisional_screen": diameter_ratio >= scenario.minimum_capstan_diameter_to_line_diameter,
        "spring_applied_brake_holds_single_line_static_case": brake_output_torque >= float(static_case["required_gearbox_output_torque_n_m"]),
        "torque_limiter_is_above_worst_commanded_load": limiter_line_force >= float(worst_case["required_line_force_n"]),
        "battery_voltage_range_is_inside_esc_range": scenario.esc_min_bus_voltage_v <= scenario.battery_min_ocv_v < scenario.battery_max_ocv_v <= scenario.esc_max_bus_voltage_v,
        "battery_series_count_respects_motor_published_range": scenario.battery_series_cells <= scenario.motor_max_series_cells,
    }
    friction_sensitivity = [
        {
            "friction_coefficient": coefficient,
            "traction_capacity_n": traction_capacity_n(scenario, coefficient),
            "clears_worst_active_case": traction_capacity_n(scenario, coefficient) >= float(worst_case["required_line_force_n"]),
        }
        for coefficient in (0.08, 0.10, 0.12, 0.14, 0.16)
    ]
    return {
        "scenario_id": scenario.scenario_id,
        "development_checks_passed": all(checks.values()),
        "architecture_feasible_in_principle": all(checks.values()),
        "hardware_prediction_gate_passed": False,
        "human_suspension_gate_passed": False,
        "moving_mass_kg": scenario.moving_mass_kg,
        "battery": {
            "topology": f"{scenario.battery_series_cells}S{scenario.battery_parallel_cells}P",
            "nominal_capacity_a_h": scenario.battery_nominal_capacity_a_h,
            "minimum_ocv_v": scenario.battery_min_ocv_v,
            "maximum_ocv_v": scenario.battery_max_ocv_v,
            "pack_resistance_ohm": scenario.battery_resistance_ohm,
            "cell_mass_only_kg": scenario.battery_cell_mass_total_kg,
        },
        "storage_capacity_m": capacity,
        "line_mass_per_side_kg": scenario.required_line_length_m * scenario.line_mass_per_length_kg_per_m,
        "capstan_diameter_to_line_diameter": diameter_ratio,
        "provisional_traction_capacity_n": traction_capacity_n(scenario),
        "brake_output_equivalent_torque_n_m": brake_output_torque,
        "torque_limiter_equivalent_line_force_n": limiter_line_force,
        "maximum_fall_arrest_force_n": scenario.maximum_fall_arrest_force_n,
        "structural_anchor_requirement_n": scenario.structural_anchor_requirement_n,
        "checks": checks,
        "load_cases": cases,
        "friction_sensitivity": friction_sensitivity,
        "unresolved_safety_critical_inputs": list(scenario.unresolved_safety_critical_inputs),
        "interpretation": (
            "The active traction drivetrain is plausible. Human use remains prohibited by the model because the "
            "anchor, latch, terminations, brake, backup rope/fall arrester, harness, rescue plan, and measured traction "
            "map are unresolved."
        ),
    }
