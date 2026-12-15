"""Regress the fixed grip diagnostic and the continuous forearm bound."""
import unittest
from scripts import nine_wrist as study


class Elbow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replay = study.b.read(study.prev.OUTPUT)
        cls.proof = study.b.read(study.OUTPUT)

    def test_sources(self):
        self.assertEqual(self.proof['sources'],study.sources())
        self.assertEqual(self.replay['summary'],study.prev.summary(self.replay['rows']))
        self.assertIsNone(self.replay['continuousMotion'])
        self.assertIsNone(self.proof['anatomicalFit'])

    def test_counts(self):
        for row,counts in zip(self.replay['summary'],
                [((237,166,71,207),(24,24,0,24)),((57,57,0,57),(152,152,0,152))],strict=True):
            for clip,size,expected in zip(('first','second'),(21456,30164),counts,strict=True):
                q = row[clip]
                self.assertEqual(q['eligible'],size)
                self.assertEqual((q['blocked'],q['hand'],q['fixed']['clear'],q['rigid']['clear']),expected)
        for row in self.replay['rows']:
            for group in row['groups']:
                for case in group['cases']:
                    for trial in filter(None,case['trials']):
                        self.assertEqual(trial['fixed'] is None,any(s['hand'] for s in trial['sides']))
                        for side in trial['sides']:
                            self.assertIsNone(side['obstruction'])
                            self.assertTrue(side['hand'] or side['arm'])
                            for k in ('fixed','rigid'):
                                if side[k] is not None:
                                    self.assertTrue(0<=side[k]['wall']<=359)
                                    if side[k]['deg'] is not None:
                                        self.assertTrue(0<abs(side[k]['deg'])<=180)

    def test_bound(self):
        residual = {(row['kg'],c['index']) for row in self.replay['rows']
                    for g in row['groups'] for c in g['cases'] if c['trials'][0]
                    and c['trials'][0]['rigid'] is None}
        rows = self.proof['rows']
        self.assertEqual(len(rows),30)
        self.assertEqual(residual,{(c['kg'],c['index']) for c in rows})
        self.assertEqual(self.proof['both'],28)
        self.assertEqual([(c['kg'],c['index']) for c in rows if not c['both']],[(90,2562),(120,2564)])
        self.assertEqual(len({c['index'] for c in rows if c['both']}),13)
        for c in rows:
            self.assertEqual((c['shape'],c['branch'],c['group'],c['side']),('short',0,'firstSingle','L'))
            self.assertEqual([r['mesh'] for r in c['runs']],[32,64,128])
            for r in c['runs']:
                self.assertEqual({v['name'] for v in r['evidence']},
                                 {'upper','upperProjected'} if c['both'] else set())
                for v in r['evidence']:
                    self.assertAlmostEqual(v['margin'],min(v['lo'],r['h']-v['hi'],r['r']-v['radial']))
                    self.assertGreater(v['margin'],.08)
