"""Independent high-precision checks of unchanged nozzle physics."""
import math,unittest
from decimal import Decimal,localcontext
from dataclasses import replace
from scripts import n10_pneumatic as a


def oracle(p,up,t,down,area):
    with localcontext() as ctx:
        ctx.prec=80
        g,u,temp,d,ar,r=map(Decimal,(p.gamma,up,t,down,area,p.gas_constant))
        ratio=max(d/u,(2/(g+1))**(g/(g-1)))
        return float(ar*u/(r*temp).sqrt()*(2*g/(g-1)*(ratio**(2/g)-ratio**((g+1)/g))).sqrt())


class Tests(unittest.TestCase):
    def test_high_precision_across_subsonic_and_choked_domain(self):
        for gamma in (1.2,1.4,1.67):
            p=replace(a.Parameters(),gamma=gamma)
            for up in (1.,101325.,1e8):
                for ratio in (.000001,.1,.5,.5282817877171742,.9,.9999,1-1e-8,1-1e-12):
                    down=up*ratio
                    expected=oracle(p,up,298.15,down,1e-6)
                    self.assertAlmostEqual(a.mass_flow(p,up,298.15,down,1e-6)/expected,1.,delta=3e-14)
                down=math.nextafter(up,0.)
                expected=oracle(p,up,298.15,down,1e-6)
                self.assertGreater(expected,0.)
                self.assertAlmostEqual(a.mass_flow(p,up,298.15,down,1e-6)/expected,1.,delta=3e-14)

    def test_old_formula_loses_near_equal_pressure_accuracy(self):
        p=a.Parameters();up=101325.00000201173;down=101325.;r=down/up
        legacy=1e-6*up/math.sqrt(p.gas_constant*298.15)*math.sqrt(2*p.gamma/(p.gamma-1)*(r**(2/p.gamma)-r**((p.gamma+1)/p.gamma)))
        expected=oracle(p,up,298.15,down,1e-6)
        self.assertGreater(abs(legacy/expected-1),1e-6)
        self.assertAlmostEqual(a.mass_flow(p,up,298.15,down,1e-6)/expected,1.,delta=3e-14)

    def test_no_deadband_or_negative_flow(self):
        p=a.Parameters();pressure=101325.
        self.assertEqual(a.mass_flow(p,pressure,298.15,pressure,1e-6),0.)
        self.assertEqual(a.mass_flow(p,pressure,298.15,pressure+1,1e-6),0.)
        values=[a.mass_flow(p,pressure+i*math.ulp(pressure),298.15,pressure,1e-6) for i in range(1,101)]
        self.assertGreater(values[0],0.)
        self.assertTrue(all(x<y for x,y in zip(values,values[1:])))


if __name__=='__main__':unittest.main()
