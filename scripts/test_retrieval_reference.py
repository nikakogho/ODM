import unittest
from scripts.retrieval_reference import run


class RetrievalTests(unittest.TestCase):
    def test_invalid_intervals_rejected(self):
        for kwargs in (dict(duration=0),dict(dt=0),dict(dt=.1),dict(duration=1),dict(dt=True)):
            with self.assertRaises(ValueError):run(**kwargs)

    def test_short_preloaded_drive_conserves_and_stays_connected(self):
        r=run(duration=.0002)
        self.assertLess(r['max_energy_error'],1e-6)
        self.assertEqual(r['trace'][-1]['modes'],(0,2))
        self.assertGreater(r['trace'][-1]['bus'],42.)


if __name__=='__main__':unittest.main()
