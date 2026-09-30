from dataclasses import replace
import unittest
import numpy as np
from work import n09_swivel_prolongated_mesh as p


class Tests(unittest.TestCase):
    def fixture(self):
        initial=p.final.old.base.probe.initial
        _,a,_,s,_,_=initial.seed(contact_cells=8,free_cells=4)
        _,b,_,_,_,_=initial.seed(contact_cells=16,free_cells=8)
        return a,b,s

    def test_identity_and_non_cable_state_preserved(self):
        a,b,s=self.fixture();self.assertEqual(p.prolongate(a,a,s),s)
        result=p.prolongate(a,b,s)
        self.assertEqual(result.drive.q[:7],s.drive.q[:7])
        self.assertEqual(result.drive.q[7+3*b.mechanical.cells:],s.drive.q[7+3*a.mechanical.cells:])
        self.assertEqual(result.drive.circuit,s.drive.circuit)
        self.assertEqual(result.drive.time,s.drive.time)
        self.assertEqual(result.drive.q[7+3*(b.mechanical.cells-1):10+3*(b.mechanical.cells-1)],s.drive.q[7+3*(a.mechanical.cells-1):10+3*(a.mechanical.cells-1)])

    def test_rejects_physical_change_and_moving_state(self):
        a,b,s=self.fixture()
        with self.assertRaises(ValueError):p.prolongate(a,replace(b,mechanical=replace(b.mechanical,ea=100.)),s)
        v=np.array(s.drive.v);v[0]=1.
        with self.assertRaises(ValueError):p.prolongate(a,b,replace(s,drive=replace(s.drive,v=tuple(v))))


if __name__=='__main__':unittest.main()
