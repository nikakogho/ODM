import unittest,copy
from scripts import assess_configured_parity as gate


class ParityTests(unittest.TestCase):
    def test_inputs_sources_and_complete_state_are_compared(self):
        physical={key:{} for key in ('model','environment','receiver','controller_parameters','controller_period')};sources={key:'hash' for key in ('experiments/variational_winding.py','experiments/variational_electrical.py','work/material_runtime/controller.py')};old=dict(completed_horizon=True,source_unchanged=True,source_manifest=sources,final_state={'heat':0.},supervisor={'next_tick':20},energy_reference=0.,**physical);new=dict(completed_horizon=True,sources_unchanged=True,source_manifest=sources,final_state={'heat':0.},supervisor={'next_tick':20},energy_reference=0.,input_document={**physical,'observer':'elastic'});self.assertTrue(gate.compare(new,old)['passed'])
        altered=copy.deepcopy(new);altered['final_state']['heat']=1.;self.assertFalse(gate.compare(altered,old)['passed']);altered=copy.deepcopy(new);altered['input_document']['observer']='constitutive'
        with self.assertRaises(ValueError):gate.compare(altered,old)


if __name__=='__main__':unittest.main()
