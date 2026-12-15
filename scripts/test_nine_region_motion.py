"""Offline gate, carried-mass and capacity checks for the mirrored region."""
from itertools import product
from math import cos, fsum, sin
import unittest
from unittest.mock import patch

import numpy as np

from scripts import nine_region_motion as study, test_nine_site_stock as site


LABELS = {.93:15/45,1.47:30/115}
STEPS = (.00025,.0005)


def project(local,flat):
    """Convert a centre-to-joint vector to a centre in the standing drawing."""
    y,z = local[-2:]
    return np.array([z*sin(flat)-y*cos(flat),-y*sin(flat)-z*cos(flat)])


class Admission(unittest.TestCase):
    def test_capacity_uses_minimum_paid_and_both_sides(self):
        self.assertIsNone(study.select([]))
        self.assertEqual(study.select([1.47]),1.47)
        self.assertEqual(study.select([1.47,.93]),.93)
        for kg,ratio in LABELS.items():
            for pair_litres in (6*ratio-1e-4,6*ratio,6*ratio+1e-4):
                result = study.capacity([2.,3.],kg,pair_litres)
                self.assertEqual(result['storedPairM'],6.)
                self.assertAlmostEqual(result['volumeNeededL'],6*ratio)
                self.assertEqual(result['observedWithin'],pair_litres>=6*ratio)
                self.assertAlmostEqual(result['roomL'],pair_litres-6*ratio)
            for invalid in ([2.,1.],[-1.,3.],[2.,5.1]):
                with self.assertRaises(ValueError):
                    study.capacity(invalid,kg,5.)

    def test_denied_gate_cannot_emit_trials(self):
        denied = dict(accepted=False,enclosureKg=None,stop='Rejected')
        with patch.object(study,'sources',return_value={}), \
             patch.object(study,'gate',return_value=denied), \
             patch.object(study,'summarize',side_effect=AssertionError('unexpected trial')):
            result = study.report(None)
        self.assertEqual(result['rows'],[])
        self.assertEqual(result['gate'],denied)

    def test_reject_same_volume_in_different_cells(self):
        saved = dict(gridPoses=7912,neighbors=6,unknown=True,cells=[[1,2,3]],perSideL=.01)
        rebuilt = dict(saved,cells=[[2,2,3]])
        with patch.object(study,'read',return_value=saved), \
             patch.object(study.region,'report',return_value=rebuilt):
            with self.assertRaisesRegex(ValueError,'Different geometry'):
                study.gate()

    def test_one_failed_static_case_blocks_the_pair(self):
        field = dict(gridPoses=7912,neighbors=6,unknown=True,cells=[[1,2,3]],perSideL=.01)
        dimensions = dict(cellsPerSide=1,perSideL=.01)
        data = dict(sources={},region=dimensions,matches=[],eligible=[.93])
        def reference(shape,dt,added):
            control = study.runs.control(shape,dt)
            failed = shape=='tall' and dt==.0005
            return dict(rawHash=control['rawHash'],gearKg=control['gearKg']+added,
                        storedKg=.3,activeKg=.52,
                        static=dict(kg=control['kg'],heelMm=1.,stop='test' if failed else None))
        with patch.object(study,'read',side_effect=lambda path:data if path==study.MASS else field), \
             patch.object(study.region,'report',return_value=field), \
             patch.object(study.mass,'sources',return_value={}), \
             patch.object(study.mass,'inputs',return_value=(dimensions,[],[.93])), \
             patch.object(study,'reference',reference):
            gate = study.gate()
        self.assertFalse(gate['accepted'])
        self.assertEqual(len(gate['checks']),4)
        self.assertTrue(gate['stop'])


