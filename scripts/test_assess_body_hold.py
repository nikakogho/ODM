import unittest
from scripts.assess_body_hold import assess


def frames(angular=0.,captured=True):
    return [dict(time=i*.005,captured=captured,failed=False,body_motion=dict(body_linear_speeds_m_s=[0.,0.],body_angular_speeds_rad_s=[0.,angular])) for i in range(25)]


class HoldTests(unittest.TestCase):
    def test_spinning_body_and_uncaptured_cannot_hold(self):
        self.assertFalse(assess(frames(1.))['sampled_body_hold'])
        self.assertFalse(assess(frames(captured=False))['sampled_body_hold'])
        self.assertTrue(assess(frames())['sampled_body_hold'])
        data=frames();data[-1]['failed']=True
        self.assertTrue(assess(data)['sampled_body_hold']);self.assertFalse(assess(data)['final_sampled_body_hold'])

    def test_gaps_and_interruptions_break_dwell(self):
        data=frames();data[12]['failed']=True
        self.assertFalse(assess(data)['sampled_body_hold'])
        data=frames();del data[10:14]
        self.assertFalse(assess(data)['sampled_body_hold'])

    def test_reject_invalid_and_duplicate_times_cannot_invent_dwell(self):
        data=frames()
        for row in data:row['time']=0.
        self.assertFalse(assess(data)['sampled_body_hold'])
        data[1]['time']=-1.
        with self.assertRaises(ValueError):assess(data)
        with self.assertRaises(ValueError):assess(frames(),angular_limit=float('nan'))


if __name__=='__main__':unittest.main()
