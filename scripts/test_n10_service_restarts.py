from dataclasses import replace
from unittest.mock import patch
import unittest
from scripts import run_n10_service as service,verify_n10_service_restarts as a


class Tests(unittest.TestCase):
    def test_tail_preserves_absolute_time_and_uses_physical_step(self):
        m,env,s,fixed,_=service.fixture();s=replace(s,drive=replace(s.drive,time=2.98,isolated=True))
        calls=[]
        def advance(mm,ee,ss,dt,**kwargs):
            calls.append((ss.drive.time,dt,kwargs))
            self.assertIs(mm,m);self.assertIs(ee,env)
            self.assertEqual(kwargs['command'](ss.drive),0.)
            return replace(ss,drive=replace(ss.drive,time=ss.drive.time+dt)),dict(event=None,energy_error_J=0.)
        with patch.object(service.stiff,'advance',advance):end,row=a.held_tail(m,env,s,fixed,1e-7)
        self.assertAlmostEqual(end.drive.time,3.,delta=1e-14);self.assertEqual(len(calls),2);self.assertEqual(row['start_s'],2.98)
        self.assertTrue(all(c[2]['isolated'] and c[2]['clutch_capacity']==0. for c in calls))

    def test_invalid_checkpoint_and_no_progress_rejected(self):
        m,env,s,fixed,_=service.fixture()
        with self.assertRaises(ValueError):a.held_tail(m,env,s,fixed,1e-7)
        s=replace(s,drive=replace(s.drive,time=2.9,isolated=True))
        with patch.object(service.stiff,'advance',return_value=(s,dict(event=None,energy_error_J=0.))):
            with self.assertRaises(RuntimeError):a.held_tail(m,env,s,fixed,1e-7)


if __name__=='__main__':unittest.main()
