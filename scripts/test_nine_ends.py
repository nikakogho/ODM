"""Regression checks for reach exclusions, unchanged tips and held-out arms."""
import unittest
from scripts import nine_via as v


class Ends(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = v.b.read(v.e.OUTPUT)
        cls.route = v.b.read(v.OUTPUT)

    def test_endpoint_occupancy(self):
        self.assertEqual(self.route['sources'],v.sources())
        self.assertEqual(len(self.base['rows']),4)
        for row in self.base['rows']:
            self.assertEqual(len(row['stats']),len(self.base['shiftsMm']))
            self.assertEqual(len({t['eligible'] for t in row['common']}),1)
            self.assertTrue(all(t['tip']==0 for t in row['stats']))
            initial = row['stats'][0]
            if row['shape']=='tall':
                self.assertEqual(initial['eye'],4)
                self.assertEqual(initial['firstEye']['index'],2552)
                self.assertGreater(initial['firstEye']['insideMm'],6)
                self.assertAlmostEqual(abs(initial['firstEye']['turn']),1)
            self.assertTrue(all(t['any']>0 for t in row['stats']))
            self.assertEqual(row['stats'][2]['line'],0)

    def test_candidate(self):
        r = self.route
        self.assertEqual(len(r['candidates']),19)
        counts = [t['any'] for t in r['sample']['results']]
        self.assertEqual(counts[0],276)
        self.assertEqual(counts.count(0),1)
        self.assertEqual(counts[r['selected']],0)
        self.assertEqual(r['candidates'][r['selected']]['widthMm'],1440)
        self.assertEqual(len(r['sensitivity']),9)
        for t in r['sensitivity']:
            self.assertAlmostEqual(t['frameKg']+t['roomKg'],3.69)
            self.assertGreater(t['heelMm'],0)
            self.assertGreater(t['fullShare'],.1)
            self.assertFalse(t['boxHits'])
        self.assertIsNone(r['loadedMotion'])
        self.assertIsNone(r['fitVerified'])

    def test_held_out_arms(self):
        from scripts import nine_persist
        data = v.b.read(nine_persist.OUTPUT)
        self.assertEqual(data['sources'],nine_persist.sources())
        self.assertEqual(len(data['rows']),9)
        self.assertEqual(len(data['levels']),5)
        for row in data['rows']:
            for g in row['groups']:
                self.assertEqual(len({r['eligible'] for r in g['common']}),1)
                self.assertTrue(all(r['any']>=g['persistent'] for r in g['common']))
            self.assertGreater(row['groups'][0]['high'],0)
            if row['kg']==120 and row['shape']=='tall':
                self.assertEqual(row['groups'][0]['persistent'],17)

    def test_paired_comparisons(self):
        self.assertEqual(len(self.route['rows']),4)
        for row in self.route['rows']:
            self.assertEqual([g['label'] for g in row['groups']],
                             ['second','firstA','firstB','firstSingle'])
            for group in row['groups']:
                a,b = group['common']
                self.assertEqual(a['eligible'],b['eligible'])
                for local, common in zip(group['results'],group['common']):
                    self.assertLessEqual(common['any'],local['any'])
                    self.assertLessEqual(local['any'],local['eligible'])
                    self.assertLessEqual(local['low'],local['any'])
                    self.assertLessEqual(local['any'],sum(local[k] for k in ('low','high','line','back')))
