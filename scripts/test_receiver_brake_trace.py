import unittest
import copy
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

    def test_delayed_trace_requires_free_prefix_and_activation(self):
        r=sample();template=copy.deepcopy(r['samples'][0]);r['samples']=[]
        for i in range(16):
            row=copy.deepcopy(template);row['time']=1.5+.005*(i+1);row['modes']=[0,2] if i<8 else [0,0];r['samples'].append(row)
        r['events']=[dict(kind='command',time=1.54,before=[0,2],after=[0,1],capacities=[150.,0.],projection_work=0.)]
        timing=dict(duration=.08,profile=audit.Profile(delay_s=.04,rise_s=.04))
        self.assertTrue(audit.inspect(r,r['initial'],2,**timing)['reel_locked'])
        for mutation in ('mode','heat','command','clock','event_nan'):
            bad=copy.deepcopy(r)
            if mutation=='mode':bad['samples'][0]['modes']=[0,0]
            if mutation=='heat':bad['samples'][0]['physical'][47]=.01
            if mutation=='command':bad['events']=[]
            if mutation=='clock':bad['events'][0]['time']=1.535
            if mutation=='event_nan':bad['events'][0]['time']=float('nan')
            with self.assertRaises(ValueError):audit.inspect(bad,bad['initial'],2,**timing)

    def test_incomplete_or_invalid_declared_duration_rejected(self):
        r=sample()
        for duration in (.08,float('nan'),True):
            with self.assertRaises(ValueError):audit.inspect(r,r['initial'],2,duration=duration)


if __name__=='__main__':unittest.main()
