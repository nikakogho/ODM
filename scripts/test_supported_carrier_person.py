import unittest
import numpy as np
from scripts import supported_carrier_person as fixture


class SupportedPersonTests(unittest.TestCase):
    def test_actual_strap_loads_support_person_without_double_mass(self):
        m,y,duty,info=fixture.initial(8)
        self.assertEqual(m.drive.mechanical.carrier.dry_mass,40.)
        self.assertEqual(sum(s.mass for s in m.person.segments),120.)
        np.testing.assert_allclose(info['strap_loads'],[588.6,588.6],atol=1e-10)
        np.testing.assert_allclose(info['person_acceleration'],0.,atol=1e-10)
        self.assertLess(np.linalg.norm(info['carrier_acceleration'][:3]),.02)
        self.assertEqual(info['modes'],(0,2))
        self.assertLess(abs(info['phase_current_A']),100.)

    def test_compliance_changes_rest_length_not_supported_weight(self):
        _,_,_,a=fixture.initial(8,strap_stiffness=20000.)
        _,_,_,b=fixture.initial(8,strap_stiffness=40000.)
        self.assertAlmostEqual(a['initial_extension_m'],2*b['initial_extension_m'])
        np.testing.assert_allclose(a['strap_loads'],b['strap_loads'],atol=1e-10)
        for stiffness in (0.,float('nan'),True):
            with self.assertRaises(ValueError):fixture.initial(8,strap_stiffness=stiffness)


if __name__=='__main__':unittest.main()
