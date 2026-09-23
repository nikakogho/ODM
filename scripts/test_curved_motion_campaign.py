import copy,json,unittest
import numpy as np
from pathlib import Path
from scripts.compare_curved_motion_campaign import compare,energy_growth_audit
from scripts.curved_motion_campaign import curved_fixture,integrate
from scripts import curved_gravity_flux_candidate as backend


class Tests(unittest.TestCase):
    def fixture(self):return json.loads(Path('work/r30-curved-motion-campaign-v1/motion-8-0.2.json').read_text())
    def test_exact_trace_comparison(self):
        a=self.fixture();self.assertTrue(compare(a,a)['passed'])
    def test_accounting_pass_does_not_mask_energy_growth(self):
        a=self.fixture();self.assertTrue(energy_growth_audit(a)['passed'])
        a['minimum_numerical_defect_J']=-15*a['initial_perturbation_kinetic_energy_J']
        result=energy_growth_audit(a)
        self.assertFalse(result['passed']);self.assertAlmostEqual(result['ratio_to_initial_wave_energy'],15)
    def test_missing_incomplete_or_wrong_clock_refused(self):
        a=self.fixture()
        for kind in ('incomplete','missing','clock'):
            b=copy.deepcopy(a)
            if kind=='incomplete':b['completed']=False
            elif kind=='missing':b['samples'].pop()
            else:b['samples'][1]['time_s']+=1e-8
            with self.assertRaises(ValueError):compare(a,b)
    def test_physical_disagreement_fails(self):
        a=self.fixture();b=copy.deepcopy(a);b['samples'][20]['state'][0]+=.001
        self.assertFalse(compare(a,b)['passed'])
    def test_shared_duplicate_clock_refused(self):
        a=self.fixture();a['samples'][1]['time_s']=0.
        with self.assertRaises(ValueError):compare(a,a)
    def test_invalid_duration_refused(self):
        m,y,drive,forces=curved_fixture(8)
        with self.assertRaises(ValueError):integrate(m,y,drive,forces,-1.,1e-4,1e-8)
    def test_gravity_average_does_not_identify_true_slack(self):
        m=backend.original.Model(material=backend.original.f.Material(ea=10000.,density=.2),cells=8,gravity=(0.,-9.81,0.))
        y=backend.original.initial(m,length=1.,speed=0.,gradient=(.9,0.,0.))
        old=backend.original.evaluate(m,y)[1];new=backend.evaluate(m,y)[1]
        np.testing.assert_array_equal(old['endpoint_tractions'],0.)
        self.assertGreater(np.linalg.norm(new['endpoint_tractions']),.1)
        # Deliberately preserve this representational ambiguity as a limitation,
        # not a successful slack-physics test or a reason to normalize geometry.
    def test_budget_refusal_retains_only_accepted_initial_state(self):
        m,y,drive,forces=curved_fixture(8)
        r=integrate(m,y,drive,forces,.03,1e-4,1e-8,wall_budget=0.)
        self.assertFalse(r['completed']);self.assertFalse(r['passed']);self.assertEqual(r['accepted_end_s'],0.)
        self.assertEqual(len(r['accepted']),1)


if __name__=='__main__':unittest.main()
