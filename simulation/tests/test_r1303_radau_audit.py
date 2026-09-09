import copy
import unittest
from simulation.scripts.audit_r1303_radau_campaign import CORE,FIELDS,PHYSICAL,audit,valid


class RadauAuditTests(unittest.TestCase):
    def inputs(self):
        rows=[]
        for mesh,dt,tol in ((8,.005,1e-9),(8,.0025,1e-9),(16,.005,1e-9),(16,.0025,1e-9),(16,.0025,1e-10)):
            trace=[dict({k:0. for k in FIELDS},time=(i+1)*dt,maximum_tension_N=40.) for i in range(round(.01/dt))]
            rows.append(dict(mesh=mesh,dt=dt,duration=.01,forcing_duration=.01,root_tolerance_m_s=tol,failure=None,restart_exact=True,
                             trace=trace,angle=0.,omega=0.,heat_J=0.,shaft_work_J=0.,external_work_J=0.,energy_balance_remainder_J=0.,
                             angular_balance_remainder_Nms=0.,maximum_root_residual_m_s=0.,final_positions=[[1.,0.,0.],[2.,0.,0.]],
                             final_velocity=[[0.,0.,0.],[0.,0.,0.]],final_stage_guess=[[0.]*16]*2))
        report=dict(rows=rows,sources_unchanged=True,fixture_unchanged=True,method='two-stage-radau-iia-unsmoothed-coulomb',
                    source_manifest={'scripts/'+name:'a'*64 for name in CORE},fixture_sha256='b'*64,
                    physical_parameters=copy.deepcopy(PHYSICAL),factor_solver='full-border')
        fixture=dict(rows=[dict(mesh=n,positions=[[1.,0.,0.],[2.,0.,0.]],reference_lengths=[1.]) for n in (8,16)])
        return report,fixture

    def test_complete_declared_synthetic_window_and_missing_gates(self):
        report,f=self.inputs(); self.assertTrue(audit([report],[f])['passed'])
        report['rows'].pop(); self.assertFalse(audit([report],[f])['gates']['root_tolerance_one_percent'])

    def test_prefix_failure_root_and_balance_rejected(self):
        report,_=self.inputs()
        for change in (dict(forcing_duration=2.),dict(restart_exact=False),dict(failure='failed'),dict(maximum_root_residual_m_s=1e-6)):
            row=copy.deepcopy(report['rows'][0]); row.update(change); self.assertFalse(valid(row))
        row=copy.deepcopy(report['rows'][0]); row['trace'][0]['energy_balance_remainder_J']=1e-3; self.assertFalse(valid(row))
        row=copy.deepcopy(report['rows'][0]); row['trace'][0]['heat_J']=-1e-3; self.assertFalse(valid(row))

    def test_local_fields_cannot_hide_behind_matching_aggregate_metrics(self):
        report,f=self.inputs(); report['rows'][-1]['final_velocity'][1][1]=.01
        report['rows'][-1]['final_stage_guess'][-1][4]=.01
        result=audit([report],[f]); self.assertFalse(result['passed'])
        self.assertTrue(result['gates']['all_rows_valid']); self.assertFalse(result['gates']['root_tolerance_one_percent'])

    def test_unbound_changed_method_duplicate_and_missing_source_rejected(self):
        original,f=self.inputs()
        for mutate in (lambda r:r.update(sources_unchanged=False),lambda r:r.update(method='endpoint'),lambda r:r['source_manifest'].pop('scripts/'+CORE[0])):
            report=copy.deepcopy(original); mutate(report); self.assertFalse(audit([report],[f])['passed'])
        report=copy.deepcopy(original); report['rows'].append(copy.deepcopy(report['rows'][0])); self.assertFalse(audit([report],[f])['gates']['unique_cases'])
        report=copy.deepcopy(original); report['physical_parameters'].pop('ea_N'); self.assertFalse(audit([report],[f])['gates']['provenance'])

    def test_restart_state_must_match_reported_final_velocity(self):
        report,_=self.inputs(); row=report['rows'][0]; row['final_velocity'][1][1]=.01
        self.assertFalse(valid(row))

    def test_three_stage_rows_require_matching_method_and_cannot_mix(self):
        first,f=self.inputs(); third=copy.deepcopy(first); third.update(stages=3,method='three-stage-radau-iia-unsmoothed-coulomb')
        for row in third['rows']: row.update(stages=3,final_stage_guess=[[0.]*16 for _ in range(3)])
        self.assertTrue(audit([third],[f])['passed'])
        self.assertFalse(audit([first,third],[f,f])['gates']['same_fixture_and_equations'])
        third['rows'][0]['stages']=2; self.assertFalse(audit([third],[f])['passed'])

    def test_factor_implementation_must_be_explicit_and_source_bound(self):
        report,f=self.inputs()
        del report['factor_solver']; self.assertFalse(audit([report],[f])['passed'])
        report['factor_solver']='unknown'; self.assertFalse(audit([report],[f])['passed'])
        report['factor_solver']='compact-identity-elimination'
        self.assertFalse(audit([report],[f])['passed'])
        report['source_manifest']['scripts/r1304_compact_factor.py']='c'*64
        self.assertTrue(audit([report],[f])['passed'])
        other=copy.deepcopy(report); other['factor_solver']='full-border'
        self.assertFalse(audit([report,other],[f,f])['gates']['same_fixture_and_equations'])

    def test_shortened_pulse_and_loose_declared_roots_cannot_close_gate(self):
        report,_=self.inputs(); row=report['rows'][0]
        row['root_tolerance_m_s']=1e-6; self.assertFalse(valid(row))
        row['root_tolerance_m_s']=1e-9
        row.update(duration=.002,forcing_duration=.002,dt=.001)
        for i,p in enumerate(row['trace']): p['time']=(i+1)*.001
        self.assertFalse(valid(row))
