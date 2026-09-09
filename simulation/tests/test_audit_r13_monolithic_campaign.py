import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from simulation.scripts.audit_r13_monolithic_campaign import audit,valid,compare,CORE

ROOT=Path(__file__).resolve().parents[2]


def synthetic_row(mesh=32,dt=.001,tolerance=1e-8):
    # Artificial audit fixtures, not solver results or physical evidence.
    trace=[]
    for i in range(round(.002/dt)):
        t=(i+1)*dt
        trace.append(dict(time=t,angle_rad=.05*t*t,omega_rad_s=.1*t,heat_J=.01*t,numerical_loss_J=1e-7*t,
                          shaft_work_J=.1*t,external_work_J=0.,energy_defect_J=0.,maximum_displacement_m=1e-6*t,
                          maximum_tension_N=40.,maximum_element_normal_force_N=1.,angular_defect_Nms=0.))
    last=trace[-1]
    return dict(mesh=mesh,dt=dt,root_tolerance_m_s=tolerance,duration=.002,failure=None,restart_exact=True,trace=trace,
                angle=last['angle_rad'],omega=last['omega_rad_s'],heat_J=last['heat_J'],numerical_loss_J=last['numerical_loss_J'],
                shaft_work_J=last['shaft_work_J'],external_work_J=0.,maximum_root_residual_m_s=tolerance/10,
                final_positions=[[1.,0.,0.],[2.,0.,0.]],final_velocity=[[0.,0.,0.],[0.,0.,0.]])


def synthetic_report():
    return dict(sources_unchanged=True,fixture_unchanged=True,method='monolithic-endpoint-coulomb-discrete-gradient',
                source_manifest={'scripts/'+name:'a'*64 for name in CORE},fixture_sha256='b'*64,
                physical_parameters={'friction_law':'endpoint Coulomb disk, no velocity smoothing'},tail_force_N=40.,amplitude_Nm=5.,
                rows=[synthetic_row(m,dt,tol) for m in (32,64) for dt in (.001,.0005) for tol in (1e-8,1e-9)])


class MonolithicAuditTests(unittest.TestCase):
    def test_all_three_independent_axes_required(self):
        report=synthetic_report(); result=audit([report]); self.assertTrue(result['passed'],result)
        report['rows']=[r for r in report['rows'] if r['root_tolerance_m_s']==1e-8]
        result=audit([report]); self.assertFalse(result['passed']); self.assertFalse(result['gates']['root_tolerance_one_percent'])
        self.assertFalse(audit([])['passed']); self.assertFalse(audit([{}])['passed'])

    def test_bad_rows_fail_closed(self):
        base=synthetic_row()
        mutations=[lambda r:r.update(failure='timeout'),lambda r:r.update(restart_exact=False),lambda r:r['trace'].pop(),
                   lambda r:r['trace'][0].update(time=.0009),lambda r:r['trace'][0].update(energy_defect_J=1.),
                   lambda r:r['trace'][0].update(angular_defect_Nms=1.),lambda r:r['trace'][0].update(heat_J=-.01),
                   lambda r:r['trace'][0].update(maximum_tension_N=-1.),lambda r:r.update(angle=99.),
                   lambda r:r.update(maximum_root_residual_m_s=1.),lambda r:r.update(dt=True),
                   lambda r:r.update(final_positions=[[float('nan'),0.,0.]]),lambda r:r['trace'][0].update(omega_rad_s=True)]
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                row=copy.deepcopy(base); mutate(row); self.assertFalse(valid(row))
        row=copy.deepcopy(base)
        for p in row['trace']: p['numerical_loss_J']=1.
        row['numerical_loss_J']=1.; self.assertFalse(valid(row))

    def test_changed_provenance_and_duplicate_cases_rejected(self):
        for key,value in (('sources_unchanged',False),('fixture_unchanged',False),('method','wrong'),('fixture_sha256','bad')):
            with self.subTest(key=key):
                report=synthetic_report(); report[key]=value; self.assertFalse(audit([report])['passed'])
        report=synthetic_report(); report['rows'].append(copy.deepcopy(report['rows'][0]))
        self.assertFalse(audit([report])['gates']['unique_cases'])
        a=synthetic_report(); b=synthetic_report(); b['fixture_sha256']='c'*64
        self.assertFalse(audit([a,b])['gates']['same_fixture_and_equations'])
        del b['source_manifest']['scripts/'+CORE[0]]; self.assertFalse(audit([b])['passed'])

    def test_windows_manifest_paths_and_alias_collision(self):
        report=synthetic_report()
        report['source_manifest']={k.replace('/','\\'):v for k,v in report['source_manifest'].items()}
        self.assertTrue(audit([report])['passed'])
        report['source_manifest']['scripts/'+CORE[0]]='a'*64
        self.assertFalse(audit([report])['gates']['provenance'])

    def test_peak_and_trajectory_errors_cannot_hide_behind_endpoints(self):
        a=synthetic_row(dt=.0005); b=copy.deepcopy(a)
        b['trace'][0]['maximum_tension_N']=41.
        self.assertFalse(compare(a,b)['passed'])
        b=copy.deepcopy(a); b['trace'][0]['omega_rad_s']=b['trace'][2]['omega_rad_s']
        result=compare(a,b); self.assertFalse(result['passed'])
        self.assertEqual(result['relative_errors']['peak_spin'],0.)
        self.assertGreater(result['trajectory_relative_errors']['omega_rad_s'],.01)

    def test_cli_snapshots_and_failure_exit(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); path=root/'synthetic.json'; raw=json.dumps(synthetic_report()).encode(); path.write_bytes(raw)
            output=root/'result'; command=[sys.executable,str(ROOT/'simulation/scripts/audit_r13_monolithic_campaign.py'),'--output',str(output),str(path)]
            run=subprocess.run(command,capture_output=True,text=True,cwd=ROOT,timeout=30)
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertEqual((output/'input-0.json').read_bytes(),raw)
            result=json.loads((output/'summary.json').read_text()); self.assertTrue(result['inputs_unchanged'])
            self.assertIn('No body',result['scope'])
            self.assertNotEqual(subprocess.run(command,capture_output=True,timeout=30).returncode,0)
            path.write_text('{}'); command[3]=str(root/'failed')
            self.assertEqual(subprocess.run(command,capture_output=True,timeout=30).returncode,1)


if __name__=='__main__': unittest.main()
