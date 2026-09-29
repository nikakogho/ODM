import unittest
from dataclasses import replace
import numpy as np
from scripts import n09_driven_held_block as block,n09_held_tangent as tangent,physical_increment_jacobian as jac
from work.n09_route_development import rolling_probe as probe


class Tests(unittest.TestCase):
    def test_live_controller_block_and_electrical_fast_path_match_full_rhs(self):
        _,m,e,s,fixed,_=probe.fixture(8);mm=m.mechanical
        v=np.asarray(s.drive.v).copy();v[mm.guide_index]=3.;v[-2]=.2
        s=replace(s,drive=replace(s.drive,v=tuple(v),isolated=False,circuit=(.1,50.,50.)+(0.,)*7))
        origin,rhs,finish=probe.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=False,_event_probe=True)
        p=tangent.Prepared(m,e,s.drive,fixed);n=rhs.coordinate_count
        command=lambda d:-500.-40*d.q[1]+2*d.v[1]
        full=lambda t,z:rhs(origin+z,request_override=command(finish(origin+z,t,check=False)))
        rates=lambda t,z:rhs.electrical_rates(origin+z,request_override=command(finish(origin+z,t,check=False)))
        rng=np.random.default_rng(193)
        for _ in range(6):
            z=rng.normal(0,1e-7,len(origin))
            np.testing.assert_array_equal(rates(.1,z),full(.1,z)[2*n:2*n+10])
        J=block.evaluate(m,e,s.drive,fixed,p,0.,np.zeros_like(origin),origin,rates,1e-7)
        expected=jac.evaluate(full,0.,np.zeros_like(origin),origin,1e-7)
        np.testing.assert_allclose(J[:2*n+3],expected[:2*n+3],rtol=2e-5,atol=.5)
        self.assertLess(np.linalg.norm(J[:2*n+3]-expected[:2*n+3])/np.linalg.norm(expected[:2*n+3]),1e-6)
        np.testing.assert_array_equal(J[-1],0.)
        changed=origin.copy();changed[2*n+3:]+=1.
        np.testing.assert_array_equal(rhs(changed)[:2*n+3],rhs(origin)[:2*n+3])
        with self.assertRaises(ValueError):block.evaluate(m,e,replace(s.drive,mode='free'),fixed,p,0.,np.zeros_like(origin),origin,rates)


if __name__=='__main__':unittest.main()
