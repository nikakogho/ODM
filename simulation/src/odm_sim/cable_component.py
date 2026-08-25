"""Canonical reduced cable component shared by A5B and retraction models."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any


class CableComponentError(ValueError):
    pass


def _m(data: dict[str, Any], key: str, unit: str) -> float:
    try:
        item = data[key]
        value, actual = float(item["value"]), str(item["unit"])
    except (KeyError, TypeError, ValueError) as exc:
        raise CableComponentError(f"invalid cable measurement {key!r}") from exc
    if not math.isfinite(value) or actual != unit:
        raise CableComponentError(f"{key!r} must be finite and use {unit!r}")
    return value


@dataclass(frozen=True)
class CableComponent:
    component_id: str
    source_path: Path
    diameter_m: float
    linear_density_kg_per_m: float
    minimum_breaking_strength_n: float
    operating_design_factor: float
    minimum_bend_radius_m: float
    axial_rigidity_ea_n: float
    reference_length_m: float
    reference_stiffness_n_per_m: float
    short_length_regularization_m: float
    reduced_axial_damping_n_s_per_m: float
    maximum_reduced_model_strain: float
    normal_drag_coefficient: float

    def __post_init__(self) -> None:
        values = (
            self.diameter_m,
            self.linear_density_kg_per_m,
            self.minimum_breaking_strength_n,
            self.operating_design_factor,
            self.minimum_bend_radius_m,
            self.axial_rigidity_ea_n,
            self.reference_length_m,
            self.reference_stiffness_n_per_m,
            self.short_length_regularization_m,
            self.reduced_axial_damping_n_s_per_m,
            self.maximum_reduced_model_strain,
            self.normal_drag_coefficient,
        )
        if any(value <= 0.0 for value in values):
            raise CableComponentError("canonical cable values must be positive")
        expected = self.axial_rigidity_ea_n / self.reference_length_m
        if abs(expected - self.reference_stiffness_n_per_m) > 1e-9 * expected:
            raise CableComponentError("reference stiffness must equal EA/reference length")

    @property
    def operating_limit_n(self) -> float:
        return self.minimum_breaking_strength_n / self.operating_design_factor

    def stiffness_n_per_m(self, paid_length_m: float) -> float:
        if not math.isfinite(paid_length_m) or paid_length_m <= 0.0:
            raise CableComponentError("paid length must be finite and positive")
        return self.axial_rigidity_ea_n / max(
            paid_length_m, self.short_length_regularization_m
        )

    def tension_n(
        self,
        *,
        paid_length_m: float,
        chord_length_m: float,
        radial_speed_m_per_s: float,
        payout_speed_m_per_s: float,
    ) -> float:
        if chord_length_m <= paid_length_m:
            return 0.0
        extension = chord_length_m - paid_length_m
        elastic = self.stiffness_n_per_m(paid_length_m) * extension
        damping = self.reduced_axial_damping_n_s_per_m * (
            radial_speed_m_per_s - payout_speed_m_per_s
        )
        return max(0.0, elastic + damping)


def load_cable_component(path: str | Path) -> CableComponent:
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("hardware_predictive") is not False:
        raise CableComponentError("canonical cable requires schema 1 and hardware_predictive=false")
    return CableComponent(
        component_id=str(data["component_id"]),
        source_path=source,
        diameter_m=_m(data, "diameter", "m"),
        linear_density_kg_per_m=_m(data, "linear_density", "kg_per_m"),
        minimum_breaking_strength_n=_m(data, "minimum_breaking_strength", "N"),
        operating_design_factor=_m(data, "operating_design_factor", "ratio"),
        minimum_bend_radius_m=_m(data, "minimum_bend_radius", "m"),
        axial_rigidity_ea_n=_m(data, "axial_rigidity_ea", "N"),
        reference_length_m=_m(data, "reference_length", "m"),
        reference_stiffness_n_per_m=_m(data, "reference_stiffness", "N_per_m"),
        short_length_regularization_m=_m(data, "short_length_regularization", "m"),
        reduced_axial_damping_n_s_per_m=_m(data, "reduced_axial_damping", "N_s_per_m"),
        maximum_reduced_model_strain=_m(data, "maximum_reduced_model_strain", "ratio"),
        normal_drag_coefficient=_m(data, "normal_drag_coefficient", "ratio"),
    )
