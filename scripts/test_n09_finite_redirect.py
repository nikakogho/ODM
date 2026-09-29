import unittest
import numpy as np
from scipy.spatial.transform import Rotation
from scripts import n09_finite_redirect as f,n09_single_layer_route as single


class Tests(unittest.TestCase):
    def test_tangent_radius_continuity_and_rigid_covariance(self):
        rng=np.random.default_rng(3402)
        for _ in range(100):
            turn=rng.uniform(.1,2.5);a=np.array([1.,0.,0.]);b=np.array([np.cos(turn),np.sin(turn),0.]);V=np.zeros(3)
            r=f.fillet(V,a,b,.03,1.,1.)
            for key,d in [('entry',a),('exit',b)]:
                arm=r[key]-r['center'];self.assertAlmostEqual(np.linalg.norm(arm),.03,places=12)
                self.assertAlmostEqual(arm@d,0.,places=12)
                np.testing.assert_allclose(np.cross(r['axis'],arm/.03),d,atol=1e-12)
            Q=Rotation.random(random_state=rng).as_matrix();T=rng.normal(size=3);z=f.fillet(T,Q@a,Q@b,.03,1.,1.)
            for key in ('entry','exit','center'):np.testing.assert_allclose(z[key],Q@r[key]+T,atol=1e-12)
            np.testing.assert_allclose(z['axis'],Q@r['axis'],atol=1e-12)
            self.assertAlmostEqual(z['path_length_m'],r['path_length_m'],places=12)

    def test_finite_route_work_includes_actual_carriage_path(self):
        route=single.Route()
        for S in np.linspace(2.,18.,50):
            row=f.winding(route,S,tension=1630.);work=f.work_check(route,S,tension=1630.)
            self.assertLess(abs(work['virtual_work_residual_Nm']),2e-7)
            self.assertGreater(row['external_m'],0.)
            torque=np.cross(row['entry']-row['center'],-(row['vertex']-row['pickup'])/np.linalg.norm(row['vertex']-row['pickup']))
            torque+=np.cross(row['exit']-row['center'],(row['outlet']-row['vertex'])/np.linalg.norm(row['outlet']-row['vertex']))
            np.testing.assert_allclose(torque,0.,atol=1e-12)

    def test_invalid_or_impossible_finite_sheave_rejects(self):
        with self.assertRaises(ValueError):f.fillet([0,0,0],[1,0,0],[0,1,0],.1,.05,1.)
        with self.assertRaises(ValueError):f.fillet([0,0,0],[1,0,0],[1,0,0],.1,1.,1.)


if __name__=='__main__':unittest.main()
