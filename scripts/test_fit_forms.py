"""Offline controls for the aggregate torso drawings. Synthetic rows only."""
from hashlib import sha256
import json
import unittest

from scripts import fit_forms as forms


def example(**changes):
    return {**{k: 100 for k in forms.FIELDS}, **changes}


class Controls(unittest.TestCase):
    def test_derived_heights_precede_aggregation(self):
        raw = {k: 350 for k in forms.FIELDS.values() if ' - ' not in k}
        samples = [dict(raw, chestheight=chest, acromialheight=1500, waistheightomphalion=navel)
                   for chest, navel in [(1100, 900), (1120, 1000), (1350, 950)]]
        stats = forms.summary([forms.measure(r) for r in samples])['mm']
        self.assertEqual(stats['chestHeight']['median'], 200)
        self.assertNotEqual(stats['chestHeight']['median'], 1120-950)
        self.assertEqual(stats['shoulderHeight']['median'], 550)
        with self.assertRaises(ValueError):
            forms.measure(dict(samples[0], chestheight=850))

    def test_nearest_ranks_even_median_and_ratio_ties(self):
        self.assertEqual(forms.describe(range(1, 11)), dict(min=1, p10=1, median=5.5, p90=9, max=10))
        rows = ([example(waistDepth=5*i, waistWidth=10*i) for i in range(1, 32)] +
                [example(waistDepth=70)]*50 + [example(waistDepth=80)]*39)
        wide, deep, bounds = forms.contrast(rows)
        self.assertEqual((len(wide), len(deep), bounds), (31, 39, [.5, .8]))
        with self.assertRaises(ValueError):
            forms.contrast([example()]*120)

    def test_exact_pairs_not_weighted_as_groups(self):
        rows = [example(waistDepth=d) for d in (20, 30, 50)]
        rows += [example(waistDepth=d, backLength=101) for d in (20, 100)]
        rows.append(example(waistCircumference=101))
        exact = forms.exact_matches(rows)
        self.assertEqual((exact['n'], exact['pairs']), (5, 4))
        self.assertEqual(exact['absoluteDifferenceMm']['waistDepth'], dict(median=25, p90=80))
        self.assertEqual(exact['absoluteDifferenceMm']['backLength'], dict(median=0, p90=0))

    def test_weighted_span_and_small_cell_exclusion(self):
        data = {'a': [example(hipWidth=i) for i in range(30)],
                'b': [example()]*31, 'c': [example(hipWidth=i) for i in range(29)]}
        stats = forms.within_cells(data)
        self.assertEqual((stats['cellCount'], stats['n']), (2, 61))
        self.assertEqual(stats['medianP90MinusP10']['hipWidth'], 0)


class Aggregates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((forms.ROOT/'project/fit-forms.json').read_bytes())
        cls.grid = forms.source_grid()

    def test_counts_and_aggregate_only_schema(self):
        data = self.data
        self.assertEqual(data['protocolSha256'], sha256(forms.PROTOCOL.read_bytes()).hexdigest())
        self.assertEqual(data['surveySha256'], {k: v[1] for k, v in forms.fit_study.FILES.items()})
        counts = self.grid['counts']
        self.assertEqual(sum(map(sum, counts)), data['sample']['n'])
        eligible = [n for row in counts for n in row if n >= 30]
        self.assertEqual(sum(eligible), data['withinCells']['n'])
        self.assertEqual(len(eligible), data['withinCells']['cellCount'])
        self.assertEqual([f['id'] for f in data['forms']], ['C6', 'D5', 'D4', 'D5-wide', 'D5-deep'])
        for form in data['forms']:
            self.assertEqual(set(form), {'id', 'label', 'n', *forms.FIELDS})
            self.assertGreaterEqual(form['n'], 30)
            label = form['label']
            cell = data['cells'][label]
            self.assertEqual(cell['n'], counts[int(label[1])-1][ord(label[0])-65])
            if form['id'] == label:
                self.assertEqual(form, forms.form(label, label, cell))
            for k in forms.FIELDS:
                self.assertTrue(cell['mm'][k]['min'] <= form[k] <= cell['mm'][k]['max'])
        wide, deep = data['forms'][-2:]
        self.assertTrue(data['contrastConfirmed'])
        self.assertGreater(wide['waistWidth'], deep['waistWidth'])
        self.assertLess(wide['waistDepth'], deep['waistDepth'])

    def test_crosscheck_published_ranges_and_exact_match_control(self):
        observed = self.data['sample']['mm']
        envelope = json.loads((forms.ROOT/'project/body-envelope.json').read_bytes())['landmarks_mm']
        fit = json.loads((forms.ROOT/'project/fit.json').read_bytes())['one_size']['ranges_mm']
        for k, field in forms.FIELDS.items():
            if ' - ' not in field:
                self.assertEqual([observed[k]['min'], observed[k]['max']], {**envelope, **fit}[field])
        matches = self.data['exactMatches']
        self.assertEqual((matches['n'], matches['pairs']), (808, 434))
        for key in ('waistCircumference', 'backLength'):
            self.assertEqual(matches['absoluteDifferenceMm'][key], dict(median=0, p90=0))


if __name__ == '__main__':
    unittest.main()
