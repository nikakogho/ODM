import json
import unittest

from scripts import waist_route as study


class WaistPaths(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads((study.ROOT/study.OUTPUT).read_bytes())

    def test_provenance(self):
        self.assertEqual(self.d['sources'], study.sources())
        self.assertEqual(self.d['widths'], study.WIDTHS)
        self.assertEqual(self.d['resolution'], 32)
        for kg,c in self.d['coverage'].items():
            self.assertEqual(c['waistFrames'], 6655)
            self.assertEqual(c['retained'],c['missing']+c['usable'])
            self.assertLessEqual(self.d['rear'][kg]['frames'], c['usable'])

    def test_counts(self):
        for family in ('cases','rear'):
            for kg,c in self.d[family].items():
                self.assertEqual(sum(c['byProfile'].values()),c['scenes'])
                self.assertEqual(c['markerNear']+c['markerFar'],c['scenes'])
                for row in c['rows']:
                    self.assertEqual(row['pooledValid'],69 if kg=='60' else 79)
                    self.assertLessEqual(row['pooledHits'],row['pooledValid'])
                    self.assertGreaterEqual(row['ownMatched'],c['scenes'])
                    self.assertEqual(row['anyModel'],sum(row['failuresByProfile'].values()))
                    for mode,m in row['models'].items():
                        self.assertEqual(m['near']+m['far'],m['hits'])
                        self.assertEqual(m['oldPath']+m['linkOnly'],m['hits'])
                        self.assertEqual(sum(m['clips'].values()),m['hits'])
                        self.assertLessEqual(m['regions']['linkForearm'],m['regions']['link'])
                        self.assertLessEqual(m['hits'],row['ownModels'][mode]['hits'])
                        self.assertTrue(row['unanimous']<=m['hits']<=row['anyModel'])

    def test_decision(self):
        for kg,n,h in [('60',15175,201),('120',15913,214)]:
            side=self.d['cases'][kg]
            self.assertEqual(side['adjustable'],[])
            self.assertTrue(all(s['standing']==13 for s in side['rows']))
            self.assertEqual(side['unavoidableProfiles'],13)
            self.assertEqual(side['rows'][2]['previousStanding'],2)
            rear=self.d['rear'][kg]
            self.assertEqual(rear['scenes'],n)
            self.assertEqual([r['rearDepth'] for r in rear['rows']], [None,0,100,200,300])
            self.assertEqual(rear['rows'][3]['models']['fixed']['hits'],0)
            self.assertEqual(rear['rows'][3]['anyModel'],h)
            last=rear['rows'][4]
            self.assertEqual(last['standing']+last['anyModel']+last['pooledHits'],0)
            self.assertTrue(all(v['hits']==0 for v in last['ownModels'].values()))
            self.assertEqual(len(last['clearProfiles']),13)
        p=self.d['preview']
        self.assertTrue(all(v['crosses'] for v in p['side'][2]))
        self.assertFalse(any(v['crosses'] for v in p['rear'][-1]))
