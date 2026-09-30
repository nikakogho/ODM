import copy
import unittest
from scripts import verify_n10_cycle_restart as a


class Tests(unittest.TestCase):
    def pair(self):
        p=a.cycle.source.timing.Schedule(motion_duration_s=1.5,settle_s=.9)
        t=a.cycle.transfer_timing.Transfer(p,3.15,3.45)
        d=dict(passed=True,checks={'full_hold':True},failure=None,terminal=None,profile=vars(p),transfer=a.asdict(t),
            source_manifest={},parent_checkpoint_sha256='parent',physical_energy_reference_J=123.,initial_thermal_offset_J=100.,
            controller_loss_fraction=.06,end_s=t.completion)
        cp=copy.deepcopy(d);cp.update(isolated=True,completion_time_s=t.completion)
        return d,cp
    def test_actual_late_completion_not_old_schedule(self):
        d,cp=self.pair();self.assertAlmostEqual(a.validate(d,cp).completion,4.15)
        cp['completion_time_s']=4.
        with self.assertRaises(ValueError):a.validate(d,cp)
    def test_failed_or_mismatched_parent_rejected(self):
        for key in ('passed','parent_checkpoint_sha256','initial_thermal_offset_J','controller_loss_fraction'):
            d,cp=self.pair()
            if key=='passed':d[key]=False
            else:cp[key]='changed'
            with self.subTest(key=key),self.assertRaises(ValueError):a.validate(d,cp)
    def test_partial_hold_rejected(self):
        d,cp=self.pair();d['end_s']-=.1
        with self.assertRaises(ValueError):a.validate(d,cp)


if __name__=='__main__':unittest.main()
