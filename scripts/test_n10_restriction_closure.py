"""Asymptotically closing valve area must not cause division by zero."""
from decimal import Decimal,localcontext
import math,unittest
from scripts import n10_pneumatic as p


class Tests(unittest.TestCase):
    def test_tiny_area_against_high_precision_creeping_limit(self):
        for length in (0.,.001):
            plant=p.Parameters(flow_viscosity_Pa_s=1.85e-5,restriction_length_m=length)
            for area in (1e-100,1e-150,1e-160,1e-170,1e-180,1e-220,1e-300,math.ulp(0.)):
                with self.subTest(length=length,area=area):
                    with localcontext() as ctx:
                        ctx.prec=80
                        a,cd,pi,mu,L,up,down,temp,R=map(Decimal,(area,.7,math.pi,1.85e-5,length,2e5,101325.,298.15,287.05))
                        radius=(a/(cd*pi)).sqrt()
                        expected=float((up/(R*temp))*(up-down)/(3*mu/radius**3+8*mu*L/(pi*radius**4)))
                    actual=p.mass_flow(plant,2e5,298.15,101325.,area)
                    self.assertTrue(math.isfinite(actual));self.assertGreaterEqual(actual,0.)
                    self.assertAlmostEqual(actual,expected,delta=max(8*math.ulp(expected),1e-13*expected))


if __name__=='__main__':unittest.main()
