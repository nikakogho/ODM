import json
import unittest
from dataclasses import replace
from simulation.src.odm_sim.r33_analysis import discrepancy,local_identifiability
from simulation.src.odm_sim.measurement_record import parse_record

def record(values=(0.,1.,2.),uncertainty=.001):
    return parse_record(json.dumps(dict(schema_version=1,record_id='diagnostic',experiment_group='synthetic-group',origin='synthetic',partition='diagnostic',
        acquired_at='2026-09-09T00:00:00+00:00',specimen_id='none',procedure_id='synthetic-test',configuration_sha256='a'*64,
        operator_or_source='unit-test',time_s=[0.,1.,2.],channels={'position':dict(quantity='length',unit='m',values=list(values),
        standard_uncertainty=uncertainty,sensor_id='synthetic',calibration_id='none',frame='world-Y',sign_convention='up-positive')},notes='Synthetic parser test; not measured')).encode())

class ComparisonTests(unittest.TestCase):
    def compare(self,r=None,**kw):
        args=dict(configuration_sha256='a'*64,absolute_tolerance=.1,relative_tolerance=0.,reference_scale=1.,numerical_bound=.001)
        args.update(kw)
        return discrepancy(r or record(),'position',[0.,1.,2.],[0.,1.,2.],**args)
    def test_exact_diagnostic_never_physical_validation(self):
        r=self.compare(); self.assertEqual(r['status'],'PASS'); self.assertFalse(r['physical_validation_established'])
    def test_bias_is_failure(self):
        r=self.compare(record((.5,1.5,2.5))); self.assertEqual(r['status'],'FAIL'); self.assertEqual(r['bias'],-.5)
    def test_uncertainty_not_a_free_pass(self):
        self.assertEqual(self.compare(record(uncertainty=1.))['status'],'INCONCLUSIVE')
    def test_clock_uncertainty_on_slope(self):
        self.assertEqual(self.compare(clock_standard_uncertainty=.1)['status'],'INCONCLUSIVE')
    def test_configuration_mismatch(self):
        with self.assertRaises(ValueError): self.compare(configuration_sha256='b'*64)
    def test_forged_metadata_rejected(self):
        with self.assertRaises(ValueError): self.compare(replace(record(),origin='measured'))
    def test_extrapolation_rejected(self):
        with self.assertRaises(ValueError): discrepancy(record(),'position',[.1,2.],[0.,2.],configuration_sha256='a'*64,absolute_tolerance=.1,relative_tolerance=0.,reference_scale=1.,numerical_bound=0.)
    def test_nonfinite_negative_boolean_rejected(self):
        for x in (float('nan'),-1.,True):
            with self.assertRaises(ValueError): self.compare(numerical_bound=x)
    def test_threshold_overlap_inconclusive(self):
        self.assertEqual(self.compare(record((.099,1.099,2.099)))['status'],'INCONCLUSIVE')
    def test_scale_error(self):
        self.assertEqual(self.compare(record((0.,1.3,2.6)))['status'],'FAIL')

class IdentifiabilityTests(unittest.TestCase):
    def test_identity(self):
        r=local_identifiability([[1,0],[0,1]],[1,1],[1,1])
        self.assertEqual(r['rank'],2); self.assertEqual(r['condition_number'],1.)
    def test_collinear(self):
        r=local_identifiability([[1,2],[2,4],[3,6]],[1,1],[1,1,1])
        self.assertEqual(r['rank'],1); self.assertIsNone(r['condition_number'])
    def test_underdetermined(self):
        self.assertFalse(local_identifiability([[1,1]],[1,1],[1])['locally_full_column_rank'])
    def test_zero(self):
        self.assertEqual(local_identifiability([[0,0]],[1,1],[1])['rank'],0)
    def test_units_scaling(self):
        r=local_identifiability([[1000,0],[0,.001]],[.001,1000],[1,1])
        self.assertEqual(r['condition_number'],1.)
    def test_malformed(self):
        for j in ([[True]],[[float('nan')]],[[1,2]]):
            with self.assertRaises(ValueError): local_identifiability(j,[1],[1])

if __name__=='__main__': unittest.main()
