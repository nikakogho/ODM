import unittest,copy
from scripts.assess_body_guard_parity import assess


class GuardParityTests(unittest.TestCase):
    def test_controlled_inputs_and_actual_rejection_required(self):
        off=dict(completed_horizon=True,sources_unchanged=True,source_manifest={'physics':'hash'},input_document={'schema':'rigid-lifecycle-v1','model':{}},final_state={'crossed':False},supervisor={'feedback':{'hold_time':None}},energy_reference=0.)
        on=copy.deepcopy(off);on['input_document'].update(schema='rigid-lifecycle-v2',body_hold={});frames=[{'hold_eligibility':{'allow_hold':False}}]
        self.assertTrue(assess(off,on,frames)['passed'])
        self.assertFalse(assess(off,on,[{'hold_eligibility':{'allow_hold':True}}])['passed'])
        on['source_manifest']['physics']='changed'
        with self.assertRaises(ValueError):assess(off,on,frames)


if __name__=='__main__':unittest.main()
