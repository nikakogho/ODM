from dataclasses import asdict,replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import continue_n10_service_cycle as a


class Tests(unittest.TestCase):
    def parent(self):return Path('work/n10-sink-healthy-v2/final.json')

    def test_source_bound_completed_state_and_reengagement_preserve_all_stores(self):
        m,e,s,cp,digest=a.load(self.parent())
        with patch.object(a.core.guards,'isolation_ready',return_value=dict(passed=True,checks={'holding':True})):
            end,check=a.reengage(m,e,s,tuple(cp['fixed']))
        self.assertTrue(check['passed']);self.assertFalse(end.drive.isolated)
        self.assertEqual(replace(end.drive,isolated=True),s.drive)
        self.assertEqual(end.modes,s.modes);self.assertEqual(end.projection_work,s.projection_work)
        self.assertEqual(end.drive.time,s.drive.time);self.assertEqual(len(digest),64)
        profile=a.source.timing.Schedule(start_s=s.drive.time,motion_duration_s=1.5,settle_s=.9)
        self.assertAlmostEqual(profile.end,8.)

    def test_faults_and_motion_do_not_silently_recover(self):
        m,e,s,cp,_=a.load(self.parent())
        for state in (replace(s,drive=replace(s.drive,bms_open=True)),replace(s,drive=replace(s.drive,inverter_state=replace(s.drive.inverter_state,powered=False)))):
            with patch.object(a.core.guards,'isolation_ready',return_value=dict(passed=True,checks={'holding':True})):
                with self.assertRaises(ValueError):a.reengage(m,e,state,tuple(cp['fixed']))
        v=list(s.drive.v);v[-1]=1.
        with patch.object(a.core.guards,'isolation_ready',return_value=dict(passed=True,checks={'holding':True})):
            with self.assertRaises(ValueError):a.reengage(m,e,replace(s,drive=replace(s.drive,v=tuple(v))),tuple(cp['fixed']))

    def test_failed_or_mismatched_parent_rejected(self):
        cp=json.loads(self.parent().read_bytes());parent=json.loads((self.parent().parent/'summary.json').read_bytes())
        with tempfile.TemporaryDirectory() as root:
            root=Path(root);path=root/'final.json';path.write_text(json.dumps(cp))
            parent['passed']=False;(root/'summary.json').write_text(json.dumps(parent))
            with self.assertRaisesRegex(ValueError,'passing parent'):a.load(path)
            parent['passed']=True;parent['final']['drive']['time']+=.01;(root/'summary.json').write_text(json.dumps(parent))
            with self.assertRaisesRegex(ValueError,'actual parent final'):a.load(path)

    def test_real_reengagement_short_continuation_energy(self):
        m,e,s,cp,_=a.load(self.parent());end,guard=a.reengage(m,e,s,tuple(cp['fixed']))
        profile=a.source.timing.Schedule(start_s=s.drive.time,motion_duration_s=1.5,settle_s=.9)
        command=lambda state:profile.force(state,length=s.drive.q[6],travel=-.4,mass=m.mechanical.hook_mass+m.mechanical.density/2,motion_authorized=False,unload_authorized=False)
        final=end;target=s.drive.time+.002;events=[];zero_count=0
        while final.drive.time<target-1e-12:
            before=final.drive.time
            final,row=a.core.stiff.advance(m,e,final,target-before,fixed=tuple(cp['fixed']),command=command,clutch_capacity=120.,brake_capacity=None,isolated=False,tolerance=1e-7,maximum_step=.001)
            self.assertLess(abs(row['energy_error_J']),1e-6)
            join=None
            if row['event']:
                self.assertEqual(row['event'],'clutch_zero_slip')
                final,join=a.core.events.transition(m,e,final,row['event'],caps=(120.,None),fixed=tuple(cp['fixed']),request=command(final.drive),isolated=False,bracket_s=1e-8)
                events.append(dict(event=row['event'],time_s=final.drive.time,join=join))
            zero_count=a.progress(before,final.drive.time,row,join,zero_count);self.assertLess(len(events),5)
        print(dict(reengagement_events=events,final_time_s=final.drive.time),flush=True)
        self.assertAlmostEqual(final.drive.time,s.drive.time+.002,delta=1e-12)
        self.assertLess(abs(a.core.h.accounted(m,final)+e.potential(final.drive.q)+cp['initial_thermal_offset_J']-cp['physical_energy_reference_J']),1e-5)

    def test_zero_time_change_requires_new_mode_and_bounded_chain(self):
        row={'event':'clutch_zero_slip'};join={'old_modes':(1,0),'new_modes':(0,0)}
        self.assertEqual(a.progress(4.,4.,row,join,0),1)
        self.assertEqual(a.progress(4.,4.01,row,None,3),0)
        for r,j,n in ((row,join,4),(row,{'old_modes':(0,0),'new_modes':(0,0)},0),({'event':None},None,0)):
            with self.assertRaises(RuntimeError):a.progress(4.,4.,r,j,n)


if __name__=='__main__':unittest.main()
