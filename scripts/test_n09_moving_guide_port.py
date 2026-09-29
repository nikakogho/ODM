import unittest
from dataclasses import replace
import numpy as np
from scripts import n09_rolling_guide as rolling
from work.n09_route_development import rolling_probe as fixture


class Tests(unittest.TestCase):
    def test_moving_center_force_power_and_compiled_parity(self):
        _,model,env,state,_,_=fixture.fixture(8);m=replace(model.mechanical,carriage_mass=.292,
            carriage_center=env.guide.center,carriage_slope=(.01,.02,0.),carriage_reference_length=float(state.drive.q[6]+.01))
        q=np.array(state.drive.q);v=np.array(state.drive.v);v[6]=.1;v[m.guide_index]=2.
        g=env.guide;reference=rolling.evaluate_reference(m,q,v,g,16);actual=rolling.evaluate(m,q,v,g,16)
        for x,y in zip(reference[:3],actual[:3]):np.testing.assert_allclose(x,y,atol=1e-8,rtol=1e-10)
        self.assertGreater(actual[3]['active_samples'],0);self.assertGreaterEqual(actual[1],0.)
        step=1e-7;up=rolling.evaluate(m,q+step*v,v,g,16)[2];down=rolling.evaluate(m,q-step*v,v,g,16)[2]
        self.assertLess(abs(actual[0]@v+(up-down)/(2*step)+actual[1]),2e-5)
        frictionless=replace(g,friction=0.,bearing_coulomb=0.,bearing_viscous=0.)
        f=rolling.evaluate(m,q,v,frictionless,16)[0]
        dq=np.zeros_like(q);dq[6]=step
        derivative=(rolling.evaluate(m,q+dq,v,frictionless,16)[2]-rolling.evaluate(m,q-dq,v,frictionless,16)[2])/(2*step)
        self.assertAlmostEqual(f[6],-derivative,places=4)


if __name__=='__main__':unittest.main()
