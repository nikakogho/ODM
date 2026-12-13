"""Offline aggregation controls for the paired fit drawing comparison."""
import json
import unittest

from scripts import fit_sweep as audit


class Controls(unittest.TestCase):
    def test_nested_count_reduction(self):
        result = {}
        audit.add(result, {'count': 1, 'group': {'A': 1}, 'extra': {}})
        audit.add(result, {'count': 3, 'group': {'A': 2, 'B': 1}})
        self.assertEqual(result, {'count': 4, 'group': {'A': 3, 'B': 1}, 'extra': {}})
        for invalid in [-1, True, 'sensitive', 0.5, [1, 2]]:
            with self.assertRaises(ValueError):
                audit.add({}, {'group': invalid})

    def test_stdio_and_missing_results(self):
        row = dict(waistWidth=300, waistDepth=200, chestWidth=300, chestDepth=250,
                   hipWidth=350, shoulderWidth=400, waistCircumference=900, backLength=450,
                   chestHeight=200, shoulderHeight=360)
        result = audit.worker([row, dict(row, shoulderHeight=248), dict(row, waistWidth=0)])
        self.assertEqual(result['valid'], 1)
        self.assertEqual(result['invalid'], {'dimensions': 1, 'order': 1})
        with self.assertRaises(ValueError):
            audit.validate(result, 2)
        result['paired']['both'] += 1
        with self.assertRaises(ValueError):
            audit.validate(result, 3)

    def test_saved_totals_and_pinned_inputs(self):
        data = json.loads(audit.PROTOCOL.with_name('summary.json').read_bytes())
        self.assertEqual(data['hashes'], audit.manifest())
        self.assertEqual(data['ratio'], audit.PLAN['ratio'])
        self.assertEqual(data['gridCells'], audit.fit_forms.source_grid()['distinct_pairs'])
        self.assertEqual(data['surveySha256'], {k:v[1] for k,v in audit.fit_forms.fit_study.FILES.items()})
        audit.validate(data, 5428)
        self.assertEqual(data['paired']['neither']+data['paired']['linkedOnly'], data['independent']['clear'])
        self.assertEqual(data['paired']['neither']+data['paired']['independentOnly'], data['linked']['clear'])


if __name__ == '__main__':
    unittest.main()
