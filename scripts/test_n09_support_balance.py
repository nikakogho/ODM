import unittest
import numpy as np
from scripts.n09_support_balance import external_balance as balance


class Tests(unittest.TestCase):
    def test_vertical_offset_demands_real_external_moment(self):
        r=balance([0,0,0],100,[0,-9.81,0],[.2,8,.3],[0,981,0])
        np.testing.assert_allclose(r['net_force_N'],0,atol=1e-12)
        np.testing.assert_allclose(r['net_moment_about_com_Nm'],[-294.3,0,196.2],atol=1e-12)
        self.assertAlmostEqual(np.linalg.norm(r['net_moment_about_com_Nm']),981*np.hypot(.2,.3))

    def test_translation_and_rotation_invariance_and_collinear_limit(self):
        a=np.array([.2,8,.3]);c=np.array([0.,0.,0.]);g=np.array([0.,-9.81,0.]);f=-100*g
        r=balance(c,100,g,a,f);Q=np.array([[0,0,1],[1,0,0],[0,1,0]]);shift=np.array([4,8,-2])
        t=balance(Q@c+shift,100,Q@g,Q@a+shift,Q@f)
        np.testing.assert_allclose(t['net_moment_about_com_Nm'],Q@r['net_moment_about_com_Nm'],atol=1e-10)
        np.testing.assert_allclose(balance(c,100,g,[0,8,0],f)['net_moment_about_com_Nm'],0.)


if __name__=='__main__':unittest.main()
