"""Check the interval using the recorded total force and resultant height."""
import json
import math
import unittest

from scripts import span_offset as model


class Interval(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((model.DIR/'summary.json').read_bytes())
        cls.runs = json.loads(model.bounds.REPLAY.read_bytes())['runs']
        cls.lo = cls.data['ideal']['lower']['min_m']
        cls.hi = cls.data['ideal']['upper']['max_m']

    def test_receipt_and_limiting_observations(self):
        self.assertEqual(self.data,model.report())
        self.assertEqual(self.data['checks'],11091)
        self.assertLess(0,self.lo)
        self.assertLess(self.lo,self.hi)
        self.assertTrue(self.data['ideal']['feasible'])
        self.assertFalse(self.data['unchanged_pressures_at_zero']['compatible_with_ideal'])
        for name,kg,sign,t in [('lower',120,1,2.48),('upper',60,-1,6.92)]:
            r = self.data['ideal'][name]
            self.assertEqual((r['kg'],r['sign'],r['t_s']),(kg,sign,t))

    def test_solve_forces_independently(self):
        for delta in (self.lo,(self.hi+self.lo)/2,self.hi,self.lo-.00001,self.hi+.00001):
            lowest = 1.
            for run in self.runs:
                for f in run['frames']:
                    a,b = (f[k][1]+delta for k in ('low_contact','high_contact'))
                    force = f['wall_n']
                    u = min(1.,max(0.,f['t']-1.5))
                    amp = run['person_kg']*9.80665*.025*math.sin(math.pi*u/2)**2
                    for tau in (-amp,0.,amp):
                        y = f['cop'][1]+tau/force
                        high = force*(y-a)/(b-a)
                        low = force-high
                        lowest = min(lowest,min(low,high)/force)
                        self.assertAlmostEqual(high*b+low*a,force*f['cop'][1]+tau,delta=1e-9)
                        self.assertLess(max(high,low),1200.)
                        self.assertLess(abs(y-f['com'][1]),.48)
            # The committed pressure centre is rounded to 1e-8 m.
            self.assertEqual(lowest>=.1-1e-7,self.lo<=delta<=self.hi)

    def test_unchanged_pressures_cannot_preserve_nominal_pitch(self):
        for run in self.runs:
            for f in run['frames']:
                a,b = f['low_contact'][1],f['high_contact'][1]
                low,high = f['low_n'],f['high_n']
                moment = low*a+high*b
                extra = (a+self.lo)*low+(b+self.lo)*high-moment
                self.assertGreater(extra,0.)
                self.assertAlmostEqual(extra,self.lo*(low+high),delta=1e-9)
