"""Check the virtual return and compare the common ascent with archived costs."""
from math import pi
from types import SimpleNamespace
import unittest

from scripts import stance_return as study

read,replay = study.read,study.replay


class StanceReturn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read(study.OUTPUT)
        cls.runs = cls.report['runs']

    def test_common_motion(self):
        self.assertEqual(self.report['sources'],study.sources())
        base = {(r['kg'],r['dt']):r for r in read(study.checks.OUTPUT)['runs']}
        jobs = {(kg,dt,'sample') for kg,dt in base}
        jobs.update((90,dt,'hindsight') for dt in replay.timed.STEPS)
        self.assertEqual(len(self.runs),8)
        self.assertEqual({(r['kg'],r['dt'],r['method']) for r in self.runs},jobs)
        for r in self.runs:
            old = base[r['kg'],r['dt']]
            self.assertEqual(r['prefixChecked'],481)
            self.assertEqual(r['trace'][:221],old['trace'][:221])
            self.assertEqual(r['firstTouch'],old['firstTouch'])
            self.assertEqual(r['observation']['impulseNs'],old['observation']['impulseNs'])
            self.assertEqual(r['sample']['s'],22)
            self.assertEqual(r['sample']['pullN'],old['trace'][220]['pullN'])
            self.assertEqual(r['trace'][-1]['s'],r['end'])
            self.assertLess(r['stats']['maxDriveErrorJ'],1e-8)
            self.assertLess(r['stats']['maxResidualJ'],.003)

    def test_complete_pause_and_remaining_mismatch(self):
        for r in self.runs:
            self.assertIsNone(r['stop'])
            self.assertEqual(r['end'],24)
            p = r['pause']
            self.assertEqual(p['count'],round(1/r['dt'])+1)
            self.assertGreater(r['minimumFloorAfter22N'],0)
            self.assertGreater(r['minimumPullAfter22N'],39)
            self.assertGreater(p['minWallN'],75)
            err = max(abs(r['stats'][key]-r['initialLoadN'])
                      for key in ('minHoldLoadN','maxHoldLoadN'))
            self.assertAlmostEqual(p['maxLoadErrorN'],err)
            if r['kg']==120:
                self.assertTrue(234<err<236)
                self.assertTrue(158<p['minPullN']<=p['maxPullN']<159)
                self.assertTrue(.055<r['observation']['freeAfterWindowS']<.057)
            else:
                self.assertLess(err,.6 if r['method']=='hindsight' else 5.4)
                self.assertLess(p['maxPullN'],43)
                self.assertEqual(r['observation']['freeAfterWindowS'],0)

    def test_endpoint(self):
        law = SimpleNamespace(base=SimpleNamespace(axial_rigidity_ea_n=1e6),
                              termination_stiffness_n_per_m=5e5)
        target = study.estimate(3,500,40,law)
        self.assertAlmostEqual(3*(1+500/1e6)+500/5e5,target*(1+40/1e6)+40/5e5)
        self.assertEqual(study.finish(22,3,target),(3,0))
        self.assertEqual(study.finish(24,3,target),(target,0))
        self.assertAlmostEqual(study.finish(22.5,3,target)[0],(target+3)/2)

    def test_current_climb_against_partial_inventories(self):
        rows = read('project/line-inventory.json')['inventory']['rows']
        ratings = {r['seller']:r['ratedNm'] for r in rows}
        self.assertEqual(ratings,{'Xrobo':20,'Robokits':15,'Robodo':None})
        budget = read('project/budget.json')
        for row in rows:
            self.assertAlmostEqual(row['twoStockNewUsd']+budget['paid'],row['twoStockWithPaidUsd'])
            self.assertAlmostEqual(row['partialKg']+row['room30Kg'],30)
            self.assertIsNone(row['completeUsd'])
        loads = read('project/geared-screen.json')['loads']
        radius,tail = loads['radiusM'],loads['tailN']
        self.assertEqual((radius,tail,loads['thresholdMps']),(.03,40,.001))
        for r in read(replay.climb.OUTPUT)['runs']+read(replay.previous.OUTPUT)['runs']:
            samples = [p for p in r['trace'] if p['s']>=3 and p['speed']<-.001]
            self.assertEqual(len(samples),303)
            self.assertLess(max(-p['speed'] for p in samples)*30/(pi*radius),37)
            torques = [(p['pullN']-tail)*radius for p in samples]
            self.assertEqual((round(min(torques),2),round(max(torques),2)),
                {60:(12.17,12.24),90:(16.62,16.72),120:(21.07,21.20)}[r['kg']])
            if r['kg']==120:
                self.assertGreater(min(torques),max(x for x in ratings.values() if x))
