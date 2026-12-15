"""Offline paired checks for the 10 m short 60 kg return."""
from math import isfinite
import unittest

import numpy as np

from scripts import nine_short_stock as study, test_nine_range_landing as landing
from scripts import test_nine_tall as motion


class ShortStock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.static = cls.data['static']
        cls.rows = cls.data['rows']
        cls.control = {r['dt']:r for r in study.read('project/nine-row-motion.json')['rows']
                       if r['case']=='revised'}
        cls.moments = {r['stepMs']/1000:r for r in study.read('project/nine-stock-moments.json')['rows']
                       if r['kg']==60 and r['shape']=='short'}

    def test_controls(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertCountEqual(self.data['control'],list(self.control.values()))
        self.assertCountEqual(self.control,(.00025,.0005))
        self.assertCountEqual(self.moments.keys(),self.control.keys())
        for key in ('physicalFit','rangeValidated','requiredReserveM'):
            self.assertIsNone(self.data[key])
        self.assertCountEqual([r['dt'] for r in self.rows],(.00025,.0005))
        for dt,control in self.control.items():
            self.assertEqual(control['rawHash'],self.moments[dt]['rawHash'])
            self.assertEqual(control['summary']['stage'],'complete')
            self.assertEqual(control['summary']['freeMs'],{.00025:34.,.0005:33.}[dt])
        for key in ('ascentHash','rawHash'):
            hashes = [r[key] for r in [*self.control.values(),*self.rows]]
            self.assertEqual(len(set(hashes)),4)
            for digest in hashes:
                self.assertRegex(digest,r'^[0-9a-f]{64}$')

    def test_transfer_at_each_step(self):
        s = self.static
        self.assertEqual((s['kg'],s['case'],s['order'],s['stepMm'],s['planeMm']),
                         (60,'revised','LBD',10,155))
        saved = (50-10)*study.read('project/nine-stock.json')['kgPerM']
        self.assertAlmostEqual(saved,3.28)
        self.assertAlmostEqual(saved,self.data['savedKg'])
        for r in self.rows:
            dt = r['dt']
            self.assertEqual((r['kg'],r['shape']),(60,'short'))
            prior = self.control[dt]
            lighter = self.moments[dt]['lighter']
            self.assertAlmostEqual(s['heelMm'],lighter['heelMm'])
            self.assertTrue(0<s['heelMm']<self.moments[dt]['original']['heelMm'])
            self.assertAlmostEqual(s['gearKg'],prior['gearKg']-saved)
            for key in ('case','planeMm','stepMm','order','gearKg','matchM','referenceM'):
                self.assertEqual(r[key],s[key])
            for trial,ref in ((prior,self.moments[dt]['original']),(r,lighter)):
                b = trial['body']
                self.assertAlmostEqual(b['movingKg'],60+trial['gearKg'])
                self.assertAlmostEqual(b['lowerKg']+b['upperKg'],b['movingKg'])
                self.assertEqual((b['ratio'],b['capacityAh']),(16,9))
                for key in ('totalKg','lowerKg','upperKg','lowerCentre','upperCentre',
                            'lowerInertia','upperInertia'):
                    np.testing.assert_allclose(b[key],ref[key],rtol=0,atol=1e-10)

    def test_control_sampling_limits(self):
        # The archived 50 m runs retain ten transfer samples. Positive values
        # there cannot rule out a zero reaction between those observations.
        support = self.data['controlSupport']
        self.assertCountEqual([r['dt'] for r in support],self.control.keys())
        for r in support:
            self.assertEqual(r['rawHash'],self.control[r['dt']]['rawHash'])
            self.assertEqual(r['transferSamples'],10)
            self.assertGreater(r['sampledMinWallN'],0)
            self.assertIsNone(r['zeroWallMs'])
            self.assertEqual(r['pause']['count'],round(1/r['dt'])+1)
            self.assertGreater(r['pause']['minWallN'],0)

    def test_static_gate_and_inventory(self):
        s = self.static
        self.assertIsNone(s['stop'])
        self.assertEqual(s['start']['mode'],'flat')
        self.assertEqual(s['full']['loadN'],0.)
        self.assertEqual(s['outbound']['mode'],'slide')
        self.assertEqual(s['outbound']['targetStop'],'No stationary contact')
        self.assertEqual(s['outbound']['loadN'],s['reverse']['loadN'])
        self.assertEqual(s['reverse']['mode'],'stick')
        self.assertIsNone(s['reverse']['targetStop'])
        for key in ('outbound','reverse'):
            self.assertGreater(s[key]['wallN'],0)
            for pitch,step in zip(s[key]['pitch'],(.01,.005),strict=True):
                self.assertEqual((pitch['stepDeg'],pitch['uniqueWithWall']),(step,True))
        self.assertAlmostEqual(s['reverse']['loadN'],.005*(60+s['gearKg'])*9.80665)
        self.assertAlmostEqual(s['reverse']['paidMm'],1000*s['referenceM'])
        for r in self.rows:
            self.assertEqual(r['target']['groundN'],s['reverse']['loadN'])
            self.assertAlmostEqual(r['events'][0]['loadN'],s['start']['loadN'],delta=1e-6)
            lo,hi = r['paidRangeM']
            self.assertEqual(r['availableEachM'],5.)
            self.assertTrue(0<lo<hi<=5.)
            for sample in (s['start'],r['reading']):
                self.assertTrue(lo-1e-10<=sample['paidMm']/1000<=hi+1e-10)

    test_steps_and_interruptions = motion.TallMotion.test_steps_and_interruptions


class ShortLanding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = study.read(study.OUTPUT)['rows']
        cls.source = {r['dt']:r for r in rows}
        cls.rows = [r['landing'] for r in rows]

    def test_landing_identity(self):
        for r in self.rows:
            dt = r['dt']
            run = self.source[dt]
            for key in ('summary','rawHash','pause'):
                self.assertEqual(r[key],run[key])
            self.assertEqual(run['summary']['stage'],'complete')
            self.assertEqual(r['pause']['count'],round(1/dt)+1)
            self.assertRegex(r['floorHash'],r'^[0-9a-f]{64}$')
            self.assertEqual(r['firstTick'],run['summary']['landing']['first']['tick'])
            self.assertEqual(r['lastTick']-r['firstTick'],round(.5/dt))
            self.assertEqual(len(r['floorN']),round(.5/dt))
            self.assertTrue(all(isfinite(f) and f>=0 for f in r['floorN']))
            for e in run['events']:
                if e['s']>=run['summary']['firstS']:
                    i = round(e['s']/dt)-r['firstTick']
                    self.assertEqual(r['floorN'][i],e['loadN'])

    def test_wall_support_through_last_sample(self):
        for r in self.rows:
            dt = r['dt']
            t22,t23,t24 = [round(t/dt) for t in (22,23,24)]
            transfer,hold = r['support']
            self.check_interval(r,r['toReading'],r['firstTick'],t22)
            self.check_interval(r,transfer,t22,t23)
            self.check_interval(r,hold,t23,t24)
            self.assertEqual(transfer['freeMs']+hold['freeMs'],0)
            end = r['snapshots'][-1]
            self.assertEqual(min(hold['minWallN'],end['wallN']),r['pause']['minWallN'])
            peak = max(r['toReading']['peakN'],transfer['peakN'],hold['peakN'],end['floorN'])
            self.assertEqual(peak,self.source[dt]['stats']['peakReturnLoadN'])
            self.assertEqual(r['wallGaps'],[])
            for sample in r['snapshots']+r['peakSamples']:
                self.assertGreater(sample['wallN'],0)
            self.assertEqual(r['summary']['freeMs'],{.00025:34.75,.0005:33.5}[dt])

    check_interval = landing.RangeLanding.check_interval
    test_cumulative_windows = landing.RangeLanding.test_cumulative_windows
    test_contacts_and_gaps_from_force = landing.RangeLanding.test_contacts_and_gaps_from_force
    test_snapshots = landing.RangeLanding.test_snapshots


if __name__=='__main__':
    unittest.main()
