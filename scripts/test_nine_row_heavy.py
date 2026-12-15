"""Static controls for the 120 kg short-model reference and return gate."""
import unittest

import numpy as np

from scripts import nine_row_heavy as study


class HeavyRow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.control,cls.revised = cls.data['rows']

    def test_sources_and_scope(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual((d['kg'],d['shape'],d['steps'],d['friction']), (120,'short',200,.3))
        self.assertEqual([(r['case'],r['order'],r['stepMm'],r['planeMm']) for r in d['rows']],
                         [('control','LDB',0,155),('revised','LBD',10,155)])
        for k in ('loadedMotion','frameClearance','physicalFit','pricedDrive'):
            self.assertIsNone(d[k])

    def test_shared_remote_endpoints(self):
        reference = study.load.p.pitch.floor.frame.g.a.base.trial.reference
        self.assertEqual(reference(60)['ends'],reference(120)['ends'])

    def test_archived_pack_and_signed_row_transfer(self):
        old, = [r for r in study.read(study.pack.OUTPUT)['rows']
                if (r['kg'],r['shape'],r['pairKg'])==(120,'short',8.56)]
        for k in ('gearKg','upperKg','upper','heelMm'):
            self.assertEqual(self.control[k],old[k])
        for row in self.data['rows']:
            self.assertAlmostEqual(row['upperKg']+row['lowerKg'],120+old['gearKg'])
            self.assertAlmostEqual(row['lowerKg'],old['lowerKg'],places=11)
        actual = old['upperKg']*(np.array(self.revised['upper'])-old['upper'])
        drive = 2.84+3.2*.45359237
        np.testing.assert_allclose(actual,[.153*drive-.1554*8.56,.01*(drive+8.56)],atol=1e-12,rtol=0)
        self.assertTrue(10<self.control['heelMm']<11)
        self.assertTrue(14<self.revised['heelMm']<15)

    def test_two_stage_inertia(self):
        # First apply only the signed brake and pack changes about the new
        # centre. Then translate the two rows, independently of the generator.
        cfg,base,tips,_ = study.study.transfer(120,'short')
        items = study.read('project/nine-boxes.json')['layouts']['flat']['items']
        a,b = self.control,self.revised
        def tensor(x):
            p = np.asarray(x)
            return np.eye(3)*np.dot(p,p)-np.outer(p,p)
        c,d = (np.array([0.,*r['upper']]) for r in (a,b))
        inertia = np.diag(base.upperMass*np.square(cfg['body']['upper_radius_gyration_m']))
        inertia += base.upperMass*tensor(np.array([0.,*base.upper])-c)
        delta = np.zeros((3,3))
        for item in items[4:]:
            name = item['key']
            pos = np.array(item['centre'])/1000-[0,0,.155]
            mass = {'power':3.2*.45359237,'drive':1.42,'brake':4.28}[name]
            prior = {'power':2.5,'drive':1.42,'brake':3.5}[name]
            inertia += (mass-prior)*tensor(pos-c)
            moved = pos+[0.,-.1554 if name=='brake' else .153,.01]
            delta += mass*(tensor(moved-d)-tensor(pos-d))
        np.testing.assert_allclose(inertia.diagonal(),a['upperInertia'],rtol=0,atol=1e-10)
        final = inertia+a['upperKg']*tensor(c-d)+delta
        np.testing.assert_allclose(final.diagonal(),b['upperInertia'],rtol=0,atol=1e-10)
        for row in (a,b):
            changed,m,ends,match = study.prepare(row['case'])
            self.assertEqual(tips,ends)
            self.assertEqual(changed['geometry'],cfg['geometry'])
            self.assertEqual(changed['drive'],cfg['drive'])
            self.assertEqual(m.lower,base.lower)
            self.assertEqual(match,row['matchM'])
            self.assertEqual(study.motion.experiment.targets((changed,m,ends,match))[2]['referenceM'],
                             row['referenceM'])

    def test_reverse_and_rejected_readings(self):
        for r in self.data['rows']:
            self.assertIsNone(r['stop'])
            for key in ('start','outbound','full','reverse'):
                self.assertLess(max(r[key]['linear'],r[key]['angular']),1e-6)
            self.assertEqual((r['start']['mode'],r['start']['pullN']),('flat',40.))
            self.assertEqual(r['full']['loadN'],0.)
            for key in ('full','outbound'):
                self.assertFalse(r[key]['stationary'])
                self.assertEqual(r[key]['targetStop'],'No stationary contact')
                self.assertIsNone(r[key]['finalEstimateMm'])
            back = r['reverse']
            self.assertEqual(back['lineShare'],.995)
            self.assertAlmostEqual(back['loadN'],.005*(r['gearKg']+120)*9.80665)
            self.assertEqual(back['loadN'],r['outbound']['loadN'])
            self.assertLess(r['outbound']['changeMm'],0.)
            self.assertGreater(back['changeMm'],0.)
            self.assertEqual(back['mode'],'stick')
            self.assertTrue(back['stationary'])
            self.assertIsNone(back['targetStop'])
            self.assertGreater(back['finalEstimateMm'],back['paidMm'])
            self.assertAlmostEqual(1000*(r['referenceM']-r['matchM']),back['changeMm'])
            for sample in (back,r['outbound']):
                self.assertEqual([x['stepDeg'] for x in sample['pitch']],[.01,.005])
                for x in sample['pitch']:
                    self.assertEqual(x['feasible'],1)
                    self.assertTrue(x['uniqueWithWall'])
                    self.assertLess(abs(x['positionErrorMm'][0]),1e-7)


if __name__=='__main__':
    unittest.main()
