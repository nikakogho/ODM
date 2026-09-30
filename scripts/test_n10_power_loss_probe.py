from dataclasses import asdict,replace
import unittest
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


if __name__=='__main__':unittest.main()
