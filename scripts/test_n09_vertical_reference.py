import unittest
from dataclasses import replace
from unittest.mock import patch
import numpy as np
from scripts import n09_vertical_reference as ref,n09_supported_stress as stress
from scripts import n09_mesh_contract as mesh


class ProbeComplete(Exception):pass


class Tests(unittest.TestCase):
    def test_independent_vertical_acceleration_matches_owned_3d_equations(self):
        for cells,partition in ((2,None),(4,None),(4,mesh.outlet_refined(2,2,.15,.3,19.9))):
            _,m,e,s,fixed,_,_=stress.fixture('stop',cells,partition=partition);mm=m.mechanical
            indices=np.array([1,*[8+3*i for i in range(cells)],mm.size-7]);n=len(indices)
            system=stress.a.d.ports.Sticking(mm,np.array(s.drive.q),np.array(s.drive.v),clutch=True,brake=True,fixed=fixed)
            mapped=np.array([np.flatnonzero(system.active==i)[0] for i in indices]);nf=system.size
            def probe(fun,span,zero,**kwargs):
                for seed in (0,1,2):
                    rng=np.random.default_rng(seed);z=np.zeros_like(zero)
                    z[:n]=rng.normal(0,1e-4,n);z[n:2*n]=rng.normal(0,.001,n)
                    q=np.array(s.drive.q);v=np.array(s.drive.v);q[indices]+=z[:n];v[indices]+=z[n:2*n]
                    state=replace(s.drive,q=tuple(q),v=tuple(v))
                    origin,rhs,_=stress.a.d.interval(m,state,environment=e,fixed=fixed,isolated=True,_event_probe=True)
                    expected=rhs(origin);actual=fun(0.,z)
                    np.testing.assert_allclose(actual[n:2*n],expected[nf+mapped],atol=2e-6,rtol=1e-8)
                    self.assertAlmostEqual(actual[-1],expected[-1],delta=1e-8)
                    self.assertGreaterEqual(actual[-1],0.)
                raise ProbeComplete
            with patch.object(ref,'solve_ivp',probe),self.assertRaises(ProbeComplete):ref.run(cells,duration=.01,partition=partition)

    def test_analytic_reference_tangent_matches_directional_difference(self):
        def probe(fun,span,zero,**kwargs):
            J=kwargs['jac'](0.,zero);direction=np.random.default_rng(4).normal(size=len(zero));direction[-1]=0
            step=1e-6;measured=(fun(0.,zero+step*direction)-fun(0.,zero-step*direction))/(2*step)
            np.testing.assert_allclose(J@direction,measured,atol=1e-4,rtol=1e-7)
            raise ProbeComplete
        with patch.object(ref,'solve_ivp',probe),self.assertRaises(ProbeComplete):ref.run(4,duration=.01)

    def test_invalid_investigation_settings_rejected_before_solve(self):
        for kwargs in ({'duration':0.},{'duration':3.},{'tolerance':1e-4},{'maximum_step':.1}):
            with self.assertRaises(ValueError):ref.run(2,**kwargs)


if __name__=='__main__':unittest.main()
