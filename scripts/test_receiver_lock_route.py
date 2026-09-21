"""Compare smooth locked and event-capable routes without changing the plant."""
import unittest
from dataclasses import replace
import numpy as np
from scripts import supported_carrier_person as fixture,compliant_receiver_person as receiver
from scripts import carrier_person_backend as backend,rotating_locked_core as core,phase_transition_interval as event


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ideal,y,duty,_=fixture.initial(2);reaction=fixture.join.evaluate(ideal,y,duty,(150.,0.))[1]['anchor_reaction']
        free=replace(ideal,drive=replace(ideal.drive,mechanical=replace(ideal.drive.mechanical,fixed_hook=None)))
        cls.model=receiver.Model(free,tuple(map(float,y[18:21]+reaction/1e5)));cls.initial=np.r_[y,0.];cls.initial[22]=.001;cls.initial[16]=.01
        cls.duty=duty;cls.evaluate=staticmethod(receiver.evaluator(backend.evaluator()))
    def test_nontrivial_free_terminal_short_interval_parity(self):
        m=self.model;y=self.initial.copy();n=m.base.drive_size;heat=np.r_[np.arange(n-9,n),m.base.size-1,m.size-1]
        common=dict(mechanical=m.base.drive.mechanical,heat_indices=heat,caps=(150.,150.),duty=self.duty,maximum_step=.00002,tolerance=1e-9,method='Radau')
        left,a=core.advance(m,y,.0001,evaluate=self.evaluate,clutch=True,brake=True,**common)
        right,b=event.advance(m,y,.0001,base=self.evaluate,friction_heat_indices=(n-2,n-1),modes=(0,0),**common)
        self.assertFalse(b['events']);self.assertLess(np.max(abs(left-right)),1e-7)
        self.assertLess(abs(a['energy_error']),1e-6);self.assertLess(abs(b['energy_error']),1e-6)
        self.assertLess(a['maximum_accepted_cable_closure_m'],1e-9);self.assertLess(b['accepted_closure_m'],1e-9)
        self.assertEqual(left[15],0.);self.assertEqual(left[17],0.)
        np.testing.assert_array_equal(y,self.initial)
    def test_capacity_is_not_ignored(self):
        m=self.model;n=m.base.drive_size;heat=np.r_[np.arange(n-9,n),m.base.size-1,m.size-1]
        with self.assertRaises(core.CapacityTransition):
            core.advance(m,self.initial,.0001,mechanical=m.base.drive.mechanical,evaluate=self.evaluate,heat_indices=heat,clutch=True,brake=True,caps=(1e-6,1e-6),duty=self.duty,maximum_step=.00002,tolerance=1e-9,method='Radau')


if __name__=='__main__':unittest.main()
