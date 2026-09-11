import unittest
import numpy as np
from scripts.unload_controller_reference import run,Policy,controls,fixture


class UnloadControllerTests(unittest.TestCase):
    def test_parameter_derived_policy_across_stiffnesses(self):
        for stiffness in (100.,1e4,1e5,1e6):
            with self.subTest(stiffness=stiffness):self.assertTrue(run(stiffness)['passed'])

    def test_invalid_policy_and_nonprogressing_timestep_rejected(self):
        with self.assertRaises(ValueError):Policy(damping_ratio=-1.)
        with self.assertRaises(ValueError):run(dt_scale=0.)

    def test_refinement_preserves_reduced_behavior(self):
        for stiffness in (100.,1e4,1e5,1e6):
            a,b=run(stiffness),run(stiffness,.5)
            self.assertTrue(a['passed'] and b['passed'])
            self.assertLess(abs(a['time']-b['time']),2*a['dt'])
            self.assertLess(abs(a['peak_brake_torque_Nm']-b['peak_brake_torque_Nm']),.1)

    def test_invalid_observation_rejected(self):
        m,s,_,_=fixture.initial();n=14+6*m.mechanical.cells;y=np.asarray(s.physical[n:n+6])
        for bad in (np.zeros(5),[0,0,0,0,0,50],[float('nan'),0,0,0,50,50]):
            with self.assertRaises(ValueError):controls(m.gear,y[3],y[0],0.,bad)

    def test_after_ramp_zero_state_commands_zero(self):
        m,s,_,_=fixture.initial();n=14+6*m.mechanical.cells;y=np.asarray(s.physical[n:n+6]);quiet=y.copy();quiet[:4]=0.
        duty,details=controls(m.gear,y[3],y[0],10.,quiet)
        self.assertEqual(duty,0.);self.assertEqual(details['target_current'],0.)

    def test_control_is_bounded_under_large_state_error(self):
        m,s,_,_=fixture.initial();n=14+6*m.mechanical.cells;y=np.asarray(s.physical[n:n+6]);bad=y.copy();bad[1]=1e6
        duty,details=controls(m.gear,y[3],y[0],.01,bad)
        self.assertLessEqual(abs(duty),1.)
        self.assertLessEqual(abs(details['target_current']),details['current_limit'])


if __name__=='__main__':unittest.main()
