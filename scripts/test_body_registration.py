"""Static checks on recorded values. No settling, fit or climb is repeated."""
from hashlib import sha256
import json
import unittest

from scripts import body_registration as r


class Crossed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((r.ROOT/'project/body-registration.json').read_bytes())
        cls.cases = cls.data['cases']

    def test_hash_gate(self):
        report = dict(ready=True, audit={'speed':.001})
        expected = r.digest(report)
        r.require_match(report,expected)
        report['audit']['speed'] += 1e-14
        with self.assertRaises(ValueError):
            r.require_match(report,expected)
        report['ready'] = False
        with self.assertRaises(ValueError):
            r.require_match(report,r.digest(report))

    def test_archive(self):
        for path, expected in self.data['hashes'].items():
            self.assertEqual(sha256((r.ROOT/path).read_bytes()).hexdigest(),expected)
        archive = json.loads(r.source.BALANCE.read_bytes())
        self.assertEqual([(c['kg'],c['prepared']) for c in self.cases],
                         [(110,.50),(110,.55),(120,.50),(120,.55)])
        for c in self.cases:
            key = 'changed' if c['prepared']==.55 else 'reference'
            for trial in archive['rows']:
                if trial['kg']==c['kg']:
                    self.assertEqual(c['initialization_hash'], trial[key]['initialization_hash'])
            for k in ('linear_acceleration','angular_acceleration'):
                self.assertLess(c['active_initial'][k], .05)

    def test_independent_geometry(self):
        replay = r.source.study.span_replay
        law = replay.contact_law()
        for c in self.cases:
            self.assertEqual([e['registration'] for e in c['comparisons']], [.5,.55])
            for x in c['comparisons']:
                reg, = [q for q in self.cases if q['kg']==c['kg'] and q['prepared']==x['registration']]
                points = replay.contacts(c['body_state_26'],reg['own_local_tips_m'],law)
                loads = [p[1] for p in points]
                self.assertEqual(loads,x['loads_N'])
                err = x['residual']
                self.assertAlmostEqual(sum(loads)-c['target_N'],err['normal_error_N'],places=9)
                pitch = sum((c['centre_m'][1]-p[0][1])*p[1] for p in points)
                self.assertAlmostEqual(pitch-c['target_pitch_Nm'],err['pitch_error_Nm'],places=9)
                self.assertEqual(err['share'],min(loads)/sum(loads) if sum(loads) else 0)
                same = c['prepared']==x['registration']
                self.assertEqual(x['accepted'],same)
                self.assertEqual(err['max_wrench_error_si'] <= 1e-7,same)
                if not same and c['prepared']==.50:
                    self.assertEqual(loads,[0.,0.])
                elif not same:
                    self.assertGreater(min(loads),0)
                    expected = 392.39 if c['kg']==110 else 337.58
                    self.assertAlmostEqual(err['normal_error_N'],expected,places=2)
                for k in ('linear_acceleration','angular_acceleration'):
                    self.assertEqual(x['initial_derivative'][k] <= .05,same)


if __name__ == '__main__':
    unittest.main()
