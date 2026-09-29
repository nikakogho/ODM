import unittest
from dataclasses import replace
from unittest.mock import patch
import numpy as np
from scripts import n05_supported as fixture,n09_zero_slip_join as transition


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.fixture=fixture.initial(backend='reference')

    def root(self):
        m,e,s,fixed,_=self.fixture;v=np.array(s.drive.v);v[6]=1e-13;v[-1]=v[6]/fixture.a.d.ports.radius(m.mechanical,s.drive.q[6])
        return m,e,replace(s,modes=(0,-1),drive=replace(s.drive,v=tuple(v),mode='clutch')),fixed

    def test_no_clock_or_position_hop_and_existing_clutch_remains_held(self):
        m,e,s,fixed=self.root();before=fixture.a.energy(m,e,s)
        with patch.object(transition.a.h,'project',wraps=transition.a.h.project) as used:
            result=transition.join(m,e,s,'brake_zero_slip',(120.,145.),fixed)
        self.assertEqual(used.call_args.args[2],(0,1));self.assertEqual(result.drive.time,s.drive.time)
        self.assertEqual(result.drive.q,s.drive.q);self.assertEqual(result.modes,(0,0))
        self.assertLess(abs(fixture.a.energy(m,e,result)-before),1e-8)
        for kind in ('clutch','brake'):
            self.assertLess(abs(fixture.a.d.ports.incidence(m.mechanical,np.array(result.drive.q),kind)@result.drive.v),1e-14)

    def test_insufficient_brake_is_not_forced_to_stick(self):
        m,e,s,fixed=self.root();result=transition.join(m,e,s,'brake_zero_slip',(120.,.1),fixed)
        self.assertNotEqual(result.modes[1],0);self.assertEqual(result.drive.time,s.drive.time)
        with self.assertRaises(ValueError):transition.join(m,e,s,'brake_capacity',(120.,145.),fixed)


if __name__=='__main__':unittest.main()
