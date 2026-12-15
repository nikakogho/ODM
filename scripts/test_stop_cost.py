"""Offline regression checks for price scenarios and interrupted traces."""
import unittest
from scripts import stop_cost as s


class StopCost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = s.read(s.OUTPUT)
        cls.options = cls.record['options']

    def test_inputs(self):
        self.assertEqual(self.record['sources'],s.sources())
        self.assertEqual(self.options,s.compare())
        for r in self.options.values():
            for k in ('installedKg','totalUsd','additionalUsd','compatible'):
                self.assertIsNone(r[k])

    def test_cost_scope(self):
        a,b = self.options['staticExample'],self.options['serviceExample']
        self.assertIsNone(b['prices'])
        self.assertIsNone(s.read(s.INPUT)['staticExample']['dynamicNm'])
        for item,mass in [(a,3.6),(b,20.8)]:
            self.assertAlmostEqual(item['pairKg'],mass)
            self.assertAlmostEqual(item['partialOverKg'],20.79011711+mass)
            self.assertAlmostEqual(item['allowanceCaseKg'],21.96934+mass)
        for key,new in [('twoShort',1661.22),('regular',1516.27),('sale',1461.28)]:
            r = a['prices'][key]
            self.assertAlmostEqual(r['pairUsd'],2*149.86)
            self.assertAlmostEqual(r['newUsd'],new+299.72)
            self.assertAlmostEqual(r['withPaidUsd'],new+299.72+416.29)
            self.assertAlmostEqual(r['roomUsd'],2000-r['withPaidUsd'])
            self.assertAlmostEqual(r['beforeLimiterUsd'],r['roomUsd']+258)
            self.assertLess(r['roomUsd'],0)

    def test_distinct_windows(self):
        j = s.np.array([8.,5.,3.,0.])
        angle = s.np.array([-.3,-.05,-.025,0.])
        peak = s.window(j,angle,.001,2)
        gap = s.window(j,angle,.001,2,40)
        self.assertEqual(peak['workJ'],13)
        self.assertEqual(gap['workJ'],8)
        self.assertAlmostEqual(gap['gapJ'],5)
        self.assertEqual(gap['startAfterS'],.001)

    def test_coverage(self):
        base = {r['traceHash']:r for r in s.read(s.energy.OUTPUT)['rows'] if r['mode']=='loss'}
        self.assertEqual(len(self.record['runs']),5)
        for r in self.record['runs']:
            old = base.pop(r['traceHash'])
            self.assertEqual(r['numerical'],old['numerical'])
            self.assertEqual(r['numerical'],(r['kg'],r['dt'])!=(120,.0005))
            for side in ('left','right'):
                calc = r['sides'][side]
                self.assertLess(calc['frictionErrorJ'],1e-12)
                self.assertAlmostEqual(calc['workJ'],old['periods']['interrupted']['sides'][side]['brakeJ'])
                for x,y,ms in zip(calc['peaks'],calc['gaps'],[10,25,50],strict=True):
                    self.assertEqual(x['ms'],ms)
                    self.assertEqual(y['ms'],ms)
                    self.assertGreaterEqual(x['workJ'],y['workJ'])
                    self.assertGreaterEqual(y['gapJ'],x['workJ']-40*x['angleRad'])
                    self.assertAlmostEqual(y['gapJ'],y['workJ']-40*y['angleRad'])
                    self.assertAlmostEqual(y['effectiveNm'],y['workJ']/y['angleRad'])
                    if r['kg']==120:
                        self.assertLess(x['effectiveNm'],39)
                        self.assertGreater(y['effectiveNm'],51)
                if r['kg']==120:
                    self.assertAlmostEqual(y['startAfterS'],.285)
                    self.assertTrue(2.51<y['gapJ']<2.53)
        self.assertFalse(base)
