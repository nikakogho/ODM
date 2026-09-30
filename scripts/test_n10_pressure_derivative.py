from dataclasses import replace
import unittest
import numpy as np
from scripts import n10_pneumatic as p,physical_increment_jacobian as jac


class Tests(unittest.TestCase):
    def test_low_pressure_vent_derivative_matches_independent_asymptote(self):
        plant=p.Parameters();y=p.initial(plant);volume=plant.dead_volume+plant.piston_area*y[4];control=p.Control()
        for gap in (-.1,-.01,-.001,.001,.01,.1):
            state=y.copy();state[3]=(plant.ambient_pressure+gap)*volume/(plant.gamma-1)
            baseline=1e-6*np.maximum(np.ones(10),abs(state));baseline[[0,2,6]]=1e-9;baseline[4]=1e-9
            steps=p.derivative_steps(plant,state,control,baseline)
            fun=lambda t,z:p.evaluate(plant,state+z,control)[0]
            actual=jac.evaluate(fun,0.,np.zeros(10),state,absolute_steps=steps)
            temperature=state[3]/(state[2]*plant.cv) if gap>0 else plant.ambient_temperature;density=plant.ambient_pressure/(plant.gas_constant*temperature)
            expected=-plant.vent_area*np.sqrt(density/(2*abs(gap)))*(plant.gamma-1)/volume
            self.assertLess(abs(actual[2,3]/expected-1.),.001)
            self.assertLess(steps[3],baseline[3]);self.assertLess(steps[4],baseline[4])
            if gap==.001:
                old=jac.evaluate(fun,0.,np.zeros(10),state,absolute_steps=baseline)
                self.assertGreater(abs(old[2,3]/expected-1.),.1)

    def test_only_active_pressure_branches_shrink_steps(self):
        plant=p.Parameters();y=p.initial(plant);steps=np.ones(10)*1e-6
        np.testing.assert_array_equal(p.derivative_steps(plant,y,p.Control(exhaust_blocked=True),steps),steps)
        np.testing.assert_array_equal(p.derivative_steps(plant,y,p.Control(),steps),steps)
        volume=plant.dead_volume+plant.piston_area*y[4];y[3]+=.001*volume/(plant.gamma-1)
        adapted=p.derivative_steps(plant,y,p.Control(),steps)
        self.assertEqual(set(np.flatnonzero(adapted!=steps)),{3,4})
        self.assertTrue(np.all(adapted>0));self.assertTrue(np.all(np.isfinite(adapted)))
        for bad in (np.zeros(10),np.ones(9),np.full(10,np.nan)):
            with self.assertRaises(ValueError):p.derivative_steps(plant,y,p.Control(),bad)
            with self.assertRaises(ValueError):jac.evaluate(lambda t,z:z,0.,np.zeros(10),np.zeros(10),absolute_steps=bad)


if __name__=='__main__':unittest.main()
