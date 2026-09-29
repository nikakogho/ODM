import unittest
import numpy as np
from unittest.mock import patch
from scripts import n09_constraint_solve as c,n09_transport as t
from experiments import variational_ports as p


class Tests(unittest.TestCase):
    def test_exact_projection_matches_independent_dense_kkt(self):
        for n in (8,16,32):
            _,model,env,state,fixed,_=t.fixture('curved_payout',n);m=model.mechanical;q=np.array(state.drive.q);M=t.a.w.mass(m,q)
            G=np.eye(m.size)[list(fixed)];free=np.random.default_rng(n).normal(size=m.size);bias=np.zeros(m.size)
            acceleration,loads=c.project(M,free,G,bias,n)
            K=np.block([[M,-G.T],[G,np.zeros((len(G),len(G)))]])
            expected=np.linalg.solve(K,np.r_[M@free,G@bias])
            np.testing.assert_allclose(acceleration,expected[:m.size],rtol=1e-9,atol=1e-9)
            np.testing.assert_allclose(loads,expected[m.size:],rtol=1e-9,atol=1e-9)
            np.testing.assert_allclose(G@acceleration,0.,atol=1e-12)

    def test_clutch_curvature_bias_is_not_dropped(self):
        _,model,env,state,fixed,_=t.fixture('curved_payout',8);m=model.mechanical;q=np.array(state.drive.q);M=t.a.w.mass(m,q)
        G=np.vstack((p.incidence(m,q,'clutch'),np.eye(m.size)[list(fixed)]));free=np.random.default_rng(2).normal(size=m.size);bias=np.zeros(m.size);bias[-1]=.02
        a,loads=c.project(M,free,G,bias,8)
        np.testing.assert_allclose(G@a,G@bias,atol=1e-11);np.testing.assert_allclose(M@(a-free),G.T@loads,atol=1e-10)

    def test_integrated_projection_matches_dense_constraint_response(self):
        _,model,env,state,fixed,_=t.fixture('curved_payout',16);m=model.mechanical;q=np.array(state.drive.q);v=np.array(state.drive.v)
        system=p.Sticking(m,q,v,fixed=fixed);force=env(q,v)[0]
        actual=system.response(system.q,system.v,force,'compiled')
        def dense(matrix,free,G,bias,cells):
            response=np.linalg.solve(matrix,G.T);loads=np.linalg.solve(G@response,G@(bias-free))
            return free+response@loads,loads
        with patch('scripts.n09_constraint_solve.project',dense):expected=system.response(system.q,system.v,force,'compiled')
        np.testing.assert_allclose(actual[0],expected[0],rtol=1e-10,atol=1e-7)
        self.assertEqual(actual[1],expected[1])

    def test_few_cable_node_locks_use_same_exact_projection(self):
        _,model,env,state,fixed,_=t.fixture('curved_payout',16);m=model.mechanical;q=np.array(state.drive.q);v=np.zeros(m.size)
        fixed=(*fixed,*range(7+3*(m.cells-1),7+3*m.cells));system=p.Sticking(m,q,v,fixed=fixed)
        force=np.random.default_rng(64).normal(size=m.size)
        with patch('scripts.n09_constraint_solve.project',wraps=c.project) as used:actual=system.response(system.q,system.v,force,'compiled')
        self.assertEqual(used.call_count,1)
        def dense(matrix,free,G,bias,cells):
            response=np.linalg.solve(matrix,G.T);loads=np.linalg.solve(G@response,G@(bias-free));return free+response@loads,loads
        with patch('scripts.n09_constraint_solve.project',dense):expected=system.response(system.q,system.v,force,'compiled')
        np.testing.assert_allclose(actual[0],expected[0],rtol=1e-9,atol=1e-7)


if __name__=='__main__':unittest.main()
