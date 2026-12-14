"""Regression checks for the paired support path comparison."""
import unittest

from scripts import bent_support as b


class Bends(unittest.TestCase):
    def test_inputs(self):
        data = b.READ(b.OUTPUT)
        self.assertEqual(data['sources'],b.sources())
        self.assertEqual(len(data['preview']),12)
        self.assertEqual(data['resolution'],32)
        for first,second in data['preview']:
            self.assertEqual(first[1],second[0])
            self.assertEqual(first[0],data['preview'][0][0][0])
            self.assertEqual(second[1],data['preview'][0][1][1])

    def test_comparison(self):
        for kg,c in b.READ(b.OUTPUT)['cases'].items():
            self.assertEqual(c['scenes'],b.READ(b.mesh.OUTPUT)['cases'][kg]['scenes'])
            self.assertEqual(c['invalidAll'],0)
            self.assertGreater(c['noOption'],0)
            for row,setting in zip(c['rows'],b.OPTIONS,strict=True):
                self.assertEqual({k:row[k] for k in setting},setting)
                self.assertEqual(row['excluded']+row['line']+row['standing']+row['pooledHits'],0)
                self.assertEqual(row['retained'],c['scenes'])
                self.assertGreaterEqual(row['ownHits'],row['hits'])
                self.assertGreater(row['hits'],0)
            best = min(c['rows'],key=lambda r:r['hits'])
            self.assertEqual(best,c['rows'][10])
            self.assertEqual(best['hits'],22 if kg=='60' else 31)
            self.assertEqual(best['frames'],3 if kg=='60' else 4)
            self.assertEqual(best['arm'],best['hits'])
            self.assertEqual(best['rise'],best['hits'])
            self.assertEqual(best['forearm'],1)
            self.assertEqual(best['link']+best['unanimous'],0)
