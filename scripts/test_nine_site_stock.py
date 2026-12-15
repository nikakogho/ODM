"""Check four off-wearer mass comparisons against their 10 m controls."""
from itertools import product
from math import fsum
import unittest

import numpy as np

from scripts import nine_site_stock as study, test_nine_range_landing as landing
from scripts import test_nine_tall as motion


class SiteStock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.cases = cls.data['rows']
        cls.rows = [case['trial'] for case in cls.cases if case['trial']]
        cls.controls = {(shape,r['dt']):r for shape,path in (
            ('short','project/nine-short-stock.json'),('tall','project/nine-stock-motion.json'))
            for r in study.read(path)['rows']}
        cls.density = study.read('project/nine-stock.json')['kgPerM']

    def test_controls_and_grid(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['gramsPerM'],1000*self.density)
        self.assertEqual(self.data['inventoryM'],10.)
        self.assertEqual(self.data['priceChangeUsd'],0.)
        for key in ('physicalFit','rangeValidated','requiredReserveM','siteCostUsd'):
            self.assertIsNone(self.data[key])
        self.assertCountEqual([(r['shape'],r['dt']) for r in self.cases],
                              product(('short','tall'),(.00025,.0005)))
        tall = {r['dt']:r for r in study.read('project/nine-light-landing.json')['rows']}
        for r in self.cases:
            shape,dt = r['shape'],r['dt']
            old = self.controls[shape,dt]
            self.assertEqual(r['kg'],60 if shape=='short' else 120)
            self.assertEqual((r['controlHash'],r['controlGearKg']),(old['rawHash'],old['gearKg']))
            self.assertEqual(r['controlPaidRangeM'],old['paidRangeM'])
            baseline = tall[dt] if shape=='tall' else old['landing']
            for key in ('rawHash','summary','pause'):
                self.assertEqual(baseline[key],old[key])
            self.assertEqual(old['summary']['stage'],'complete')
            self.check_metrics(r['controlMetrics'],baseline,old)
            self.check_metrics(r['trialMetrics'],r['trial']['landing'],r['trial'])
        hashes = [r['rawHash'] for r in [*self.controls.values(),*self.rows]]
        self.assertEqual(len(set(hashes)),8)
        for digest in hashes:
            self.assertRegex(digest,r'^[0-9a-f]{64}$')

    def check_metrics(self,metrics,obs,run):
        dt = run['dt']
        loads = obs['floorN']
        self.assertAlmostEqual(metrics['freeMs'],loads.count(0)*dt*1000)
        self.assertEqual(metrics['floorGaps'],run['summary']['gaps'])
        self.assertAlmostEqual(metrics['impulse250Ns'],fsum(loads[:round(.25/dt)])*dt)
        self.assertEqual(metrics['wallGaps'],obs['wallGaps'])
        transfer,hold = obs['support']
        self.check_interval(obs,transfer,round(22/dt),round(23/dt))
        self.check_interval(obs,hold,round(23/dt),round(24/dt))
        self.assertEqual(metrics['transferWallMinN'],transfer['minWallN'])
        self.assertEqual(metrics['transferZeroMs'],transfer['zeroWallMs'])
        self.assertEqual(metrics['holdWallMinN'],min(hold['minWallN'],obs['snapshots'][-1]['wallN']))
        percent = 100*run['stats']['minHoldLoadN']/run['events'][0]['loadN']
        self.assertAlmostEqual(metrics['holdFloorMinPercent'],percent)

    def test_frozen_inventory_and_payout(self):
        self.assertAlmostEqual(self.density,.082)
        for r in self.cases:
            old = self.controls[r['shape'],r['dt']]
            s,trial = r['static'],r['trial']
            self.assertIsNone(s['stop'])
            self.assertEqual((old['availableEachM'],r['availableEachM'],trial['availableEachM']),
                             (5.,5.,5.))
            peak = 2*old['paidRangeM'][1]
            self.assertAlmostEqual(r['frozenKg'],peak*self.density,places=11)
            self.assertAlmostEqual(r['offWearerKg'],(10-peak)*self.density,places=11)
            self.assertAlmostEqual(s['gearKg']+r['offWearerKg'],old['gearKg'])
            self.assertAlmostEqual(s['gearKg'],trial['gearKg'])
            lo,hi = trial['paidRangeM']
            self.assertTrue(0<lo<hi<=5.)
            self.assertAlmostEqual(r['actualMaxKg'],2*hi*self.density,places=11)
            self.assertAlmostEqual(r['actualMinusFrozenKg'],(2*hi-peak)*self.density,places=11)
            self.assertAlmostEqual(r['actualMinusFrozenKg'],0,places=11)
            self.assertAlmostEqual(s['start']['loadN'],trial['events'][0]['loadN'],delta=1e-6)
            self.assertAlmostEqual(s['start']['paidMm'],1000*hi)
            self.assertTrue(lo<=trial['reading']['paidMm']/1000<=hi)
            for key in ('case','order','planeMm','stepMm','referenceM','matchM'):
                self.assertEqual(s[key],trial[key])

    def test_restore_original_moments(self):
        paths = study.read('project/posture-path.json')['cases']
        for r in self.cases:
            shape,kg,dt = r['shape'],r['kg'],r['dt']
            ref, = [p['model'] for p in paths if (p['profile'],p['kg'])==(shape,kg)]
            point = np.array([0.,*ref['lower']])
            old = self.controls[shape,dt]['body']
            trial = r['trial']
            self.assertEqual((trial['shape'],trial['kg'],trial['dt']),(shape,kg,dt))
            b,removed = trial['body'],r['offWearerKg']
            self.assertAlmostEqual(b['totalKg'],kg+trial['gearKg'])
            self.assertEqual(b['totalKg'],b['movingKg'])
            for key in ('lowerKg','movingKg','totalKg'):
                self.assertAlmostEqual(b[key]+removed,old[key])
            for key in ('upperKg','upperCentre','upperInertia','ratio','capacityAh'):
                np.testing.assert_allclose(b[key],old[key],atol=1e-11,rtol=0)
            # Add the omitted inventory back about the old centre. The
            # translated remaining mass also contributes to the inertia.
            centre,origin = np.array(b['lowerCentre']),np.array(old['lowerCentre'])
            np.testing.assert_allclose(centre*b['lowerKg']+point*removed,
                                       origin*old['lowerKg'],atol=1e-11,rtol=0)
            for i,value in enumerate(b['lowerInertia']):
                restored = value+sum(b['lowerKg']*(centre[j]-origin[j])**2+
                                     removed*(point[j]-origin[j])**2 for j in range(3) if i!=j)
                self.assertAlmostEqual(restored,old['lowerInertia'][i],places=10)

    test_steps_and_interruptions = motion.TallMotion.test_steps_and_interruptions
    check_interval = landing.RangeLanding.check_interval

    def test_transfer_and_hold(self):
        for trial in self.rows:
            dt = trial['dt']
            observation = trial['landing']
            self.assertEqual(trial['summary']['stage'],'complete')
            self.assertEqual(trial['pause']['count'],round(1/dt)+1)
            for key in ('rawHash','summary','dt','pause'):
                self.assertEqual(observation[key],trial[key])
            self.assertEqual(observation['gaps'],trial['summary']['gaps'])
            self.assertEqual(observation['wallGaps'],[])
            self.assertGreater(trial['summary']['freeMs'],0)
            self.assertAlmostEqual(observation['floorN'].count(0)*dt*1000,trial['summary']['freeMs'])
            first = observation['firstTick']
            self.check_interval(observation,observation['toReading'],first,round(22/dt))
            for w,ms in zip(observation['windows'],(10,25,50,100,150,200,250,500),strict=True):
                self.check_interval(observation,w,first,first+round(ms/1000/dt))
            last = observation['snapshots'][-1]
            hold = observation['support'][1]
            self.assertEqual(min(hold['minWallN'],last['wallN']),trial['pause']['minWallN'])
            lo,hi = trial['paidRangeM']
            for sample in observation['snapshots']+observation['peakSamples']:
                self.assertTrue(lo<=sample['paidM']<=hi)


if __name__=='__main__':
    unittest.main()
