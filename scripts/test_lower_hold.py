"""Verify the one configuration change and the full hold grid."""
from itertools import product
import unittest

from scripts import lower_hold as h


class LowerHold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = h.READ(h.OUTPUT)
        cls.rows = cls.d['rows']

    def test_inputs(self):
        self.assertEqual(self.d['sources'],h.sources())
        self.assertEqual(len(self.rows),9)
        grid = {(r['kg'],r['dt']) for r in self.rows}
        self.assertEqual(grid,set(product((60,90,120),(.001,.0005,.00025))))
        with h.run.replay.inputs() as folders:
            for r in self.rows:
                kg,dt = r['kg'],r['dt']
                cfg = h.config(folders['reference'],kg,dt)
                self.assertEqual(r['mode'],'lower')
                self.assertEqual(r['offsetMm'],0.)
                self.assertEqual(cfg['equipment']['mass_kg'],30.)
                self.assertAlmostEqual(cfg['equipment']['lower_fraction']*30,7.01)
                self.assertAlmostEqual(r['lowerMassKg'],.55*kg+7.01)
                self.assertAlmostEqual(r['upperMassKg'],.45*kg+22.99)
                self.assertEqual(r['inputHash'],h.run.prior.DIGEST(cfg))
                self.assertEqual(r['adjustedHash'],h.run.prior.DIGEST(h.base.translate(cfg,r['shiftMm'])))
                cfg['equipment']['lower_fraction'] = .2
                self.assertEqual(h.run.prior.DIGEST(cfg),h.previous(kg,dt)['inputHash'])

    def test_contact(self):
        self.assertTrue(self.d['passed'])
        for r in self.rows:
            self.assertTrue(r['continuous'] and r['lateHold'] and r['startGood'] and all(r['gates'].values()))
            self.assertTrue(r['ready'])
            self.assertEqual(r['lossTicks'],[])
            self.assertEqual(r['badChecks'],0)
            self.assertEqual(r['checks'],5*round(4/r['dt'])+14)
            self.assertLess(abs(r['after']['errorN']),1e-6)
            self.assertLess(r['maxPowerError'],1e-9)
            self.assertLess(r['peakUse'],.8)
            self.assertGreater(r['minPointN'],0)
            self.assertGreaterEqual(r['minShare'],.1)
            self.assertEqual(r['after']['loadsN'],r['startN'])
            self.assertAlmostEqual(sum(r['startN']),r['after']['lineN'],delta=1e-6)
            self.assertEqual([r['samples'][i][0] for i in (0,-1)],[0,4000])
            fine, = [q for q in self.rows if q['kg']==r['kg'] and q['dt']==.00025]
            self.assertAlmostEqual(r['peakStateRowN'],fine['peakStateRowN'],delta=.001)
