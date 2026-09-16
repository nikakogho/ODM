import unittest
import numpy as np
from scripts import ideal_supported_inventory as f


class SupportedInventoryTests(unittest.TestCase):
    def test_sub_ulp_strain_is_forwarded_through_rotating_current(self):
        m,y,duty,_=f.initial(8);cells=m.mechanical.cells;base=y[24:24+3*cells].reshape(cells,3).copy();increment=np.zeros_like(base);increment[0,1]=5e-17
        np.testing.assert_array_equal(base+increment,base)
        plain,_=f.current.evaluate(m,y,duty,(1000.,0.))
        precise,row=f.current.evaluate(m,y,duty,(1000.,0.),gradient_parts=(base,increment))
        self.assertGreater(max(abs(precise-plain)),1e-9);self.assertLess(abs(row['power_residual']),1e-7)
        from scripts import ale_port_phase
        fixed,_=ale_port_phase.evaluate(m,y,duty,(1000.,0.),modes=(0,2),gradient_parts=(base,increment))
        np.testing.assert_allclose(fixed,precise,atol=1e-8,rtol=1e-10)

    def test_actual_preload_and_explicit_full_stiffness(self):
        m,y,duty,info=f.initial(8)
        self.assertEqual(m.mechanical.carrier.dry_mass,160.);self.assertEqual(m.mechanical.carrier.ea,2.5e6)
        self.assertEqual(info['initial_modes'],(0,2));self.assertLess(abs(info['phase_current_A']),100.)
        dy,row=f.current.evaluate(m,y,duty,(1000.,0.));self.assertLess(abs(row['power_residual']),1e-7)
        self.assertLess(max(abs(row['closure'])),1e-10);np.testing.assert_array_equal(dy[18:24],0.)
        self.assertLess(max(abs(dy[9:18])),.01)


if __name__=='__main__':unittest.main()
