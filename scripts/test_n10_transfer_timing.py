from types import SimpleNamespace
import unittest
from scripts import n10_transfer_timing as a


class Tests(unittest.TestCase):
    def fixture(self):return a.Transfer(a.Schedule(motion_duration_s=1.5,settle_s=.9))
    def test_rechecks_late_brake_without_shortening_unload_or_hold(self):
        t=self.fixture();self.assertIs(t.authorize(3.,False),t)
        t=t.authorize(3.15,True);self.assertEqual(t.unload_at_s,3.15);self.assertAlmostEqual(t.isolation_request,3.45)
        self.assertIs(t.isolate(3.3,True),t)
        t=t.isolate(3.46,True);self.assertAlmostEqual(t.completion,4.16)
        self.assertAlmostEqual(t.completion-t.isolated_at_s,.7)
    def test_ramp_uses_actual_not_scheduled_epoch(self):
        t=self.fixture().authorize(3.15,True)
        kw=dict(length=1.,travel=.4,mass=120.,motion_authorized=True)
        self.assertAlmostEqual(t.command(SimpleNamespace(time=3.15),**kw),-120*9.81)
        self.assertAlmostEqual(t.command(SimpleNamespace(time=3.3),**kw),-.5*120*9.81)
        self.assertAlmostEqual(t.command(SimpleNamespace(time=3.45),**kw),0.)
    def test_missing_brake_never_authorizes_and_late_commands_cannot_shrink_hold(self):
        t=self.fixture()
        for i in range(301,501):t=t.authorize(i/100,False)
        self.assertIsNone(t.unload_at_s);self.assertEqual(t.completion,5.)
        self.assertIsNone(t.authorize(4.01,True).unload_at_s)
        with self.assertRaises(ValueError):a.Transfer(t.profile,unload_at_s=3.15,isolated_at_s=3.3)
    def test_no_clock_reset_and_nominal_epoch_preserved(self):
        p=a.Schedule(start_s=4.,motion_duration_s=1.5,settle_s=.9);t=a.Transfer(p)
        t=t.authorize(7.,True).isolate(7.3,True)
        self.assertAlmostEqual(t.completion,8.);self.assertIs(t.authorize(7.1,True),t)


if __name__=='__main__':unittest.main()
