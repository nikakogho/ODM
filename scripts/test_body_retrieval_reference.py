import unittest
from scripts.body_retrieval_reference import run


class BodyRetrievalTests(unittest.TestCase):
    def test_invalid_horizon_and_step_rejected(self):
        for kwargs in (dict(duration=0),dict(dt=True),dict(dt=.1),dict(duration=float('nan'))):
            with self.assertRaises(ValueError):run(**kwargs)

    def test_preloaded_initial_drive_is_not_reconstructed_as_brake_hold(self):
        r=run(duration=.0002)
        self.assertLess(r['max_energy_error'],1e-6)
        self.assertTrue(all(x['brake_capacity']==0. for x in r['commands']))
        self.assertEqual(r['trace'][-1]['modes'],(0,2))

    def test_incomplete_or_invalid_stop_profile_rejected(self):
        for kwargs in (dict(stop_at=True),dict(stop_at=.1),dict(stop_at=.3,duration=.4),dict(stop_at=.3,duration=.81),dict(stop_at=float('nan'))):
            with self.assertRaises(ValueError):run(**kwargs)


if __name__=='__main__':unittest.main()
