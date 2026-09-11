import unittest,copy
from scripts import assess_dual_launch as gate


class DualAssessmentTests(unittest.TestCase):
    def pair(self):
        drive=dict(q=[0.]*7,v=[0.]*7,circuit=[0.]*16,friction_heat=[0.]*4,environment_heat=0.);attachment=dict(anchor=None,crossed=False,failed=False,events=[]);a=dict(completed_horizon=True,sources_unchanged=True,model={},receivers=[],commands=[],duration=.04,source_manifest={},energy_reference=0.,case='capture',outer_dt=.0001,max_energy_error=0.,final_state=dict(hybrid=dict(drive=drive,modes=[2]*4,projection_work=0.),attachments=[attachment,copy.deepcopy(attachment)]));b=copy.deepcopy(a);b['outer_dt']/=2;return a,b

    def test_bad_state_ledger_or_sources_do_not_pass(self):
        a,b=self.pair();self.assertTrue(gate.compare(a,b)['passed']);b['final_state']['hybrid']['drive']['friction_heat'][0]=.01;self.assertFalse(gate.compare(a,b)['passed'])
        a,b=self.pair();b['final_state']['hybrid']['drive']['v'][0]=float('nan')
        with self.assertRaises(ValueError):gate.compare(a,b)
        a,b=self.pair();b['source_manifest']={'x':'changed'}
        with self.assertRaises(ValueError):gate.compare(a,b)


if __name__=='__main__':unittest.main()
