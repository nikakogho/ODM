from dataclasses import replace
import unittest
from unittest.mock import patch
from scripts import verify_n10_sink_restart as a


class Tests(unittest.TestCase):
    def test_tail_keeps_absolute_clock_all_state_and_current_phase(self):
        m,e,s,f,_=a.service.fixture('full_hot_dump');s=replace(s,drive=replace(s.drive,time=3.98,isolated=True))
        calls=[]
        def step(mm,ee,state,dt,**kw):
            self.assertEqual(mm,m);self.assertEqual(ee,e);calls.append(kw)
            self.assertEqual(kw['command'](state.drive),0.)
            return replace(state,drive=replace(state.drive,time=state.drive.time+dt)),dict(event=None,energy_error_J=0.)
        with patch.object(a.service.core.stiff,'advance',step):end,r=a.tail(m,e,s,end_s=4.,fixed=f,tolerance=1e-7)
        self.assertEqual(len(calls),2);self.assertAlmostEqual(end.drive.time,4.)
        self.assertEqual(replace(end.drive,time=s.drive.time),s.drive)
        self.assertTrue(all(x['isolated'] and x['clutch_capacity']==0. for x in calls))
        self.assertEqual(r['start_s'],3.98)

    def test_invalid_no_progress_energy_and_unexpected_event(self):
        m,e,s,f,_=a.service.fixture('healthy')
        with self.assertRaises(ValueError):a.tail(m,e,s,end_s=4.,fixed=f,tolerance=1e-7)
        s=replace(s,drive=replace(s.drive,time=3.99,isolated=True))
        for event,energy,progress in ((None,0.,False),(None,.1,True),('bus_overvoltage',0.,True)):
            end=replace(s,drive=replace(s.drive,time=4.)) if progress else s
            with patch.object(a.service.core.stiff,'advance',return_value=(end,dict(event=event,energy_error_J=energy))):
                with self.assertRaises((ValueError,RuntimeError)):a.tail(m,e,s,end_s=4.,fixed=f,tolerance=1e-7)


if __name__=='__main__':unittest.main()
