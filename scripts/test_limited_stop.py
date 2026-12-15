"""Offline checks on two independent unoccupied 120 kg comparisons."""
import unittest
from scripts import limited_stop as stop, heavy_return as heavy


class StopStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = stop.read(stop.OUTPUT)
        cls.old = stop.read(stop.loss.OUTPUT)
        cls.work = stop.read(stop.energy.OUTPUT)

    def test_approach(self):
        self.assertEqual(self.result['sources'],stop.sources())
        self.assertEqual(self.result['limitNm'],40)
        self.assertEqual([r['dt'] for r in self.result['rows']],[.00025])
        failed, = self.result['incomplete']
        self.assertEqual(failed['failure'],'TimeoutError: 10 minute case budget')
        self.assertEqual(failed['dt'],.000125)
        self.assertLess(failed['endS'],failed['triggerS'])
        self.assertAlmostEqual(failed['lastTick']*failed['dt'],failed['endS'])
        self.assertGreater(failed['matchedFrames'],0)
        self.assertIsNone(failed['dropMm'])
        self.assertFalse(failed['passed'])
        self.assertIsNone(self.result['pair'])
        for r in self.result['rows']:
            base, = [b for b in self.old['rows'] if b['kg']==120 and b['dt']==r['dt']]
            original, = [b for b in self.work['rows'] if b['traceHash']==r['originalHash']]
            self.assertEqual(original['framesHash'],base['framesHash'])
            for key in ('kg','dt','triggerS','prefixHash','startMm','startDownSpeed','endS'):
                self.assertEqual(base[key],r[key])
            self.assertNotEqual(r['framesHash'],base['framesHash'])
            self.assertAlmostEqual(r['unchangedSteps']*r['dt'],r['triggerS']+r['firstLimitAfterS'])
            self.assertTrue(0<r['firstLimitAfterS']<r['requestFullS'])
            self.assertEqual(r['passed'],all(r['checks'].values()))
            self.assertEqual(r['checks']['numerical'],
                             all(r['energy'][k]<=v for k,v in self.old['limits'].items()))
            for k,v in r['changes'].items():
                self.assertAlmostEqual(v,r[k]-base[k])

    def test_work_and_motion(self):
        for r in self.result['rows']:
            self.assertLess(r['auditError'],1e-8)
            self.assertEqual(set(r['sides']),{'left','right'})
            self.assertAlmostEqual(sum(v['workJ'] for v in r['sides'].values()),r['brakeJ'])
            for v in r['sides'].values():
                self.assertTrue(0<v['workJ']<=40*v['angleRad'])
                self.assertLess(v['maxStepErrorJ'],1e-10)
                self.assertGreater(v['lastMotionS'],r['firstLimitAfterS'])
            self.assertAlmostEqual(max(y for x,y in r['plot']),r['dropMm'],places=3)
            self.assertAlmostEqual(r['startMm']-r['minimumHeightMm'],r['dropMm'])
            self.assertLess(r['firstLow']['timeS'],r['dropAtS'])
            self.assertLessEqual(r['firstLow']['dropMm'],r['dropMm'])
            self.assertGreater(r['firstLow']['timeS'],r['oldFirstLow']['timeS'])
            self.assertGreater(r['changes']['dropMm'],0)
            self.assertLess(r['changes']['peakTensionN'],0)
            self.assertTrue(r['passed'])
            self.assertAlmostEqual(r['dropMm'],83.22,places=2)
        self.assertFalse(self.old['pairs'][1]['passed'])


class HeavyReturn(unittest.TestCase):
    def test_hindsight(self):
        data = heavy.read(heavy.OUTPUT)
        self.assertEqual(data['sources'],heavy.sources())
        self.assertEqual(len(data['runs']),2)
        for r in data['runs']:
            earlier, = [v for v in heavy.read(heavy.study.OUTPUT)['runs']
                        if v['dt']==r['dt'] and v['kg']==120]
            expected, = [v for v in heavy.read(heavy.study.stance.OUTPUT)['cases']
                         if v['dt']==r['dt'] and v['kg']==120]
            self.assertAlmostEqual(r['targetMm'],expected['after']['paidMm'])
            self.assertEqual(r['earlierTargetMm'],earlier['targetMm'])
            self.assertEqual(r['method'],'hindsight')
            self.assertEqual(r['trace'][:221],earlier['trace'][:221])
            self.assertEqual(r['observation']['impulseNs'],earlier['observation']['impulseNs'])
            self.assertEqual(r['observation']['freeAfterWindowS'],earlier['observation']['freeAfterWindowS'])
            self.assertLess(r['stats']['maxResidualJ'],.003)
            self.assertLess(r['stats']['maxDriveErrorJ'],1e-8)
            self.assertIsNone(r['stop'])
            self.assertEqual(r['end'],24.)
            self.assertEqual(r['pause']['count'],round(1/r['dt'])+1)
            self.assertGreater(r['minimumFloorAfter22N'],0)
            self.assertGreater(r['pause']['minWallN'],117)
            self.assertLess(r['pause']['maxLoadErrorN'],1.3)
            self.assertGreater(earlier['pause']['maxLoadErrorN'],234)
            self.assertAlmostEqual(r['trace'][-1]['pullN'],40,places=4)
            self.assertTrue(.266<r['targetMm']-r['earlierTargetMm']<.267)
