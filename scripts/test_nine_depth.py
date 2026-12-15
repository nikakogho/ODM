"""Independent checks for the seven static depth settings on one short drawing."""
from math import cos, sin
import unittest

import numpy as np
from scipy.optimize import minimize_scalar

from scripts import nine_depth as depth, nine_depth_frame as frame


class Depth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = depth.b.read(depth.OUTPUT)
        cls.clearance = depth.b.read(frame.OUTPUT)
        cls.boxes = depth.b.read('project/nine-boxes.json')
        cls.rows = {r['planeMm']: r for r in cls.data['rows']}
        cls.control = cls.rows[155]
        cls.base, cls.fixed, cls.rotation, _ = frame.frame()

    def test_sources_and_settings(self):
        self.assertEqual(self.data['sources'], depth.sources())
        self.assertEqual(self.clearance['sources'], frame.sources())
        self.assertEqual((self.data['kg'], self.data['shape'], self.data['controlMm']), (60,'short',155))
        self.assertEqual(self.data['planesMm'], {k:v+10 for k,v in self.boxes['planesMm'].items()})
        self.assertEqual(len(self.data['planesMm']), 13)
        for report in (self.data, self.clearance):
            self.assertCountEqual([r['planeMm'] for r in report['rows']], [140,145,150,155,160,165,175])
            self.assertIsNone(report['physicalFit'])
        self.assertIsNone(self.data['transition'])
        self.assertIsNone(self.data['loadedMotion'])
        self.assertIsNone(self.clearance['motion'])

    def test_mass_translation(self):
        d = self.data
        pack = 3.2*.45359237
        self.assertAlmostEqual(d['packKg'], pack)
        self.assertEqual(d['pairKg'], 8.56)
        self.assertAlmostEqual(d['gearKg'], 30 + (8.56-7) + (pack-2.5))
        self.assertAlmostEqual(d['boxKg'], 8.56 + pack + 2.84 + 4.96 + .8 + 1.2)
        self.assertAlmostEqual(d['upperKg'] + d['lowerKg'], 60 + d['gearKg'])
        self.assertAlmostEqual(d['lowerKg'], 90-self.base.upperMass)
        prior, = [r for r in depth.b.read(depth.pack.OUTPUT)['rows']
                  if (r['kg'], r['shape'], r['pairKg']) == (60, 'short', 8.56)]
        self.assertEqual(self.control['upper'], prior['upper'])
        self.assertAlmostEqual(self.control['fullShare'], prior['fullShare'])
        for plane, r in self.rows.items():
            self.assertEqual(r['shiftMm'], plane-155)
            self.assertEqual(r['upper'][0], prior['upper'][0])
            change = d['upperKg'] * (r['upper'][1] - prior['upper'][1])
            self.assertAlmostEqual(change, -d['boxKg']*(plane-155)/1000, places=11)

    def test_support_and_failed_entries(self):
        old, = [r for r in depth.b.read(depth.prior.OUTPUT)['rows']
                if r['pairKg'] == 8.56 and r['packKg'] == self.data['packKg']]
        for k in ('heelMm','loadedHeelMm','pullN','groundN','horizontalN','wallN'):
            self.assertAlmostEqual(self.control[k], old[k])
        self.assertEqual([p for p,r in sorted(self.rows.items()) if r['entry']=='no flat start'], [165,175])
        self.assertTrue(0 < self.rows[160]['heelMm'] < 1)
        self.assertTrue(6 < self.rows[175]['loadedHeelMm'] < 7)
        m = self.base
        def rotate(v, angle):
            y, z = v
            return cos(angle)*y-sin(angle)*z, sin(angle)*y+cos(angle)*z
        weight = (60 + self.data['gearKg'])*m.gravity
        for plane, r in self.rows.items():
            self.assertEqual(r['entry'], 'flat' if r['heelMm'] > 0 else 'no flat start')
            self.assertEqual(r['flatRad'], r['loadedRad'])
            a, u = r['flatRad']
            self.assertEqual(a, m.flat)
            jy, jz = rotate(m.lower, a)
            heel = jy+m.sole[0][0], jz+m.sole[0][1]
            upper_z = jz + rotate(r['upper'], u)[1]
            com_z = upper_z*self.data['upperKg']/(60+self.data['gearKg'])
            self.assertAlmostEqual(r['heelMm'], 1000*(com_z-heel[1]), places=8)
            # Both lines act at the same sagittal position. With no wall load
            # their net pull follows from force balance. Sum moments about heel.
            self.assertAlmostEqual(r['wallN'], 0.)
            ey, ez = rotate(m.eye, a)
            moment = (heel[0]-ey)*r['horizontalN'] - (ez-heel[1])*(weight-r['groundN'])
            loaded = (weight*r['heelMm'] + 1000*moment)/r['groundN']
            self.assertAlmostEqual(loaded, r['loadedHeelMm'], places=8)
            self.assertTrue(0 < loaded < 1000*(m.sole[1][1]-m.sole[0][1]))
            self.assertAlmostEqual(r['fullShare'], min(r['fullRowsN'])/sum(r['fullRowsN']))
            self.assertGreaterEqual(r['fullShare'], .1)
            self.assertLess(max(r[k] for k in ('linear','angular','endLinear','endAngular')), 1e-6)

    def test_frame_to_boxes(self):
        self.assertEqual((self.clearance['controls'], self.clearance['radiusMm']), (5,10))
        items = self.boxes['layouts']['flat']['items']
        self.assertEqual((len(self.fixed), len(items)), (16,9))
        for row in self.clearance['rows']:
            plane = row['planeMm']
            r = self.rows[plane]
            self.assertEqual(row['entry'], r['entry'])
            for phase, field in (('start','loadedRad'), ('full','endRad')):
                result = row[phase]
                lower, upper = r[field]
                c, s = cos(lower-upper), sin(lower-upper)
                # Use one relative rotation and a numerical minimum on each
                # segment instead of the production piecewise box calculation.
                spans = self.fixed @ self.rotation.T @ np.array([[1,0,0], [0,c,s], [0,-s,c]])
                gaps = []
                for k, (a,z) in enumerate(spans):
                    for item in items:
                        centre = np.array(item['centre']) - [0.,0.,plane]
                        half = np.array(item['mm'])/2
                        def distance(t):
                            p = a + t*(z-a)
                            return np.linalg.norm(p - np.clip(p, centre-half, centre+half))
                        opt = minimize_scalar(distance, method='bounded', bounds=(0,1))
                        self.assertTrue(opt.success)
                        gaps.append(min(distance(0), distance(1), opt.fun))
                        if (k,item['index']) == (result['span'],result['box']):
                            self.assertAlmostEqual(distance(result['fraction']),result['minBoxMm'])
                self.assertAlmostEqual(min(gaps), result['minBoxMm'], places=5)
                self.assertEqual(sum(x <= 10 for x in gaps), result['withinRadius'])
                self.assertGreater(min(gaps), 30.)
