"""Assessor fault injection; synthetic rows are not physical evidence."""
import copy,unittest
from types import SimpleNamespace
from unittest.mock import patch
from scripts import run_stopping_retrieval_campaign as c


def cases():
    trace=[dict(time=.6+i*.0002,body_height=.03,body_vertical_speed=0.,paid_length=.97,payout_speed=0.,current=-100.,bus=48.,battery_current=30.,modes=(0,2)) for i in range(501)]
    return [dict(trace=copy.deepcopy(trace),max_energy_error=0.,checkpoint={}) for _ in range(3)]


def assess(rows):
    with patch.object(c.solver.checkpoint,'unpack',return_value=(None,SimpleNamespace(physical=(0.,)))):
        return c.assess(rows)['checks']


class StoppingAssessmentTests(unittest.TestCase):
    def test_synthetic_valid_rows_pass_assessor_only(self):
        self.assertTrue(all(assess(cases()).values()))

    def test_interior_motion_and_electrical_faults_fail(self):
        faults=(('body_height',.032,'body_position'),('body_vertical_speed',.006,'body_quiet'),('payout_speed',.006,'reel_quiet'),('current',-122.,'current_envelope'),('bus',81.,'electrical_envelope'),('battery_current',-10.,'electrical_envelope'),('modes',(2,0),'clutch_locked_brake_disabled'))
        for key,value,gate in faults:
            rows=cases();rows[0]['trace'][250][key]=value
            self.assertFalse(assess(rows)[gate],gate)

    def test_energy_truncation_and_sparse_window_fail(self):
        rows=cases();rows[0]['max_energy_error']=2e-6;self.assertFalse(assess(rows)['energy'])
        rows=cases();rows[0]['trace'][-1]['time']=.69;self.assertFalse(assess(rows)['complete'])
        rows=cases();rows[0]['trace']=rows[0]['trace'][::100];self.assertFalse(assess(rows)['quiet_window_present'])

    def test_refinement_differences_are_not_hidden_by_end_state_mock(self):
        for field,value,gate in (('body_height',.0302,'controller_position_refinement'),('payout_speed',.006,'controller_speed_refinement'),('current',-101.,'controller_current_refinement')):
            rows=cases();rows[2]['trace'][-1][field]=value
            self.assertFalse(assess(rows)[gate],gate)


if __name__=='__main__':unittest.main()
