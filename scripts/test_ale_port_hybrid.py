import unittest
from dataclasses import replace
import numpy as np
from scripts import ale_port_hybrid as h
from scripts.test_carrier_current_join import fixture


class HybridTests(unittest.TestCase):
    def test_arrest_then_holds_and_continues(self):
        m=fixture();s=h.initial(m,speed=.01,gradient=(1.,0.,0.));end,row=h.advance(m,s,.003,caps=(0.,1.),maximum_step=2e-5)
        self.assertEqual(end.modes,(2,0));self.assertEqual(len(end.events),1);self.assertEqual(end.events[0]['kind'],'zero_slip');self.assertEqual(end.physical[15],0.)
        continued,report=h.advance(m,end,.0002,caps=(0.,1.));self.assertEqual(len(continued.events),1);self.assertEqual(continued.physical[6],end.physical[6])
        self.assertLess(abs(row['energy_error']),2e-7);self.assertLess(abs(report['energy_error']),2e-7)

    def test_reject_corrupt_event_state(self):
        m=fixture();s=h.initial(m)
        with self.assertRaises(ValueError):h.validate(m,replace(s,events=({},)))
        with self.assertRaises(ValueError):h.validate(m,replace(s,controls=(0.,0.,0.,1,False,False)))

    def test_capacity_release_continues_without_relocking(self):
        m=fixture();s=h.initial(m,speed=0.)
        end,row=h.advance(m,s,.005,caps=(100.,.12),duty=.05,maximum_step=2e-5)
        self.assertEqual(len(end.events),1);self.assertEqual(end.events[0]['kind'],'capacity')
        self.assertEqual(end.modes,(0,1));self.assertGreater(end.physical[15],0.)
        self.assertLess(abs(row['energy_error']),2e-7)


if __name__=='__main__':unittest.main()
