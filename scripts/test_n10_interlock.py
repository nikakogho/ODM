import copy
from dataclasses import asdict,replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import n10_power_loss_probe as p,compare_n10_power_loss as c,test_n10_power_loss_compare as fixture,run_n10_interlock_campaign as campaign


class Tests(unittest.TestCase):
    def test_pilot_trip_preserves_current_motion_pressure_and_heat(self):
        _,_,state,_,_=p.service.fixture();before=asdict(state);expected=copy.deepcopy(before)
        expected['drive']['pneumatic_control']['powered']=False
        self.assertEqual(asdict(p.trip_pilot(state)),expected)

    def pair(self):
        a,b=fixture.PowerLossCompare().pair()
        for d in (a,b):
            d['case']='inverter_loss';d['fault_join']['after']['drive']['pneumatic_control']['powered']=True
            before=copy.deepcopy(d['fault_join']['after']);after=copy.deepcopy(before);after['drive']['pneumatic_control']['powered']=False
            d.update(brake_trip_delay_s=.02,brake_trip_join=dict(time_s=.82,before=before,after=after))
        return a,b

    def test_join_timing_state_and_pair_identity(self):
        a,b=self.pair();self.assertTrue(c.compare(a,b)['passed'])
        for change in ('clock','reset','missing','delay'):
            a,b=self.pair()
            if change=='clock':b['brake_trip_join']['time_s']+=.001
            elif change=='reset':b['brake_trip_join']['after']['drive']['current_A']=0.
            elif change=='missing':b['brake_trip_join']=None
            else:b['brake_trip_delay_s']=.1;b['brake_trip_join']['time_s']=.9
            with self.subTest(change=change),self.assertRaises(ValueError):c.compare(a,b)

    def test_campaign_runs_exact_declared_pairs(self):
        calls=[]
        def run(checkpoint,output,**kw):calls.append(kw);return dict(completed=True,elapsed_s=0.)
        with tempfile.TemporaryDirectory() as root,patch.object(p,'load'),patch.object(p,'run',run),patch.object(c,'run',return_value={'passed':True}):
            root=Path(root);checkpoint=root/'seed';checkpoint.write_text('synthetic')
            result=campaign.run(checkpoint,root/'campaign')
        self.assertTrue(result['passed'])
        self.assertEqual([r['brake_trip_delay_s'] for r in calls],[.02,.02,.1,.1])
        self.assertEqual([r['tolerance'] for r in calls],[1e-7,1e-8,1e-7,1e-8])

    def test_trip_is_actually_executed_at_boundary_without_state_reset(self):
        m,e,s,f,_=p.service.fixture();s=replace(s,drive=replace(s.drive,time=.4))
        saved=dict(fixed=f,length=s.drive.q[6],travel=-.1)
        def advance(mm,ee,state,dt,**kw):
            for t in kw['sample_times']:kw['on_sample'](replace(state,drive=replace(state.drive,time=float(state.drive.time+t))))
            return replace(state,drive=replace(state.drive,time=state.drive.time+dt)),dict(event=None)
        with tempfile.TemporaryDirectory() as root,patch.object(p,'load',return_value=(m,e,s,saved,'synthetic')),patch.object(p.service.stiff,'advance',advance):
            report=p.run(Path('synthetic'),Path(root)/'probe',case='inverter_loss',brake_trip_delay_s=.02,end_s=.83)
        self.assertTrue(report['completed']);c.injection(report)
        self.assertAlmostEqual(report['brake_trip_join']['time_s'],.82)
        self.assertEqual([r['kind'] for r in report['frames'] if r['kind'] in ('fault_injected','brake_trip')],['fault_injected','brake_trip'])


if __name__=='__main__':unittest.main()