class RegionMotion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.cases = cls.data['rows']
        cls.gate = cls.data['gate']
        cls.mass = study.read('project/nine-region-mass.json')
        cls.controls = {(shape,r['dt']):r for shape,path in (
            ('short','project/nine-short-stock.json'),('tall','project/nine-stock-motion.json'))
            for r in study.read(path)['rows']}
        cls.tall = {r['dt']:r for r in study.read('project/nine-light-landing.json')['rows']}

    def test_gate_and_grid(self):
        self.assertEqual(self.data['sources'],study.sources())
        for key in ('rangeValidated','physicalFit','requiredReserveM','peakConverged'):
            self.assertIsNone(self.data[key])
        self.assertEqual(self.gate,study.gate())
        field = study.read('project/nine-region.json')
        count = len(field['cells'])
        self.assertEqual(count,self.gate['cellsPerSide'])
        self.assertAlmostEqual(self.gate['volumeAvailableL'],2*count*field['stepMm']**3/1e6)
        demand = {v['basis']:v['cellsPerSide'] for v in field['comparisons'] if v['carriedM']==10}
        prices = study.read('project/nine-split-budget.json')['rows']
        eligible = [p['pairKg'] for p in prices if p['carriedM']==10 and p['pairKg'] is not None
                    and demand[p['name']]<=count]
        selected = min(eligible,default=None)
        self.assertEqual(self.gate['enclosureKg'],selected)
        checks = [v for v in self.mass['rows'] if v['addedKg']==selected]
        if selected is not None:
            self.assertCountEqual([(v['kg'],v['dt']) for v in checks],product((60,120),STEPS))
        self.assertEqual(self.gate['accepted'],bool(checks) and all(not v['static']['stop'] for v in checks))
        if not self.gate['accepted']:
            self.assertTrue(self.gate['stop'])
            self.assertEqual(self.cases,[])
            return
        self.assertIsNone(self.gate['stop'])
        self.assertCountEqual([(r['shape'],r['dt']) for r in self.cases],
                              product(('short','tall'),STEPS))
        self.assertEqual(self.gate['volumeAvailableL'],2*self.mass['region']['perSideL'])
        self.assertEqual({r['enclosureKg'] for r in self.cases},{self.gate['enclosureKg']})

    check_interval = site.SiteStock.check_interval
    check_metrics = site.SiteStock.check_metrics

    def test_paired_observations(self):
        for r in self.cases:
            shape,dt = r['shape'],r['dt']
            control = self.controls[shape,dt]
            self.assertEqual(r['controlHash'],control['rawHash'])
            obs = control['landing'] if shape=='short' else self.tall[dt]
            self.assertEqual(obs['rawHash'],control['rawHash'])
            self.check_metrics(r['controlMetrics'],obs,control)
            t = r['trial']
            self.assertEqual((t['shape'],t['kg'],t['dt']),(shape,control['kg'],dt))
            self.assertNotEqual(t['rawHash'],r['controlHash'])
            self.assertEqual(t['gearKg'],r['static']['gearKg'])
            self.assertAlmostEqual(t['events'][0]['loadN'],r['static']['start']['loadN'],delta=1e-6)
            if t['summary']['stop']:
                self.assertIsNone(t['landing'])
                self.assertIsNone(r['trialMetrics'])
                self.assertNotEqual(t['summary']['stage'],'complete')
            else:
                self.assertEqual(t['summary']['endS'],24.)
                self.assertEqual(t['landing']['rawHash'],t['rawHash'])
                self.assertEqual(t['pause']['count'],round(1/dt)+1)
                self.check_metrics(r['trialMetrics'],t['landing'],t)
                start = t['events'][0]['loadN']
                error = max(abs(t['stats'][k]-start) for k in ('minHoldLoadN','maxHoldLoadN'))
                self.assertAlmostEqual(t['pause']['maxLoadErrorN'],error,delta=1e-6)
                for w in t['landing']['windows']:
                    first = t['landing']['firstTick']
                    self.check_interval(t['landing'],w,first,first+round(w['ms']/1000/dt))

    def test_recorded_capacity(self):
        for r in self.cases:
            t = r['trial']
            self.assertEqual(r['capacityThroughS'],t['summary']['endS'])
            self.assertEqual((r['availableEachM'],t['availableEachM']),(5.,5.))
            lo,hi = t['paidRangeM']
            self.assertTrue(0<lo<hi<=5)
            stored = 10-2*lo
            needed = stored*LABELS[r['enclosureKg']]
            available = 2*self.mass['region']['perSideL']
            self.assertAlmostEqual(r['storedPairM'],stored)
            self.assertAlmostEqual(r['volumeAvailableL'],available)
            self.assertAlmostEqual(r['volumeNeededL'],needed)
            self.assertAlmostEqual(r['roomL'],available-needed)
            self.assertEqual(r['observedWithin'],needed<=available)

    def test_static_to_motion_transfer(self):
        models = study.read('project/posture-path.json')['cases']
        for r in self.cases:
            shape,kg,dt,added = r['shape'],r['kg'],r['dt'],r['enclosureKg']
            control = self.controls[shape,dt]
            before,after = control['body'],r['trial']['body']
            expected, = [v for v in self.mass['rows']
                         if (v['kg'],v['dt'],v['addedKg'])==(kg,dt,added)]
            self.assertEqual(r['static'],expected['static'])
            self.assertEqual(r['frozen'],{k:v for k,v in expected.items() if k!='static'})
            self.assertIsNone(r['static']['stop'])
            self.assertEqual(r['frozen']['rawHash'],control['rawHash'])
            for key in ('upperKg','upperCentre','upperInertia','ratio','capacityAh'):
                np.testing.assert_allclose(before[key],after[key],atol=1e-10,rtol=0)
            for key in ('lowerKg','totalKg','movingKg'):
                self.assertAlmostEqual(before[key]+added,after[key])
            model, = [p['model'] for p in models if (p['profile'],p['kg'])==(shape,kg)]
            flat = model['flat']
            old = project(before['lowerCentre'],flat)
            new = project(after['lowerCentre'],flat)
            pre = project(model['lower'],flat)
            region = self.mass['region']
            centre = np.array(region['centreMm'])/1000
            stored = .082*(10-2*control['reading']['paidMm']/1000)
            self.assertAlmostEqual(expected['storedKg'],stored)
            np.testing.assert_allclose(new*1000,expected['lowerMm'],atol=1e-8,rtol=0)
            # Sum signed moments around the new centre. The old point of
            # stored inventory leaves and the enclosure enters only once.
            terms = [(before['lowerKg'],old),(-stored,pre),(added+stored,centre)]
            np.testing.assert_allclose(sum(m*(p-new) for m,p in terms),0,atol=1e-10,rtol=0)
            inertia = before['lowerInertia'][0]+fsum(m*((p-new)@(p-new)) for m,p in terms)
            inertia += (stored+added)*region['spreadM2']
            self.assertAlmostEqual(after['lowerInertia'][0],inertia,places=10)


if __name__=='__main__':
    unittest.main()
