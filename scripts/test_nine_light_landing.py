"""Verify the 10 m landing and the comparison against 32 m at matched times."""
from itertools import groupby
from math import isfinite
import unittest

from scripts import nine_light_landing as study, test_nine_range_landing as prior


class LightLanding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.source = {r['dt']:r for r in study.read('project/nine-stock-motion.json')['rows']}
        cls.other = {r['dt']:r for r in study.read('project/nine-range-landing.json')['rows']}

    # The replay uses the exact same integrator and half-open observation windows.
    check_interval = prior.RangeLanding.check_interval
    test_contacts_and_gaps_from_force = prior.RangeLanding.test_contacts_and_gaps_from_force
    test_cumulative_windows = prior.RangeLanding.test_cumulative_windows
    test_return_and_hold = prior.RangeLanding.test_return_and_hold
    test_snapshots = prior.RangeLanding.test_snapshots
    test_later_load_transfer = prior.RangeLanding.test_later_load_transfer

    def test_replay_identity(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertIsNone(self.data['physicalFit'])
        self.assertIsNone(self.data['peakConverged'])
        self.assertCountEqual([r['dt'] for r in self.rows],(.00025,.0005))
        for r in self.rows:
            dt = r['dt']
            base = self.source[dt]
            self.assertEqual((base['kg'],base['planeMm'],base['availableEachM']),(120,160,5.))
            for key in ('rawHash','summary','pause'):
                self.assertEqual(r[key],base[key])
            for key in ('rawHash','floorHash'):
                self.assertRegex(r[key],r'^[0-9a-f]{64}$')
                self.assertNotEqual(r[key],self.other[dt][key])
            self.assertEqual(r['firstTick'],base['summary']['landing']['first']['tick'])
            self.assertAlmostEqual(r['firstTick']*dt,base['summary']['firstS'])
            self.assertEqual(len(r['floorN']),round(.5/dt))
            self.assertEqual(r['lastTick'],r['firstTick']+len(r['floorN']))
            self.assertTrue(all(isfinite(x) and x>=0 for x in r['floorN']))
            for event in base['events']:
                if event['s']>=base['summary']['firstS']:
                    index = round(event['s']/dt)-r['firstTick']
                    self.assertEqual(r['floorN'][index],event['loadN'])
            self.assertEqual(r['floorN'][0],r['summary']['landing']['peakN'])

    def test_transfer_reactions(self):
        for r in self.rows:
            dt = r['dt']
            t22,t23 = round(22/dt),round(23/dt)
            wall = r['transferWallN']
            self.assertEqual(len(wall),t23-t22)
            self.assertTrue(all(isfinite(x) and x>=0 for x in wall))
            self.assertEqual(min(wall),r['support'][0]['minWallN'])
            self.assertTrue(0<min(wall)<r['pause']['minWallN'])
            self.assertGreater(self.other[dt]['support'][0]['zeroWallMs'],0)
            self.assertEqual(wall.count(0),0)
            self.assertAlmostEqual(wall.count(0)*1000*dt,r['support'][0]['zeroWallMs'])
            gaps = []
            for zero,items in groupby(enumerate(wall,t22),key=lambda pair:pair[1]==0):
                if zero:
                    ticks = [i for i,_ in items]
                    gaps.append([ticks[0],ticks[-1]+1])
            # This also checks there was no extra zero interval between
            # first touchdown and 22 s, or during the final one-second hold.
            self.assertEqual(gaps,r['wallGaps'])
            self.assertGreater(r['toReading']['minWallN'],0)
            self.assertGreater(r['support'][1]['minWallN'],0)
            for sample in r['snapshots']+r['peakSamples']:
                if t22<=sample['tick']<t23:
                    self.assertEqual(sample['wallN'],wall[sample['tick']-t22])
            self.assertEqual(min(r['support'][1]['minWallN'],r['snapshots'][-1]['wallN']),
                             r['pause']['minWallN'])

    def test_paired_zero_load_intervals(self):
        self.assertCountEqual([r['dt'] for r in self.data['comparison']],(.00025,.0005))
        for comparison in self.data['comparison']:
            dt = comparison['dt']
            light, = [r for r in self.rows if r['dt']==dt]
            for key,run in [('ten',light),('thirtyTwo',self.other[dt])]:
                values = comparison[key]
                self.assertEqual(values['gaps'],run['wallGaps'])
                self.assertAlmostEqual(values['zeroMs'],run['support'][0]['zeroWallMs'])
                sampled = [(22+k/10) for k in range(10)
                           if any(a<=round((22+k/10)/dt)<b for a,b in run['wallGaps'])]
                self.assertEqual(values['sampledZeroS'],sampled)
                self.assertEqual(sampled,[22.8] if key=='thirtyTwo' and dt==.00025 else [])
                self.assertEqual(values['floorFreeMs'],run['summary']['freeMs'])
                self.assertEqual(values['impulse250Ns'],run['windows'][-2]['impulseNs'])
                self.assertEqual(values['peak250N'],max(run['floorN'][:round(.25/dt)]))
                self.assertEqual(values['minHoldWallN'],run['pause']['minWallN'])
            # Absolute ticks matter here, since the first touch time varies.
            start = round(22/dt)
            overlap = sum(light['transferWallN'][a-start:b-start].count(0)
                          for a,b in self.other[dt]['wallGaps'])
            self.assertAlmostEqual(comparison['simultaneousZeroMs'],overlap*1000*dt)


if __name__=='__main__':
    unittest.main()
