import unittest
from dataclasses import replace
import numpy as np
from scripts import n09_held_block as block,n09_held_tangent as tangent,physical_increment_jacobian as jac
from work.n09_route_development import rolling_probe as probe


class Tests(unittest.TestCase):
    def test_physical_block_matches_full_rhs_and_heat_is_one_way(self):
        _,m,e,s,fixed,_=probe.fixture(8);mm=m.mechanical;v=np.asarray(s.drive.v).copy();v[mm.guide_index]=3.;v[-2]=.2
        s=replace(s,drive=replace(s.drive,v=tuple(v),circuit=(.1,50.,50.)+(0.,)*7));p=tangent.Prepared(m,e,s.drive,fixed)
        origin,rhs,finish=probe.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,_event_probe=True)
        n=rhs.coordinate_count;actual=block.evaluate(m,e,s.drive,fixed,p,False)
        expected=jac.evaluate(lambda t,z:rhs(origin+z),0.,np.zeros_like(origin),origin,1e-7)
        np.testing.assert_allclose(actual[:2*n+3],expected[:2*n+3],rtol=2e-5,atol=.5)
        self.assertLess(np.linalg.norm(actual[:2*n+3]-expected[:2*n+3])/np.linalg.norm(expected[:2*n+3]),1e-6)
        np.testing.assert_array_equal(actual[-1],0.)
        shifted=origin.copy();shifted[2*n+3:]+=1.
        np.testing.assert_array_equal(rhs(shifted)[:2*n+3],rhs(origin)[:2*n+3])
        with self.assertRaises(ValueError):block.evaluate(m,e,replace(s.drive,isolated=False),fixed,p,False)


if __name__=='__main__':unittest.main()
