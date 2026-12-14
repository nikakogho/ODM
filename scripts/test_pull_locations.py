"""Check the public force point occupancy reports without the movement archives."""
import unittest

from scripts import pull_locations as locations

prior = locations.prior
READ = locations.READ


class Points(unittest.TestCase):
    def test_occupancy(self):
        d = READ(prior.OUTPUT)
        self.assertEqual(d['sources'],prior.sources())
        for kg,c in d['cases'].items():
            paths = READ(prior.prior.OUTPUT)['cases'][kg]
            self.assertEqual(c['scenes'],100984)
            self.assertEqual(c['blocked'],sum(c['byProfile']))
            self.assertEqual(c['profiles'],13)
            self.assertGreater(min(c['byProfile']),0)
            self.assertEqual(c['blocked'],sum(r['hits'] for r in c['clips'].values()))
            self.assertEqual(c['distinct'],sum(r['frames'] for r in c['clips'].values()))
            self.assertEqual(c['everyLast']['scenes'],paths['everyLast'])
            self.assertEqual(c['everyPath']['scenes'],paths['byFrame'])
            self.assertEqual(c['everyPath']['inside'],c['blocked'])
            self.assertGreater(c['blocked'],.75*paths['byFrame'])
            self.assertGreater(c['allModels'],0)
            self.assertLess(c['allModels'],min(c['byModel']))
            for key in ['best','everyPath','everyLast']:
                row = c[key]
                self.assertEqual(row['inside']+row['outside'],row['scenes'])

    def test_grid(self):
        d = READ(locations.OUTPUT)
        self.assertEqual(d['sources'],locations.sources())
        for kg,rows in d['cases'].items():
            self.assertEqual([(v['rise'],v['out']) for v in rows],locations.GRID)
            ref = READ(prior.OUTPUT)['cases'][kg]
            control = rows[locations.GRID.index((300,0))]
            for k in ['byModel','byProfile','allModels']:
                self.assertEqual(control[k],ref[k])
            for r in rows:
                self.assertEqual(r['hits'],sum(r['clips']))
                self.assertEqual(r['hits'],sum(r['byProfile']))
                self.assertLessEqual(r['allModels'],min(r['byModel']))
                self.assertLessEqual(max(r['byModel']),r['hits'])
                self.assertLessEqual(r['hits'],r['within10'])
                self.assertLessEqual(r['within10'],r['within30'])
                self.assertEqual(r['hits']>0,r['minimumMm']<=0)
