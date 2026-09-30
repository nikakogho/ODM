from dataclasses import asdict,replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import n10_power_loss_probe as probe,run_n10_service as service


class PowerLoss(unittest.TestCase):
    def test_only_supply_flags_change(self):
        _,_,s,_,_=service.fixture()
        s=replace(s,drive=replace(s.drive,time=.8,pneumatic_control=service.pneu.Control(release=True)))
        for case in probe.CASES:
            with self.subTest(case=case):
                new=probe.inject(s,case);a=asdict(s);b=asdict(new)
                a['drive']['pneumatic_control']['powered']=case not in ('pilot_loss','combined_loss')
                a['drive']['inverter_state']['powered']=case not in ('inverter_loss','combined_loss')
                self.assertEqual(a,b)
                self.assertFalse(new.drive.isolated)
                self.assertTrue(new.drive.pneumatic_control.release)

    def test_control_is_exact_noop(self):
        _,_,s,_,_=service.fixture();self.assertEqual(s,probe.inject(s,'control'))

    def test_bad_case_rejected(self):
        _,_,s,_,_=service.fixture()
        with self.assertRaises(ValueError):probe.inject(s,'silent_isolation')

    def test_diagnostic_samples_are_requested_at_actual_common_times(self):
        # Synthetic orchestration test only; not a physics receipt.
        m,env,s,fixed,_=service.fixture();s=replace(s,drive=replace(s.drive,time=.4))
        saved=dict(fixed=fixed,length=s.drive.q[6],travel=-.1)
        def advance(mm,ee,state,dt,**kwargs):
            for t in kwargs['sample_times']:
                kwargs['on_sample'](replace(state,drive=replace(state.drive,time=float(state.drive.time+t))))
            return replace(state,drive=replace(state.drive,time=state.drive.time+dt)),dict(event=None)
        with tempfile.TemporaryDirectory() as tmp,patch.object(probe,'load',return_value=(m,env,s,saved,'synthetic')),patch.object(service.stiff,'advance',advance):
            result=probe.run(Path('synthetic'),Path(tmp)/'out',case='combined_loss',end_s=.81)
        self.assertTrue(result['complete_samples']);self.assertTrue(result['completed'])
        self.assertEqual(len(result['samples']),42)
        self.assertAlmostEqual(result['fault_join']['time_s'],.8)
        self.assertFalse(result['hardware_safe'])


if __name__=='__main__':unittest.main()
