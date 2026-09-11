import copy,unittest
from dataclasses import asdict
from scripts import compare_implicit_lifecycle as comparison


class ComparisonTests(unittest.TestCase):
    def test_tolerance_refinement_only_changes_tolerance(self):
        a,b=self.pair();b['outer_dt']=a['outer_dt'];b['tolerance']=1e-11
        self.assertTrue(comparison.compare(a,b,'tolerance-refinement')['passed'])
        for key,value in (('tolerance',1e-9),('tolerance',0.),('tolerance',float('nan')),('outer_dt',5e-5),('method','unknown')):
            changed=copy.deepcopy(b);changed[key]=value
            with self.assertRaises(ValueError):comparison.compare(a,changed,'tolerance-refinement')
        b['final_state']['hybrid']['drive']['v'][0]=.1
        self.assertFalse(comparison.compare(a,b,'tolerance-refinement')['passed'])

    def pair(self):
        m=comparison.w.Model();q,v=comparison.w.initial(m);sources={k:'hash' for k in ('experiments/variational_winding.py','experiments/variational_compiled.py','experiments/variational_electrical.py','experiments/variational_hybrid.py','work/material_runtime/controller.py')}
        row=dict(completed_horizon=True,source_unchanged=True,model={'mechanical':asdict(m)},environment={},receiver={},controller_parameters={},controller_period=.001,energy_reference=0.,source_manifest=sources,method='Radau-candidate',tolerance=1e-9,outer_dt=1e-4,events=[],max_energy_error=0.,final_state={'hybrid':{'drive':dict(q=q.tolist(),v=v.tolist(),circuit=[0.]*10,time=.02)}})
        row['final_state'].update(anchor=None,crossed=False,failed=False,fracture_heat=0.)
        row['final_state']['hybrid'].update(modes=[2,2],projection_work=0.)
        row['final_state']['hybrid']['drive'].update(clutch_heat=0.,brake_heat=0.,environment_heat=0.,bms_open=False,isolated=False)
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

    def test_ledger_and_physical_topology_mismatch_cannot_pass(self):
        for mutation in (lambda x:x['final_state']['hybrid']['drive'].update(environment_heat=.1),lambda x:x['final_state']['hybrid']['drive'].update(isolated=True),lambda x:x['final_state']['hybrid'].update(modes=[0,2]),lambda x:x['final_state'].update(anchor=[0.,0.,0.],crossed=True)):
            a,b=self.pair();mutation(b);self.assertFalse(comparison.compare(a,b,'refinement')['passed'])
        a,b=self.pair();b['final_state']['hybrid']['drive']['environment_heat']=-.1
        with self.assertRaises(ValueError):comparison.compare(a,b,'refinement')


if __name__=='__main__':unittest.main()
