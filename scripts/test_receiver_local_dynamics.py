import unittest
from dataclasses import replace
import numpy as np
from scripts import receiver_local_dynamics as local
from scripts import supported_carrier_person as fixture,compliant_receiver_person as receiver


class Tests(unittest.TestCase):
    def test_linear_oracle(self):
        a=np.array([[0.,1.],[-4.,-.3]])
        for step in (1e-5,1e-6,1e-7):
            np.testing.assert_allclose(local.jacobian(lambda x:a@x+2.,[1.,20.],step),a,atol=1e-8)
    def test_invalid(self):
        for step in (0.,float('nan'),1.):
            with self.assertRaises(ValueError):local.jacobian(lambda x:x,[1.],step)
    def test_exact_lock_and_ledgers(self):
        base,y,_,_=fixture.initial(2)
        base=replace(base,drive=replace(base.drive,mechanical=replace(base.drive.mechanical,fixed_hook=None)))
        model=receiver.Model(base,tuple(map(float,y[18:21]+[0.,.02,0.])));state=np.r_[y,0.];seen=[]
        def evaluate(m,z,duty):
            seen.append(z.copy());return np.zeros_like(z),{}
        rhs,origin=local.operator(model,state,evaluate,lambda t,z:0.,0.)
        rhs(np.zeros_like(origin));rhs(np.ones_like(origin)*1e-8)
        heat=np.r_[np.arange(base.drive_size-9,base.drive_size),base.size-1,model.size-1]
        for z in seen:np.testing.assert_array_equal(z[heat],state[heat])
        np.testing.assert_array_equal(state,np.r_[y,0.])
        self.assertEqual(len(origin),model.size-len(heat)-2)


if __name__=='__main__':unittest.main()
