from copy import deepcopy
import unittest
from simulation.scripts.audit_e02_inputs import assess

class InputAcceptanceTests(unittest.TestCase):
    def row(self):
        return dict(name='synthetic',summary=dict(completed=True,support_release_occurred=False,receiver_seated_throughout=True,wall_support_lost_during_ascent=False,
                    holding_brakes_applied_at_terminal=True,final_rise_error_m=.003,maximum_height_overshoot_m=.06),
                    energy=dict(maximum_body_residual_j=1e-5,maximum_rotor_residual_j=1e-12,maximum_interface_mismatch_j=.003),
                    initialization=dict(ready=True,initialization_gates={'equilibrium':True}))
    def test_controller_failure_separate_from_execution(self):
        row=self.row(); row['summary']['maximum_height_overshoot_m']=.075
        result=assess(row); self.assertTrue(result['input_execution_passed']); self.assertFalse(result['motion_targets_passed'])
    def test_numerical_and_support_failures_never_execution_pass(self):
        for key in ('maximum_body_residual_j','maximum_rotor_residual_j','maximum_interface_mismatch_j'):
            row=self.row(); row['energy'][key]=float('nan'); self.assertFalse(assess(row)['input_execution_passed'])
        row=self.row(); row['summary']['wall_support_lost_during_ascent']=True; self.assertFalse(assess(row)['input_execution_passed'])
    def test_forged_ready_flag_is_insufficient(self):
        row=self.row(); row['initialization']['initialization_gates']['equilibrium']=False
        self.assertFalse(assess(row)['input_execution_passed'])
