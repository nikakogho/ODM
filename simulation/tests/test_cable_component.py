from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.cable_component import CableComponentError, load_cable_component  # noqa: E402


class CanonicalCableComponentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cable = load_cable_component(
            SIMULATION_ROOT / "components" / "cable_d12_5mm_candidate.json"
        )

    def test_reference_stiffness_is_ea_over_length(self) -> None:
        self.assertAlmostEqual(self.cable.stiffness_n_per_m(25.0), 100000.0)
        self.assertAlmostEqual(self.cable.stiffness_n_per_m(5.0), 500000.0)

    def test_short_length_regularization_is_explicit(self) -> None:
        expected = self.cable.axial_rigidity_ea_n / 0.45
        self.assertAlmostEqual(self.cable.stiffness_n_per_m(0.10), expected)
        self.assertAlmostEqual(self.cable.stiffness_n_per_m(0.45), expected)

    def test_tension_is_unilateral_and_uses_relative_speed(self) -> None:
        self.assertEqual(
            self.cable.tension_n(
                paid_length_m=8.0,
                chord_length_m=7.9,
                radial_speed_m_per_s=0.0,
                payout_speed_m_per_s=0.0,
            ),
            0.0,
        )
        tension = self.cable.tension_n(
            paid_length_m=8.0,
            chord_length_m=8.001,
            radial_speed_m_per_s=0.20,
            payout_speed_m_per_s=0.10,
        )
        self.assertAlmostEqual(tension, 312.5 + 120.0)

    def test_operating_limit_is_strength_over_design_factor(self) -> None:
        self.assertAlmostEqual(self.cable.operating_limit_n, 6864.655)

    def test_invalid_component_is_rejected(self) -> None:
        with self.assertRaises(CableComponentError):
            replace(self.cable, axial_rigidity_ea_n=1.0)


if __name__ == "__main__":
    unittest.main()
