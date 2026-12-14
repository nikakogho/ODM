"""Check aggregate pairing and the joint dashboard controls without survey downloads."""
import json
import unittest
from scripts import fixed_joint as joint


class JointCases(unittest.TestCase):
    def test_two_batches_match_single(self):
        profiles = json.loads((joint.rig.PROJECT/'rig-profiles.json').read_bytes())['profiles']
        batches = [joint.batch(profiles[:5]), joint.batch(profiles[5:])]
        total = joint.merge(batches, len(profiles))
        self.assertEqual(total, joint.merge([joint.batch(profiles)], len(profiles)))
        with self.assertRaises(ValueError):
            joint.merge(batches, 14)
        self.assertEqual(total['standing']['pivot']['harness'], 4)
        self.assertEqual(total['standing']['trunk'], total['standing']['pivot'])
        self.assertEqual(total['step']['pivot']['gear'], 0)

    def test_survey_counts(self):
        data = json.loads((joint.rig.PROJECT/'fixed-joint.json').read_bytes())
        self.assertEqual(data['survey_revision'], joint.rig.fit_study.REVISION)
        self.assertEqual(data['n'], 5428)
        for pair in data['cases'].values():
            self.assertEqual(pair['pivot']['harness'], pair['trunk']['harness'])
            for row in pair.values():
                self.assertEqual(row['gear'] + row['harness'] - row['both'], row['any'])
                self.assertEqual(row['gearOnly'] + row['harness'], row['any'])
                self.assertEqual(row['any'] + row['neither'], data['n'])
                self.assertEqual(row['gearOnly'], 0)
                self.assertEqual(row['gearBody'], 0)
                self.assertEqual(row['gearWaist'], row['gear'])
                self.assertLessEqual(row['waistBody'], row['harness'])
        self.assertEqual(data['cases']['quarterPelvis']['pivot']['waistBody'], data['n'])
        self.assertEqual(data['cases']['quarterTorso']['pivot']['waistBody'], 783)
        for key, expected in [('standing', 3087), ('step', 1079)]:
            self.assertEqual(data['cases'][key]['trunk']['gear'], 0)
            self.assertEqual(data['cases'][key]['trunk']['harness'], expected)
