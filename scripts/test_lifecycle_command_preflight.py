import unittest
from unittest.mock import patch
from scripts import motion_lifecycle as life


class CommandPreflightTests(unittest.TestCase):
    def test_impossible_two_fine_cycles_rejected_before_physics(self):
        with patch.object(life.motion,'run') as run:
            for duration in (.5,.6,.7,.8):
                with self.assertRaisesRegex(ValueError,'minimum command count'):
                    life.begin(duration=duration,stop_at=.2,dt=.0001,cycles=2)
            run.assert_not_called()

    def test_previously_verified_configuration_still_fits_lower_bound(self):
        for cycles,dt in ((1,.0001),(1,.0002),(2,.0002)):
            life.config_check(dict(duration=.7,stop_at=.3,dt=dt,tolerance=1e-8,
                phase_step_scale=1.,cycles=cycles,observation_mode='exact'))


if __name__=='__main__':unittest.main()
