"""Archive and negative controls for the virtual start comparison."""
import json
import unittest

from scripts import contact_start as model


class StartChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = model.report()
        cls.cases = {r['kg']: r['results'] for r in cls.result['cases']}

    def test_replay(self):
        self.assertEqual(self.result, json.loads((model.STUDY/'summary.json').read_bytes()))
        self.assertEqual(list(self.cases), list(range(60,121,10)))
        self.assertTrue(all(r['calibrated']['matched'] for r in self.cases.values()))

    def test_translation_recovers_normal_but_changes_balance(self):
        for kg, case in self.cases.items():
            f = case['translated']
            self.assertLess(abs(f['normal_error_N']), 1e-7)
            self.assertGreater(f['share'], .1)
            self.assertEqual(f['matched'], kg == 90)
            if kg != 90:
                self.assertGreater(abs(f['pitch_error_Nm']), 7.)

    def test_shared_contact_loss_and_interpolation(self):
        self.assertEqual([sum(r['shared']['lost']) for r in self.cases.values()], [0,0,0,0,1,2,2])
        for kg, case in self.cases.items():
            self.assertEqual(case['shared']['matched'], kg == 90)
            self.assertEqual(case['linear']['matched'], kg in [60,120])
        self.assertAlmostEqual(self.cases[90]['linear']['normal_error_N'],134.74,delta=.01)

    def test_translation_preserves_relative_geometry(self):
        v = model.V
        s = model.scenario()
        runs = json.loads(model.REPLAY.read_bytes())['runs']
        _, _, tips = model.initial(runs[3], s)
        for r in runs:
            kin, target, _ = model.initial(r, s)
            pair = model.shifted(s, kin, tips, target.normal_n)
            for i in (0,1):
                delta = v.rotate(kin['ql'], v.sub(pair[i], tips[i]))
                self.assertLess(abs(delta[0])+abs(delta[1]),1e-12)
            self.assertLess(v.norm(v.sub(v.sub(*pair), v.sub(*tips))),1e-12)
