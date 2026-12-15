"""Reconstruct the most favourable lateral correction using whole cell boundaries."""
from hashlib import sha256
from itertools import product
import json
from math import fsum
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/('nine-'+name+'.json')).read_bytes())


class RegionBias(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read('region-bias')
        cls.region = read('region')
        cls.pair = read('lateral-split')
        cls.stock = read('region-scope')
        cls.motion = read('region-motion')

    def test_controls(self):
        d = self.report
        self.assertTrue(d['sources'])
        for path,pin in d['sources'].items():
            self.assertEqual(pin,sha256((ROOT/path).read_bytes()).hexdigest(),path)
        boxes = read('lateral')['boxes']
        self.assertEqual(len(boxes),9)
        moment = fsum(b['kg']*b['xMm'] for b in boxes)
        self.assertAlmostEqual(moment,65.8)
        self.assertAlmostEqual(moment,d['lateralKgMm'])
        self.assertAlmostEqual(moment,self.pair['lateralKgMm'])
        self.assertEqual(self.stock['inventoryM'],10)
        self.assertEqual(self.stock['kgPerM'],.082)
        self.assertIsNone(d['measuredOffset'])
        self.assertIsNone(d['dynamicBalance'])
        self.assertTrue(self.motion['gate']['accepted'])
        self.assertEqual(self.motion['gate']['cellsPerSide'],len(self.region['cells']))

    def test_extreme_faces(self):
        grid = self.region
        offset = grid['originMm'][0]
        step = grid['stepMm']
        # Build both faces of each cell, including the face touching x=0.
        faces = {abs(offset+(x+grid['offsets'][0]+end)*step)
                 for x,_,_ in grid['cells'] for end in (0,1)}
        self.assertAlmostEqual(min(faces),0)
        self.assertAlmostEqual(max(faces),23*step)
        self.assertEqual(len(self.report['limitsMm']),2)
        for a,b in zip(self.report['limitsMm'],(min(faces),max(faces)),strict=True):
            self.assertAlmostEqual(a,b)

    def test_favourable_corner(self):
        rows = self.report['rows']
        self.assertEqual(len(rows),4)
        self.assertEqual({(r['kg'],r['dt']) for r in rows},set(product((60,120),(.00025,.0005))))
        lo,hi = self.report['limitsMm']
        moment = self.report['lateralKgMm']
        for r in rows:
            kg,dt = r['kg'],r['dt']
            archive = read('short-stock' if kg==60 else 'stock-motion')
            record, = [v for v in archive['rows'] if v['dt']==dt and v['kg']==kg]
            scope, = [s for s in self.stock['rows'] if s['kg']==kg and s['dt']==dt]
            split, = [s for s in self.pair['rows'] if s['kg']==kg and s['dt']==dt]
            self.assertEqual(scope['rawHash'],record['rawHash'])
            self.assertEqual(split['rawHash'],record['rawHash'])
            self.assertEqual(record['availableEachM'],5.)
            self.assertAlmostEqual((10-2*min(record['paidRangeM']))*.082,scope['storedKg']['maximum'])
            run, = [v for v in self.motion['rows'] if (v['kg'],v['dt'])==(kg,dt)]
            self.assertEqual(run['controlHash'],split['rawHash'])
            trial = run['trial']
            self.assertEqual((trial['kg'],trial['dt'],trial['availableEachM']),(kg,dt,5.))
            self.assertIsNone(trial['summary']['stop'])
            self.assertEqual(trial['summary']['endS'],24)
            self.assertEqual(run['capacityThroughS'],24)
            one_side = (trial['availableEachM']-min(trial['paidRangeM']))*.082
            self.assertAlmostEqual(2*one_side,run['storedPairM']*.082)
            self.assertAlmostEqual(2*one_side,r['peakPairKg'])
            # Mirrored displacement cancels. Enumerate independent centre extremes
            # with one fixed half of the stored mass on each side.
            moments = [moment+one_side*l+one_side*h for l,h in product((-lo,-hi),(lo,hi))]
            residual = min(moments)
            self.assertGreater(residual,0)
            self.assertAlmostEqual(moment-residual,r['maxCorrectionKgMm'])
            self.assertAlmostEqual(residual,r['remainingKgMm'])
            self.assertAlmostEqual(residual*.001*9.80665,self.pair['eyeHalfM']*r['requiredDeltaN'],places=11)
