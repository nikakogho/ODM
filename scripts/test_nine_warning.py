"""Test same-command controls, signal overlap and opposing force changes."""
import unittest
from scripts import nine_warning as w


class WarningStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = w.b.read(w.OUTPUT)
        cls.rows = cls.data['rows']
        cls.comparison = cls.data['comparison']

    def test_integrity(self):
        self.assertEqual(self.data['sources'],w.sources())
        self.assertIsNone(self.data['validatedWarning'])
        self.assertEqual(len({(r['layout'],r['kind'],r['dt']) for r in self.rows}),30)
        self.assertEqual(w.assess(self.rows),self.comparison)
        self.assertEqual(w.separation(self.rows),self.data['ranges'])
        for r in self.rows:
            self.assertEqual([x['ms'] for x in r['series']],w.TIMES)
            for x in r['series']:
                self.assertEqual(x['drop'],1-x['pullN']/r['series'][0]['pullN'])
            self.assertEqual(r['final'] is None,r['stop'] is not None)
            if r['stop']:
                self.assertGreater(r['endS'],22.8)

    def test_equal_request(self):
        for dt in w.cases.STEPS:
            pairs = {(r['layout'],r['kind']):(r,c) for r,c in zip(self.rows,self.comparison['scores'])
                     if r['dt']==dt}
            for layout,kind in [('shortOriginal','same'),('shortEarlier','exact'),('revised','same')]:
                row,score = pairs[layout,kind]
                self.assertAlmostEqual(row['requestMm'],w.cases.delta_mm(dt),places=10)
                self.assertEqual(score['command'],0)
                self.assertEqual(score['signals'][5]['band'],0)
                self.assertEqual(score['signals'][6]['band'],int(layout=='shortOriginal'))
                self.assertEqual(row['prefixHash'],pairs[layout,'exact'][0]['prefixHash'])
            self.assertIsNotNone(pairs['shortOriginal','same'][0]['stop'])
            self.assertGreater(pairs['revised','same'][0]['final'],.96)
            self.assertGreater(pairs['shortEarlier','exact'][0]['final'],.99)
            # Tall reference finishes even with a larger fractional drop than a stopped trip.
            tall,warning = pairs['tallOriginal','exact']
            self.assertGreater(tall['final'],.99)
            self.assertGreater(tall['series'][7]['drop'],pairs['revised','-2'][0]['series'][7]['drop'])
            self.assertEqual(warning['signals'][6]['band'],1)
            self.assertFalse(pairs['shortEarlier','2'][1]['signals'][6]['opposite'])
            for kind,band in [('-2',1),('2',-1),('exact',0)]:
                _,score = pairs['revised',kind]
                self.assertEqual(score['command'],band)
                self.assertTrue(all(v['band']==band for v in score['signals']))

    def test_transfer(self):
        for dt in w.cases.STEPS:
            rows = [r for r in self.data['ranges'] if r['dt']==dt]
            self.assertEqual(len(rows),16)
            for v in rows:
                self.assertAlmostEqual(v['stopGap'],v['stopped'][0]-v['completed'][1])
                self.assertAlmostEqual(v['reverseGap'],v['completed'][0]-v['stopped'][1])
                if v['kg'] is None:
                    self.assertLess(max(v['gap'],v['stopGap'],v['reverseGap']),0)
            self.assertEqual([v['ms'] for v in rows if v['kg']==120 and v['stopGap']>0],
                             [22700,22800])
            self.assertEqual([v['ms'] for v in rows if v['kg']==120 and v['gap']>0],[22700,22800])
