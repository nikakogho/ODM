import unittest
from dataclasses import replace
import numpy as np
from scripts import four_point_support as support
from scripts.test_receiver_tracking_policy import setup
from scripts import compliant_receiver_person as receiver


class Tests(unittest.TestCase):
    def test_aggregate_and_rotation_rank(self):
        _,m,_,_,_=setup();new=support.candidate(m)
        for key in ('stiffness','damping'):self.assertEqual(sum(getattr(s,key) for s in m.base.straps),sum(getattr(s,key) for s in new.base.straps))
        self.assertEqual(np.linalg.matrix_rank(support.vertical_rotation_stiffness(m)),1)
        self.assertEqual(np.linalg.matrix_rank(support.vertical_rotation_stiffness(new)),2)
        self.assertGreater(np.linalg.eigvalsh(support.vertical_rotation_stiffness(new))[0],0.)
        self.assertEqual(m.base.person,new.base.person);self.assertEqual(m.base.drive,new.base.drive)
    def test_initial_force_energy_and_derivative_parity(self):
        _,m,y,duty,_=setup();new=support.candidate(m);evaluate=receiver.evaluator()
        old_derivative,old=evaluate(m,y,duty);new_derivative,new_row=evaluate(new,y,duty)
        np.testing.assert_allclose(old_derivative,new_derivative,atol=1e-9,rtol=1e-9)
        self.assertAlmostEqual(old['accounted'],new_row['accounted'],places=9)
        self.assertAlmostEqual(sum(old['strap_loads']),sum(new_row['strap_loads']),places=9)
    def test_reject_unknown_baseline(self):
        _,m,_,_,_=setup()
        with self.assertRaises(ValueError):support.candidate(replace(m,base=replace(m.base,straps=m.base.straps[:1])))


if __name__=='__main__':unittest.main()
