import math
import unittest
from scripts import n10_held_orbit_bounds as a


class Tests(unittest.TestCase):
    def fixture(self,**changes):
        p=dict(mass=120.,density=.015,length=1.,ea=250000.,gravity=9.81,outlet=.04,x0=1.05,v0=.4)
        p.update(changes);return p

    def test_equilibrium_and_taut_small_oscillation(self):
        p=self.fixture();eq=p['outlet']+p['length']+(p['mass']+p['density']/2)*p['gravity']/p['ea']
        r=a.bounds(**self.fixture(x0=eq,v0=0.))
        self.assertLess(r['maximum_speed_m_s'],1e-13)
        self.assertAlmostEqual(r['minimum_position_m'],eq)
        r=a.bounds(**self.fixture(x0=eq+.001,v0=0.))
        self.assertFalse(r['enters_slack']);self.assertAlmostEqual(r['minimum_position_m'],eq-.001)
        self.assertAlmostEqual(r['period_s'],2*math.pi*math.sqrt((120.+.015/3)/250000.))

    def test_bounds_and_period_against_piecewise_solution(self):
        for velocity in (-.7,0.,.7):
            p=self.fixture(v0=velocity);r=a.bounds(**p)
            self.assertTrue(r['enters_slack'])
            for i in range(301):
                t=r['period_s']*i/300
                exact=a.oracle.trajectory(**p,dt=t)
                self.assertGreaterEqual(exact['position']+1e-13,r['minimum_position_m'])
                self.assertLessEqual(exact['position']-1e-13,r['maximum_position_m'])
                self.assertLessEqual(abs(exact['velocity']),r['maximum_speed_m_s']+1e-12)
            self.assertAlmostEqual(exact['position'],p['x0'],delta=1e-12)
            self.assertAlmostEqual(exact['velocity'],p['v0'],delta=1e-11)

    def test_slack_ballistic_turn_and_peak_tension(self):
        p=self.fixture(x0=1.03,v0=0.);r=a.bounds(**p)
        self.assertAlmostEqual(r['minimum_position_m'],1.03)
        self.assertEqual(r['minimum_tension_N'],0.)
        self.assertAlmostEqual(r['maximum_tension_N'],250000.*(r['maximum_position_m']-1.04))
        self.assertFalse(r['settled_without_dissipation'])

    def test_invalid_or_folded_domain(self):
        for change in (dict(mass=0),dict(v0=float('nan')),dict(density=-1),dict(v0=100.)):
            with self.assertRaises(ValueError):a.bounds(**self.fixture(**change))


if __name__=='__main__':unittest.main()
