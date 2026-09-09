import copy
import unittest
from simulation.scripts.audit_r13_radau_campaign import audit,status


class RadauAuditTests(unittest.TestCase):
    def report(self):
        rows=[]
        for mesh in (32,64):
            for dt in (.001,.0005):
                for eps in (1e-5,1e-6):
                    for tol in (1e-6,1e-8):
                        rows.append(dict(mesh=mesh,dt=dt,epsilon=eps,rtol=tol,absolute_tolerances={'velocity_m_s':tol},duration=.01,pulse_duration=.01,amplitude_Nm=5.,failure=None,restart_exact=True,angle=1.,omega=2.,trace=[dict(time=.01,angle_rad=1.,omega_rad_s=2.,maximum_displacement_m=.01,heat_J=.1,shaft_work_J=1.,energy_closure_J=0.)]))
        return dict(rows=rows,sources_unchanged=True,source_manifest={'fixture':'abc'},method='radau-regularized',fixture_sha256='abc',physical_parameters={'mu':.2})

    def test_complete_cartesian_evidence(self): self.assertTrue(audit([self.report()])['passed'])

    def test_changed_fixture_is_not_certified_by_source_guard(self):
        r=self.report(); r['fixture_unchanged']=False
        self.assertFalse(audit([r])['gates']['provenance'])

    def test_incomplete_or_nonpassive_or_duplicate_time_rejected(self):
        original=self.report()['rows'][0]
        for change in ('failure','restart','time','heat','energy','angle','nan','clock'):
            r=copy.deepcopy(original)
            if change=='failure': r['failure']='budget'
            if change=='restart': r['restart_exact']=False
            if change=='time': r['trace'][-1]['time']=.001
            if change=='heat': r['trace'][-1]['heat_J']=-1.
            if change=='energy': r['trace'][-1]['energy_closure_J']=.01
            if change=='angle': r['angle']=2.
            if change=='nan': r['trace'][-1]['omega_rad_s']=float('nan')
            if change=='clock': r['trace']*=2
            self.assertFalse(status(r),change)

    def test_provenance_and_missing_refinements_fail_closed(self):
        for field in ('physical_parameters','fixture_sha256','source_manifest','sources_unchanged'):
            r=self.report(); del r[field]; self.assertFalse(audit([r])['passed'])
        r=self.report(); r['rows']=r['rows'][:1]; self.assertFalse(audit([r])['passed'])
        r=self.report(); r['rows'].append(copy.deepcopy(r['rows'][0])); self.assertFalse(audit([r])['passed'])

    def test_direction_reversal_and_incompatible_physics_rejected(self):
        r=self.report(); r['rows'][0]['omega']=-2.; r['rows'][0]['trace'][-1]['omega_rad_s']=-2.
        self.assertFalse(audit([r])['passed'])
        a=self.report(); b=copy.deepcopy(a); b['physical_parameters']['mu']=.3
        self.assertFalse(audit([a,b])['gates']['same_physical_fixture'])


if __name__=='__main__': unittest.main()
