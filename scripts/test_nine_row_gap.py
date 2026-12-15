"""Offline angular envelope, prefix and archive checks for the moving frame."""
import unittest

import numpy as np

from scripts import nine_row_gap as gap


class AngularBound(unittest.TestCase):
    def test_interior_hit_between_two_clear_ticks(self):
        parts = (np.array([[[0,100,0],[0,102,0]]]), np.array([[0,100,0]]),
                 np.array([[2.,2.,2.]]), 102.)
        result = gap.bound(parts,[.3,-.3],.0005)
        self.assertEqual(result['lowerMm'], 0.)
        self.assertEqual(result['upperMm'], 0.)
        self.assertFalse(result['clearsRadius'])
        self.assertGreater(result['witness']['minBoxMm'], 10.)

    def test_constant_angle(self):
        parts = (np.array([[[0,80,0],[0,82,0]]]), np.array([[0,100,0]]),
                 np.array([[2.,2.,2.]]), 102.)
        result = gap.bound(parts,[0.,0.,0.],.00025)
        self.assertAlmostEqual(result['lowerMm'], 17.)
        self.assertEqual(result['upperMm'], 17.)
        self.assertEqual(result['evaluations'], 1)
        self.assertEqual(result['witness']['fraction'], 1.)
        for history in ([],[np.nan],[0.,np.inf]):
            with self.assertRaises(ValueError):
                gap.bound(parts,history,.00025)

    def test_failed_solve_and_rejected_reading(self):
        raw = dict(dt=.5,ascent=dict(stop=None),rotationRad=[.1]*32,
                   result=dict(trip=dict(stop='Floor solve returned failure',end=16.),observed={}))
        self.assertEqual(gap.coverage(raw)['stage'],'before reading')
        raw['rotationRad'].append(.1)
        with self.assertRaises(ValueError):
            gap.coverage(raw)
        raw.update(result=dict(trip=None,noEstimate='no contact'),rotationRad=[.1]*45)
        self.assertEqual(gap.coverage(raw), dict(stage='reading',endS=22.,stop='no contact'))


class FrameGap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = gap.read(gap.OUTPUT)
        cls.old = gap.read(gap.static.OUTPUT)
        cls.frame,cls.check = gap.controls()

    def test_inputs(self):
        d = self.report
        self.assertEqual(d['sources'],gap.sources())
        self.assertEqual(d['staticEndpoints'],42)
        self.assertEqual(d['staticEndpoints'],self.check['staticEndpoints'])
        self.assertLess(d['maxDifferenceMm'],1e-8)
        self.assertEqual((d['kg'],d['shape'],d['gearKg']), (60,'short',self.old['gearKg']))
        self.assertEqual((d['frameSegments'],d['boxes'],d['radiusMm']), (16,9,10))
        self.assertEqual({(v['case'],v['dt']) for v in d['rows']},
                         {(k,dt) for k in ('control','revised') for dt in (.00025,.0005)})
        for k in ('bodyClearance','flexibility','pricedDrive','physicalFit'):
            self.assertIsNone(d[k])

    def test_witness_and_range(self):
        for row in self.report['rows']:
            key = (row['order'],row['stepMm'],row['planeMm'])
            ref, = [r for r in self.old['rows'] if (r['order'],r['stepMm'],r['planeMm'])==key]
            self.assertAlmostEqual(row['startMm'],ref['start']['minBoxMm'],places=6)
            parts = gap.layout(self.frame,*key)
            lower,upper = row['rangeRad']
            self.assertLessEqual(row['upperMm']-row['lowerMm'],gap.TOL)
            self.assertLessEqual(row['lowerMm'],row['upperMm'])
            self.assertEqual(row['clearsRadius'],row['lowerMm']>10)
            self.assertEqual(row['lastSampleS'],(row['samples']-1)*row['dt'])
            self.assertLessEqual(row['lastSampleS'],row['endS']+1e-10)
            witness = row['witness']
            self.assertLess(witness['tick'],row['samples'])
            self.assertEqual(witness['s'],witness['tick']*row['dt'])
            self.assertLessEqual(lower,witness['angleRad'])
            self.assertLessEqual(witness['angleRad'],upper)
            for angle in np.linspace(lower,upper,11):
                self.assertGreaterEqual(gap.closest(parts,angle)['minBoxMm'],row['lowerMm'])
            # Evaluate the reported closest point in the fixed lower frame.
            line = self.frame[witness['span']]
            point = line[0]+witness['fraction']*(line[1]-line[0])
            angle = witness['angleRad']
            rotation = gap.static.frame.d.c.basis(-angle)
            box = witness['box']
            centre,half = parts[1][box],parts[2][box]/2
            offset = point @ rotation.T-centre
            target = centre+np.clip(offset,-half,half)
            self.assertAlmostEqual(np.linalg.norm(target @ rotation-point),witness['minBoxMm'])
            corners = np.array([[y,z] for y in (-1,1) for z in (-1,1)])
            vertices = parts[1][:,None,1:]+corners*parts[2][:,None,1:]/2
            self.assertAlmostEqual(np.linalg.norm(vertices,axis=2).max(),row['radiusBoundMm'])


if __name__=='__main__':
    unittest.main()
