"""Check the independent mass sum, original control and three initialization paths."""
from itertools import product
import unittest
import numpy as np
from scripts import loaded_fixed as fixed, loaded_settle as settle

start,body,read = fixed.frozen,fixed.body,fixed.body.read


class Loaded(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = read(settle.OUTPUT)
        cls.b = read(start.OUTPUT)
        cls.c = read(fixed.OUTPUT)

    def test_controls(self):
        self.assertEqual(self.a['sources'],settle.hashes())
        self.assertEqual(self.b['sources'],start.hashes())
        self.assertEqual(self.c['sources'],fixed.hashes())
        self.assertEqual(self.a['control'],self.b['control'])
        expected, = [x for x in body.cargo.matched_controls() if x['kg']==60]
        for k,v in expected.items():
            self.assertEqual(self.b['control'][k],v)
        self.assertLess(self.b['control']['wrenchError'],1e-7)

    def test_tensor(self):
        data = body.records()
        p,boxes,trials,report = data
        cfg = body.cargo.configuration(60)
        for i in (0,1):
            prop = body.properties(cfg,data,i)
            self.assertEqual(self.a['rows'][i]['properties'],prop)
            # Eight equally weighted quadrature points reproduce each
            # uniform solid's zeroth, first and second mass moments.
            offsets = np.array(list(product([-1,1],repeat=3)))/np.sqrt(12)
            shift = np.subtract(p['hip'],p['waist'])
            weights = [trials[i]['missingKg'],27.]
            points = [(np.array([0,*report['locations']['front']])+shift)/1000,
                      np.array(cfg['body']['joint_to_upper_com_local_m'])]
            for box in boxes:
                points.extend((shift+box['centre']+offsets*box['mm'])/1000)
                weights.extend([box['kg'][i]/8]*8)
            self.assertAlmostEqual(sum(weights),51)
            centre = np.average(points,weights=weights,axis=0)
            total = 27*np.diag(np.square(cfg['body']['upper_radius_gyration_m']))
            for point,w in zip(points,weights,strict=True):
                d = point-centre
                total += w*(np.dot(d,d)*np.eye(3)-np.outer(d,d))
            np.testing.assert_allclose(centre,prop['centreM'],atol=1e-12,rtol=0)
            np.testing.assert_allclose(total,prop['tensor'],atol=1e-12,rtol=0)

    def test_active(self):
        self.assertEqual(len(self.a['rows']),4)
        for row in self.a['rows']:
            self.assertTrue(row['ready'] and all(row['gates'].values()))
            self.assertFalse(row['setting']['matched'])
            self.assertLess(row['setting']['share'],.04)
            self.assertGreater(abs(row['setting']['translation_m']),.04)
            self.assertLess(row['pointErrorM'],1e-11)
            self.assertGreater(min(row['calls']),0)
        for a,b in zip(self.a['rows'][:2],self.a['rows'][2:],strict=True):
            self.assertEqual(a['properties'],b['properties'])
            self.assertAlmostEqual(a['setting']['share'],b['setting']['share'],places=6)

    def test_import(self):
        checks = self.b['checks']
        self.assertEqual(len(checks),4)
        self.assertEqual(len({v['poseHash'] for v in checks}),4)
        for r in checks:
            self.assertTrue(r['matched'] and r['roundTrip'] and all(r['gates'].values()))
            self.assertGreater(min(r['tensorCalls']),0)
            self.assertLess(max(r['errors'].values()),1e-7)
            self.assertLess(r['bodyRate'],1e-7)
            self.assertGreaterEqual(r['share'],.1)
            self.assertAlmostEqual(min(r['loadsN'])/sum(r['loadsN']),r['share'])

    def test_fixed(self):
        self.assertEqual(len(self.c['checks']),4)
        for r in self.c['checks']:
            self.assertEqual(r['sampleCount'],round(4/r['step'])+1)
            self.assertTrue(r['ready'] and all(r['gates'].values()))
            self.assertFalse(r['continuousShare'])
            self.assertGreater(r['samples']['oneLost']['count'],0)
            self.assertLess(r['samples']['oneLost']['lastS'],4)
            self.assertLess(abs(r['final']['upperDeltaRad']),.00004)
            self.assertGreater(abs(r['initial']['upperDeltaRad']),.19)
            expected, = [v for v in self.b['checks'] if v['placedKg']==r['placedKg'] and v['depthMm']==20]
            self.assertAlmostEqual(r['final']['share'],expected['share'],places=4)
            self.assertGreater(min(r['tensorCalls']),0)
            self.assertGreater(r['final']['share'],.1)
            self.assertEqual(r['contacts']['minimum_share'],0)
