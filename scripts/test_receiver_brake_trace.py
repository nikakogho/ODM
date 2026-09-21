import unittest
import numpy as np
from scripts import receiver_brake_trace as audit


def sample():
    y=np.zeros(68);y[57]=.002
    return dict(initial=y.tolist(),events=[],projection_work=0.,samples=[dict(time=1.505+.005*i,physical=y.tolist(),modes=[0,0],person_speed=.002,equipment_speed=0.,payout_speed=0.) for i in range(10)])


class Tests(unittest.TestCase):
    def test_reel_stop_does_not_imply_body_stop(self):
        r=sample();report=audit.inspect(r,r['initial'],2);self.assertTrue(report['reel_locked']);self.assertFalse(report['whole_body_quiet'])
    def test_hidden_motion_and_clock_rejected(self):
        for change in ('speed','clock','heat','projection','nan_clock','nan_projection','nan_event'):
            r=sample()
            if change=='speed':r['samples'][3]['person_speed']=0.
            if change=='clock':r['samples'][3]['time']=0.
            if change=='heat':r['samples'][3]['physical'][-1]=1.
            if change=='projection':r['projection_work']=.001
            if change=='nan_clock':r['samples'][3]['time']=float('nan')
            if change=='nan_projection':r['projection_work']=float('nan')
            if change=='nan_event':r['events']=[dict(projection_work=float('nan'))]
            with self.assertRaises(ValueError):audit.inspect(r,r['initial'],2)


if __name__=='__main__':unittest.main()
