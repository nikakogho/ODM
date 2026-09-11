import unittest
from scripts.motion_brake_handover import require_quiet_history,actual_motion_quiet


def rows():return [dict(time=i*.0002,body_vertical_speed=0.,payout_speed=0.) for i in range(501)]


class HandoverEntryTests(unittest.TestCase):
    def test_horizontal_motion_cannot_hide_behind_vertical_quietness(self):
        for index in (3,4,5,7):
            y=[0.]*14;y[index]=.005
            self.assertFalse(actual_motion_quiet(y))
        self.assertTrue(actual_motion_quiet([0.]*14))

    def test_malformed_actual_state_rejected(self):
        for y in ([0.]*13,[float('nan')]*14,[[0.]*14]):
            with self.assertRaises(ValueError):actual_motion_quiet(y)

    def test_complete_quiet_window(self):require_quiet_history(rows(),.1)

    def test_motion_in_middle_rejected(self):
        for field in ('body_vertical_speed','payout_speed'):
            r=rows();r[250][field]=.006
            with self.assertRaises(ValueError):require_quiet_history(r,.1)

    def test_missing_stale_or_nonfinite_evidence_rejected(self):
        for r in (rows()[2:],rows()[:-1],rows()[::2],[],list(reversed(rows()))):
            with self.assertRaises(ValueError):require_quiet_history(r,.1)
        r=rows();r[250]['payout_speed']=float('nan')
        with self.assertRaises(ValueError):require_quiet_history(r,.1)


if __name__=='__main__':unittest.main()
