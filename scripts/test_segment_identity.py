"""Cross-check matched starts against the signed comparison receipts without re-running motion."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

from scripts import segment_identity as model


def load(name):
    return json.loads((model.middle.PROJECT/(name+'.json')).read_bytes())


class Identity(unittest.TestCase):
    def test_matched_initializations(self):
        result = load('segment-identity')
        self.assertEqual(result['protocol'], model.PLAN)
        for module in (model, model.inputs, model.primary):
            file = Path(module.__file__)
            self.assertEqual(result['sources'][file.name], sha256(file.read_bytes()).hexdigest())
        self.assertEqual([g['kg'] for g in result['groups']], [60, 110, 120])
        for group, name in zip(result['groups'], ['light', 'middle', 'reverse'], strict=True):
            kg = group['kg']
            quiet = [r for r in load('carried-'+name)['rows'] if r['sign'] == 0]
            self.assertEqual(len(quiet), 6)
            self.assertEqual([p['gear_lower'] for p in group['pairs']], [.40, .50])
            starts = {.45: (group['control_input_hash'], group['control_initialization_hash'])}
            for pair in group['pairs']:
                gear, f = pair['equipment_kg'], pair['gear_lower']
                self.assertEqual((kg, gear), (pair['kg'], 62.14300191))
                self.assertEqual(pair['lower_kg'], kg*.55 + gear*f)
                self.assertAlmostEqual(pair['lower_kg']+pair['upper_kg'], kg+gear, places=12)
                self.assertAlmostEqual(pair['lower_kg'], kg*pair['alternative_person_lower']+gear*.45, places=12)
                self.assertFalse(pair['state_matches_control'])
                self.assertEqual(pair['same'], dict(scenario=True, state=True, eyes=True, report=True))
                for key in ('input_hash', 'initialization_hash'):
                    self.assertNotEqual(pair[key], pair['alternative_'+key])
                starts[f] = pair['input_hash'], pair['initialization_hash']
            for row in quiet:
                self.assertEqual(starts[row['lower']], (row['input_hash'], row['initialization_hash']))

    def test_impossible_allocation(self):
        with self.assertRaises(ValueError):
            model.equivalent(dict(person=dict(mass_kg=1, lower_fraction=.55),
                                  equipment=dict(mass_kg=100, lower_fraction=.4)))
