import unittest
import numpy as np
from . import r09_moving_carrier as m
from . import r09_compiled as fast


class CenteredTransportTests(unittest.TestCase):
    def test_slack_velocity_transport_energy_and_momentum(self):
        rng=np.random.default_rng(94)
        for speed in (-.5,.5):
            model=m.Model(transport='centered');y=m.initial(model,length=1.,stretch=.7,speed=speed)
            y[8:20]+=rng.normal(0.,.005,12);y[20:32]+=rng.normal(0.,1.,12)
            d,row=m.evaluate(model,y);eps=1e-7
            lo=m.evaluate(model,y-eps*d)[1];hi=m.evaluate(model,y+eps*d)[1]
            self.assertLess(abs((hi['accounted']-lo['accounted'])/(2*eps)),1e-8)
            np.testing.assert_allclose((hi['momentum']-lo['momentum'])/(2*eps),0.,atol=1e-8)

    def test_reference_compiled_seeded_centered_states(self):
        rng=np.random.default_rng(39)
        for n in (4,16,32):
            for _ in range(8):
                model=m.Model(cells=n,transport='centered',viscosity=.01);y=m.initial(model,length=1.,stretch=1.01,speed=float(rng.uniform(-1.,1.)))
                y[8:8+3*n]+=rng.normal(0.,.001,3*n);y[8+3*n:8+6*n]+=rng.normal(0.,.1,3*n)
                d,row=m.evaluate(model,y);r=fast.evaluate_raw(fast.parameters(model),y,np.zeros(3),np.zeros(3),0.,True)
                np.testing.assert_allclose(d,r[0],atol=1e-8,rtol=1e-10)
                self.assertAlmostEqual(row['accounted'],r[1],places=10)
