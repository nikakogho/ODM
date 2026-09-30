"""Counterexamples for the actual common-runtime fault comparison (saved data)."""
import copy,json,unittest
from pathlib import Path
from work import n10_common_relief_fault as subject


class Tests(unittest.TestCase):
    def fixture(self):
        root=Path('work/n10-common-relief-fault-v1')
        return [json.loads((root/('nominal-'+t+'.json')).read_bytes()) for t in ('1e-07','1e-08')]

    def test_retained_failed_device_has_matching_numerical_endpoints(self):
        a,b=self.fixture();self.assertFalse(a['survived']);self.assertTrue(subject.comparison(a,b)['passed'])

    def test_changed_gas_mass_rejected(self):
        a,b=self.fixture();b['final']['drive']['bank_state'][0]+=.0000001
        self.assertFalse(subject.comparison(a,b)['passed'])

    def test_changed_mode_rejected(self):
        a,b=self.fixture();b['final']['modes']=[2,2]
        self.assertFalse(subject.comparison(a,b)['passed'])

    def test_changed_pressure_and_thermal_store_rejected(self):
        a,b=self.fixture();b['samples'][-1]['pressure_margins_Pa'][0]+=2.
        self.assertFalse(subject.comparison(a,b)['passed'])
        b=copy.deepcopy(a);b['final']['drive']['thermal_energy'][0]+=.002
        self.assertFalse(subject.comparison(a,b)['passed'])

    def test_relief_export_and_opening_tolerances(self):
        a,b=self.fixture();b['final']['drive']['bank_state'][-2]+=1e-7
        self.assertFalse(subject.comparison(a,b)['passed'])
        b=copy.deepcopy(a);b['final']['drive']['bank_state'][-3]+=2e-5
        self.assertFalse(subject.comparison(a,b)['passed'])

    def test_appended_wall_states_do_not_reassign_relief_units(self):
        a,_=self.fixture();a['final']['drive']['bank_state'].extend([0.,0.,0.])
        a['model']['caliper_bank']['walls']={'capacity_J_K':[100.,100.],'gas_conductance_W_K':[1.,1.],'ambient_conductance_W_K':[0.,0.]}
        b=copy.deepcopy(a);self.assertTrue(subject.comparison(a,b)['passed'])
        k=a['model']['caliper_bank']['supply']['count'];b['final']['drive']['bank_state'][6+11*k+1]+=1e-7
        self.assertFalse(subject.comparison(a,b)['passed'])
        b=copy.deepcopy(a);b['final']['drive']['bank_state'][-3]+=.002
        self.assertFalse(subject.comparison(a,b)['passed'])
        b=copy.deepcopy(a);b['model']['caliper_bank']['walls']['capacity_J_K'][0]*=2
        self.assertFalse(subject.comparison(a,b)['passed'])


if __name__=='__main__':unittest.main()
