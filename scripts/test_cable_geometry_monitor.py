import unittest
from dataclasses import replace
import numpy as np
from scripts import cable_geometry_monitor as monitor
from scripts.test_carrier_current_join import fixture


class GeometryTests(unittest.TestCase):
    def test_compatible_state_and_off_manifold_jacobian_probe(self):
        m=fixture().mechanical;y=monitor.cable.initial(m)
        np.testing.assert_allclose(monitor.error(m,y),0.,atol=1e-15)
        probe=y.copy();probe[0]+=1e-6
        self.assertAlmostEqual(monitor.error(m,probe)[0],-1e-6)
        np.testing.assert_allclose(monitor.error(m,y),0.,atol=1e-15)

    def test_off_center_rotation_and_closure_match_force_report(self):
        m=fixture().mechanical;m=replace(m,carrier=replace(m.carrier,outlet=(.1,.02,.03)))
        y=monitor.cable.initial(m);y[3:6]=(.1,.02,-.03)
        expected=monitor.cable.evaluate(m,y)[1]['closure']
        np.testing.assert_allclose(monitor.error(m,y),expected,atol=1e-15)
        with self.assertRaises(ValueError):monitor.error(m,y[:20])


if __name__=='__main__':unittest.main()
