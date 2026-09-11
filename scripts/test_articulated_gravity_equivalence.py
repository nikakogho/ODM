"""Uniform gravity must translate the free system without inventing internal loads."""
import unittest
from dataclasses import replace
import numpy as np
from scripts import test_body_environment_join as fixture,body_drive_join as drive


class GravityEquivalenceTests(unittest.TestCase):
    def test_free_fall_equivalence_with_120kg_body_and_actual_current(self):
        zero=fixture.EnvironmentJoinTests().model();zero=replace(zero,mechanical=replace(zero.mechanical,backend='compiled'));body=zero.mechanical;g=(0.,-9.81,0.);mm=replace(body.mechanical,gravity=g)
        gravity=replace(zero,mechanical=replace(body,mechanical=mm,person=replace(body.person,gravity=g),cable_environment=replace(body.cable_environment,mechanical=mm)))
        self.assertEqual(sum(s.mass for s in gravity.mechanical.person.segments),120.);a=drive.initial(zero,stretch=1.001);b=drive.initial(gravity,stretch=1.001);e0=drive.accounted(gravity,b)
        for _ in range(20):a=drive.step(zero,a,1e-5,request=-10.);b=drive.step(gravity,b,1e-5,request=-10.)
        q=np.array(a.q);v=np.array(a.v);indices=[1,*range(8,7+3*mm.cells,3),mm.size+1]
        q[indices]-=.5*9.81*a.time**2;v[indices]-=9.81*a.time
        np.testing.assert_allclose(b.q,q,atol=1e-10,rtol=0.);np.testing.assert_allclose(b.v,v,atol=1e-9,rtol=0.);np.testing.assert_allclose(a.circuit,b.circuit,atol=1e-10,rtol=0.)
        self.assertLess(abs(drive.accounted(gravity,b)-e0),1e-7)


if __name__=='__main__':unittest.main()
