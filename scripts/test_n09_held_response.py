import unittest
import numpy as np
from experiments import variational_winding as w,variational_ports as ports
from scripts import n09_held_response as held


class Tests(unittest.TestCase):
    def fixture(self):
        m=w.Model(cells=4,person_mass=120.,gravity=(0.,-9.81,0.));q,v=w.initial(m,length=5.)
        fixed=(3,4,5,m.size-5,m.size-4,m.size-3)
        # Set cable velocities explicitly; no body rotation is erased later.
        v[:]=0.;v[1]=.2
        for i in range(m.cells):v[8+3*i]=.1
        return ports.Sticking(m,q,v,brake=True,fixed=fixed)

    def test_complete_acceleration_and_brake_reaction(self):
        s=self.fixture();p=held.Prepared(s);rng=np.random.default_rng(9)
        for _ in range(4):
            z=s.q+rng.normal(0,.002,len(s.q));u=s.v+rng.normal(0,.01,len(s.v));force=rng.normal(0,2.,s.m.size)
            a,r=s.response(z,u,force,'compiled');b,t=p.response(z,u,force)
            np.testing.assert_allclose(a,b,atol=1e-8,rtol=1e-9);self.assertAlmostEqual(r['brake'],t['brake'],places=8)

    def test_guards_and_changed_reference(self):
        s=self.fixture();p=held.Prepared(s)
        with self.assertRaises(ValueError):p.response(s.q,s.v,np.zeros(2))
        s.reference[6]+=.01
        with self.assertRaises(ValueError):p.response(s.q,s.v,None)
        s=self.fixture();s.brake=False
        with self.assertRaises(ValueError):held.Prepared(s)
        s=self.fixture();s.fixed=tuple(i for i in s.fixed if i!=3)
        with self.assertRaises(ValueError):held.Prepared(s)

    def test_hook_restores_and_reference_backend_is_unchanged(self):
        original=ports.Sticking.response;s=self.fixture();force=np.zeros(s.m.size)
        a,r=original(s,s.q,s.v,force,'reference')
        with held.installed():
            b,t=s.response(s.q,s.v,force,'reference');np.testing.assert_array_equal(a,b);self.assertEqual(r,t)
            with self.assertRaises(RuntimeError):
                with held.installed():pass
        self.assertIs(ports.Sticking.response,original)
        with self.assertRaisesRegex(RuntimeError,'example'):
            with held.installed():raise RuntimeError('example')
        self.assertIs(ports.Sticking.response,original)
