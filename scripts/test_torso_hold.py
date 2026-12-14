"""Verify fixed-frame holds with the two changed upper centre distances."""
from itertools import product
import unittest

from scripts import torso_hold as t


class TorsoHold(unittest.TestCase):
    def test_grid(self):
        data = t.READ(t.OUTPUT)
        self.assertEqual(data['sources'],t.sources())
        self.assertEqual(data['variants'],t.variants())
        self.assertEqual([data['variants'][k]['heightMm'] for k in t.LEVELS],[348.,379.,420.5])
        self.assertTrue(data['passed'])
        self.assertCountEqual([(r['kg'],r['dt'],r['level']) for r in data['rows']],
                              list(product((60,120),(.001,.0005,.00025),('shorter','longer'))))
        with t.run.replay.inputs() as folders:
            for r in data['rows']:
                kg,dt = r['kg'],r['dt']
                old = t.baseline(kg,dt)
                cfg = t.prior.config(folders['reference'],kg,dt)
                self.assertEqual(t.run.prior.DIGEST(cfg),old['inputHash'])
                self.assertEqual(r['lowerMassKg'],old['lowerMassKg'])
                self.assertEqual(r['upperMassKg'],old['upperMassKg'])
                self.assertAlmostEqual(r['distanceM'],.28*data['variants'][r['level']]['heightMm']/379.)
                cfg['body'][t.KEY][1] = r['distanceM']
                self.assertEqual(t.run.prior.DIGEST(cfg),r['inputHash'])
                self.assertEqual(t.run.prior.DIGEST(t.prior.base.translate(cfg,r['shiftMm'])),r['adjustedHash'])
                self.assertNotEqual(r['endHash'],old['endHash'])
                self.assertTrue(r['continuous'] and r['ready'] and all(r['gates'].values()))
                self.assertEqual(r['checks'],5*round(4/dt)+14)
                self.assertEqual(r['badChecks'],0)
                self.assertEqual(r['lossTicks'],[])
                self.assertLess(r['peakUse'],.8)
                self.assertGreater(r['minPointN'],8.)
                self.assertGreaterEqual(r['minShare'],.1)
                self.assertLess(r['minShare'],old['minShare'])
                self.assertLess(abs(r['after']['errorN']),1e-6)
                self.assertEqual(r['after']['loadsN'],r['startN'])
                self.assertLess(r['maxPowerError'],1e-9)
                fine, = [v for v in data['rows'] if (v['kg'],v['level'],v['dt'])==(kg,r['level'],.00025)]
                self.assertAlmostEqual(r['peakStateRowN'],fine['peakStateRowN'],delta=.001)
                self.assertAlmostEqual(r['minShare'],fine['minShare'],delta=.00001)
