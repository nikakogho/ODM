import unittest
import numpy as np
from simulation.scripts import r13_proximal_rotor_step as m


class ProximalRotorTests(unittest.TestCase):
    def test_fixed_rope_single_contact_exact_coulomb_stop(self):
        x=np.array([[1.,0.,-.1],[1.,0.,.1]])
        args=(x,np.zeros_like(x),2.,np.ones(2),np.zeros(2),.5,
              np.array([[1.,0.,0.]]),np.array([.5]),np.array([100.]),.2,.1,1e-12,20)
        v,spin,heat,residual,_=m.impulse(*args)
        np.testing.assert_array_equal(v,np.zeros_like(v))
        self.assertAlmostEqual(spin,0.); self.assertAlmostEqual(heat,1.)
        self.assertLessEqual(residual,1e-12)

    def test_sliding_contact_obeys_impulse_bound(self):
        x=np.array([[1.,0.,-.1],[1.,0.,.1]])
        result=m.impulse(x,np.zeros_like(x),10.,np.ones(2),np.zeros(2),.5,
                         np.array([[1.,0.,0.]]),np.array([.5]),np.array([1.]),.2,.1,1e-12,20)
        self.assertAlmostEqual(result[1],9.96); self.assertGreater(result[2],0.)

    def test_free_rotor_constant_torque_exact_and_restart(self):
        x=np.array([[2.,0.,0.],[2.,0.,1.]])
        args=(np.ones(1),np.ones(2),.5,100.,100.,1.,.2,np.zeros_like(x),3.,.001)
        state=(x,np.zeros_like(x),0.,0.)
        for _ in range(4): state=m.step(*state,*args,pinned=(0,1))[:4]
        self.assertAlmostEqual(state[2],.5*6*.004**2)
        self.assertAlmostEqual(state[3],6*.004)
        saved=tuple(a.copy() if isinstance(a,np.ndarray) else a for a in state)
        a=m.step(*state,*args,pinned=(0,1)); b=m.step(*saved,*args,pinned=(0,1))
        for left,right in zip(a,b): np.testing.assert_array_equal(left,right)

    def test_stiff_midpoint_relaxation_is_not_l_stable(self):
        ratio=1e6
        amplification=(1-ratio/2)/(1+ratio/2)
        self.assertLess(amplification,-.999)
        self.assertLess(np.exp(-ratio),1e-100)

    def test_untrusted_warm_seed_cannot_evade_disk_or_passivity(self):
        x=np.array([[1.,0.,-.1],[1.,0.,.1]])
        args=(x,np.zeros_like(x),10.,np.ones(2),np.zeros(2),.5,
              np.array([[1.,0.,0.]]),np.array([.5]),np.array([1.]),.2,.1,1e-12,20)
        expected=m.impulse(*args)
        for warm in (np.array([[1e8,1e8,1e8]]),np.array([[0.,-1e8,0.]])):
            result=m.impulse(*args,warm)
            self.assertAlmostEqual(result[1],expected[1]); self.assertGreaterEqual(result[2],0.)


if __name__=='__main__': unittest.main()
