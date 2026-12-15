"""Offline position, first moment and common plane controls. No survey replay."""
import itertools
import unittest

from scripts import nine_rows as study


def verify_layout(test, order, step=0):
    """Rebuild the box centres from front faces and row floors in millimetres."""
    source = study.read('project/nine-boxes.json')['layouts']['flat']['items']
    items = study.geometry(order, step)
    heights = {'L': 110, 'D': 152.4, 'B': 150}
    groups = 'LLLLDDDBB'
    floors = {k: 10 + sum(heights[c]+3 for c in order[:order.index(k)]) for k in order}
    test.assertAlmostEqual(floors[order[-1]]+heights[order[-1]], 428.4)
    test.assertEqual([x['key'] for x in items], ['limiter', 'limiter', 'controller', 'other',
                                              'power', 'drive', 'drive', 'brake', 'brake'])
    for i, (x, original) in enumerate(zip(items, source, strict=True)):
        test.assertEqual(x['index'], i)
        test.assertEqual(x['mm'], original['mm'])
        test.assertEqual(x['centre'][0], original['centre'][0])
        test.assertAlmostEqual(x['centre'][1]-x['mm'][1]/2, floors[groups[i]])
        test.assertAlmostEqual(x['centre'][2]+x['mm'][2]/2, step if i >= 4 else 0)
    for a, b in itertools.combinations(items, 2):
        test.assertTrue(any(abs(a['centre'][k]-b['centre'][k]) >=
                            .5*(a['mm'][k]+b['mm'][k])+3-1e-8 for k in range(3)))
    for pack, power in [('nominal', 3.2*.45359237), ('allowance', 2.5)]:
        # Sum row masses once. Internal positions relative to a floor do not change.
        dy = ((2*2.48+.8+1.2)*(floors['L']-10) +
              (power+2*1.42)*(floors['D']-123) + 8.56*(floors['B']-278.4))/1000
        dz = step*(power+2*1.42+8.56)/1000
        actual = study.shift(items, pack)
        test.assertAlmostEqual(actual[0], dy, places=12)
        test.assertAlmostEqual(actual[1], dz, places=12)
    return items


class RowPermutations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)

    def test_centres_and_moments(self):
        d = self.report
        self.assertEqual(d['groups'], {'L': [0, 1, 2, 3], 'D': [4, 5, 6], 'B': [7, 8]})
        self.assertCountEqual(d['orders'], [''.join(o) for o in itertools.permutations('BLD')])
        for key, data in d['orders'].items():
            items = verify_layout(self, key)
            self.assertEqual(data['centresMm'], [b['centre'] for b in items])
            for pack in ('nominal', 'allowance'):
                self.assertAlmostEqual(data[pack]['verticalMomentChangeKgM'],
                                       study.shift(items, pack)[0], places=12)

    def test_common_plane(self):
        d = self.report
        archive = study.read('project/nine-depth-stance.json')
        self.assertEqual(d['sources'], study.sources())
        self.assertEqual(d['gearKg'], archive['gearKg'])
        self.assertEqual(d['drawings'], 64)
        self.assertEqual(d['seed'], archive['seed'])
        self.assertEqual(d['offsetsMm'], [0, 5, 10])
        self.assertLess(d['maxErrorMm'], 1e-8)
        for k in ('geometryClearance', 'loadedMotion', 'fitVerified'):
            self.assertIsNone(d[k])
        for pack, cases in archive['cases'].items():
            for mass, old in cases.items():
                for order, choice in d['orders'].items():
                    values = choice[pack][mass]
                    self.assertCountEqual(values, ('0', '5', '10'))
                    for off, item in values.items():
                        self.assertTrue(0 <= item['failAll'] <= item['failAny'] <= 64)
                        self.assertEqual(item['failAny'] > 0, item['minMm'] <= 0)
                        if order == 'LDB':
                            for k, v in item.items():
                                self.assertAlmostEqual(v, old['offsets'][off][k], places=9)
                        if mass == '60':
                            self.assertGreaterEqual(item['failAll'], 1)
                    for a, b in [('0', '5'), ('5', '10')]:
                        self.assertGreater(values[a]['minMm'], values[b]['minMm'])
                        self.assertLessEqual(values[a]['failAny'], values[b]['failAny'])
        best, order, off = max((r['nominal']['60'][o]['minMm'], key, o)
                               for key, r in d['orders'].items() for o in ('0', '5', '10'))
        self.assertEqual((order, off), ('LBD', '0'))
        self.assertAlmostEqual(best, -.01663549876, places=9)

    def test_masks_and_plane_sign(self):
        class Probe:
            def margin(self, kg, stature, plane):
                return kg+stature/100-plane

        sample = [dict(kg=72, profile=dict(stature=1600), planeMm=90)]
        self.assertEqual(study.margins(sample, [Probe()], 'paired', 0), [[8]])
        self.assertEqual(study.margins(sample, [Probe()], '60', 10), [[-14]])
        self.assertEqual(study.margins(sample, [Probe()], '120', 5), [[51]])
        self.assertEqual(study.stats([[1, 0], [1, 2], [-1, 0], [-1, -2]]),
                         dict(minMm=-2, failAny=3, failAll=2))


if __name__ == '__main__':
    unittest.main()
