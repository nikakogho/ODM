import copy,unittest
from dataclasses import asdict
from scripts import compare_implicit_lifecycle as comparison


class ComparisonTests(unittest.TestCase):
    def pair(self):
        m=comparison.w.Model();q,v=comparison.w.initial(m);sources={k:'hash' for k in ('experiments/variational_winding.py','experiments/variational_compiled.py','experiments/variational_electrical.py','experiments/variational_hybrid.py','work/material_runtime/controller.py')}
        row=dict(completed_horizon=True,source_unchanged=True,model={'mechanical':asdict(m)},environment={},receiver={},controller_parameters={},controller_period=.001,energy_reference=0.,source_manifest=sources,method='Radau-candidate',tolerance=1e-9,outer_dt=1e-4,events=[],max_energy_error=0.,final_state={'hybrid':{'drive':dict(q=q.tolist(),v=v.tolist(),circuit=[0.]*10,time=.02)}})
        fine=copy.deepcopy(row);fine['outer_dt']/=2;return row,fine

    def test_refinement_checks_sources_shapes_and_numerical_failures(self):
        a,b=self.pair();self.assertTrue(comparison.compare(a,b,'refinement')['passed'])
        for mutation in (lambda x:x.update(source_unchanged=False),lambda x:x.update(environment={'changed':True}),lambda x:x['source_manifest'].pop('experiments/variational_winding.py'),lambda x:x['final_state']['hybrid']['drive'].update(q=[0.])):
            a,b=self.pair();mutation(b)
            with self.assertRaises(ValueError):comparison.compare(a,b,'refinement')
        a,b=self.pair();b['final_state']['hybrid']['drive']['v'][0]=.1;self.assertFalse(comparison.compare(a,b,'refinement')['passed'])

    def test_cross_solver_only_allows_named_implementation_difference(self):
        a,b=self.pair();a.pop('method');a['adaptive']=True;a['source_manifest']['scripts/adaptive_trial.py']='a';b['source_manifest']['scripts/implicit_drive_trial.py']='b'
        self.assertTrue(comparison.compare(a,b,'cross-solver')['passed'])
        b['source_manifest']['unreviewed_physics.py']='unknown'
        with self.assertRaises(ValueError):comparison.compare(a,b,'cross-solver')


if __name__=='__main__':unittest.main()
