"""Check saved clock, failed controls and positive final hold independently."""
import unittest
from scripts import nine_wall_hold as study


class WallHold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = study.read(study.OUTPUT)

    def test_sources_and_controls(self):
        self.assertEqual(self.d['sources'],study.sources())
        self.assertEqual(self.d['sampleMs'],100)
        self.assertIsNone(self.d['transitionTickDurationMs'])
        self.assertIsNone(self.d['physicalFit'])
        rows = self.d['rows']
        self.assertEqual(len(rows),14)
        self.assertEqual(len({r['rawHash'] for r in rows}),14)
        for r in rows:
            if r['carriedM']==50:
                ref, = [x for x in study.read(study.inventory.OUTPUT)['rows']
                        if all(r[k]==x[k] for k in ('shape','kg','stepMs'))]
                self.assertEqual(r['stop'],ref['stop'])
            else:
                ref, = [x for x in study.read('project/nine-'+study.SHORTER[r['carriedM']]+'.json')['rows']
                        if x['dt']*1000==r['stepMs']]
                self.assertEqual(r['holdTickMinN'],ref['pause']['minWallN'])
            self.assertEqual((r['rawHash'],r['gearKg']),(ref['rawHash'],ref['gearKg']))

    def test_windows(self):
        zeros,stops = [],[]
        for r in self.d['rows']:
            key = (r['carriedM'],r['shape'],r['kg'],r['stepMs'])
            if r['stop']:
                stops.append(key)
                for k in ('holdTickMinN','endWallN','transition','hold'):
                    self.assertIsNone(r[k])
                continue
            for k in ('transition','hold'):
                self.assertEqual(r[k]['count'],10)
                self.assertEqual(bool(r[k]['zeros']),r[k]['minWallN']==0)
            self.assertGreater(r['holdTickMinN'],0)
            self.assertLessEqual(r['holdTickMinN'],min(r['hold']['minWallN'],r['endWallN']))
            self.assertEqual(r['hold']['zeros'],[])
            for zero in r['transition']['zeros']:
                self.assertGreater(zero['floorN'],1000)
                zeros.append((key,zero['s']))
        self.assertEqual(sorted(stops),[(50,'tall',120,.25),(50,'tall',120,.5)])
        self.assertEqual(zeros,[((32,'tall',120,.25),22.8)])

    def test_boundaries(self):
        trace = [dict(s=i/10,wallN=float(i not in (220,230,240)),loadN=1) for i in range(241)]
        for k in (22,23):
            self.assertEqual(study.samples(trace,k)['zeros'],[dict(s=k,floorN=1)])

    def test_dense_comparison(self):
        for dense in study.read('project/nine-range-landing.json')['rows']:
            r, = [v for v in self.d['rows'] if v['rawHash']==dense['rawHash']]
            self.assertEqual(r['carriedM'],32)
            ticks = {i for a,b in dense['wallGaps'] for i in range(a,b)}
            self.assertGreater(len(ticks),0)
            observed = [i/10 for i in range(220,230) if round(i/10/dense['dt']) in ticks]
            self.assertEqual(observed,[x['s'] for x in r['transition']['zeros']])
