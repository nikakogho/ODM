import dataclasses
import unittest
import numpy as np
from simulation.scripts.r13_radau_rotor import AbsoluteTolerances, Model


class ToleranceTests(unittest.TestCase):
    def test_dimensioned_order_and_legacy_mapping(self):
        t=AbsoluteTolerances(1.,2.,3.,4.,5.)
        np.testing.assert_array_equal(t.vector(3),[1,1,1,2,2,2,3,4,5,5])
        np.testing.assert_array_equal(AbsoluteTolerances.legacy(1e-6).vector(1),[1e-9,1e-6,1e-9,1e-6,1e-9,1e-9])
        with self.assertRaises(dataclasses.FrozenInstanceError): t.position_m=2.

    def test_reject_invalid_scales(self):
        for field in dataclasses.fields(AbsoluteTolerances):
            for bad in (0.,-1.,float('nan'),float('inf'),True):
                values={f.name:1e-9 for f in dataclasses.fields(AbsoluteTolerances)}
                values[field.name]=bad
                with self.assertRaises(ValueError): AbsoluteTolerances(**values)

    def test_explicit_legacy_replay_and_custom_free_rotor(self):
        x=np.array([[2.,0.,0.],[2.,0.,1.]])
        model=Model(np.ones(1),np.ones(2),pinned=(0,1)); y=np.r_[x.ravel(),np.zeros(10)]
        torque=lambda t:.1
        implicit,_=model.step(y,0.,.001,torque,rtol=1e-7)
        explicit,_=model.step(y,0.,.001,torque,rtol=1e-7,absolute_tolerances=AbsoluteTolerances.legacy(1e-7))
        np.testing.assert_array_equal(implicit,explicit)
        custom=AbsoluteTolerances(1e-9,1e-5,1e-11,1e-9,1e-12)
        final,_=model.step(y,0.,.001,torque,absolute_tolerances=custom)
        self.assertAlmostEqual(final[13],.05,places=12)
        self.assertLess(abs(model.energy(final)-final[-1]-model.energy(y)),1e-12)
        with self.assertRaises(ValueError): model.step(y,0.,.001,torque,absolute_tolerances=np.ones(len(y)))


if __name__=='__main__': unittest.main()
