import unittest
from scripts.run_rotating_controlled_motion import tracking_checks


def case(height=.03,speed=0.,payout=0.):
    return dict(rows=[dict(height=height,vertical_speed=speed,payout_speed=payout,command=dict(reference_height=.03))])


class ControlledGateTests(unittest.TestCase):
    def test_startup_does_not_masquerade_as_stopping_test(self):
        checks=tracking_checks(.1,[case(speed=.1,payout=.1)])
        self.assertNotIn('stopped',checks);self.assertNotIn('stopped_payout',checks)

    def test_stationary_body_does_not_hide_continuing_payout(self):
        checks=tracking_checks(.7,[case(payout=.01)])
        self.assertTrue(checks['stopped']);self.assertFalse(checks['stopped_payout'])

    def test_tracking_checks_intermediate_samples_too(self):
        trajectory=case();trajectory['rows'].insert(0,case(height=.02)['rows'][0])
        self.assertFalse(tracking_checks(.7,[trajectory])['tracks'])


if __name__=='__main__':unittest.main()
