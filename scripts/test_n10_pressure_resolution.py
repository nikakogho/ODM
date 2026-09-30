import unittest
from unittest.mock import patch
import numpy as np
from scripts import n10_pressure_resolution as a,n10_pneumatic as p,physical_increment_jacobian as jac


class Tests(unittest.TestCase):
    def test_sub_micro_pascal_derivative_is_not_treated_as_equilibrium(self):
        plant=p.Parameters();y=p.initial(plant);volume=plant.dead_volume+plant.piston_area*y[4]
        for gap in (-5e-7,5e-7):
            state=y.copy();state[3]=(plant.ambient_pressure+gap)*volume/(plant.gamma-1)
            baseline=1e-6*np.maximum(1.,abs(state));baseline[[0,2,6]]=1e-9;baseline[4]=1e-9
            steps=a.steps(plant,state,p.Control(),baseline)
            self.assertLess(steps[3],baseline[3])
            actual=jac.evaluate(lambda t,z:p.evaluate(plant,state+z,p.Control())[0],0.,np.zeros(10),state,absolute_steps=steps)
            pc=p.gas(plant,state)[2];temperature=p.gas(plant,state)[3] if gap>0 else plant.ambient_temperature
            expected=-plant.vent_area*np.sqrt(plant.ambient_pressure/(plant.gas_constant*temperature)/(2*abs(pc-plant.ambient_pressure)))*(plant.gamma-1)/volume
            self.assertLess(abs(actual[2,3]/expected-1),.01)

    def test_exact_equilibrium_and_inactive_flow_keep_broad_secant(self):
        plant=p.Parameters();state=p.initial(plant);baseline=np.ones(10)*1e-6
        np.testing.assert_array_equal(a.steps(plant,state,p.Control(),baseline),baseline)
        state[3]+=1e-7
        np.testing.assert_array_equal(a.steps(plant,state,p.Control(exhaust_blocked=True),baseline),baseline)

    def test_candidate_repeats_former_worn_equilibrium_regression(self):
        from scripts.test_n10_worn_brake import Tests as Worn
        test=Worn('test_wear_changes_actual_hold_and_slip_at_two_tolerances');test.setUp()
        with patch.object(p,'derivative_steps',a.steps):test.test_wear_changes_actual_hold_and_slip_at_two_tolerances()


if __name__=='__main__':unittest.main()
