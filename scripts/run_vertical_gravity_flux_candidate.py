"""Short independently supported vertical candidate static/wave checks."""
import argparse,sys,time
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import vertical_gravity_flux_candidate as candidate,artifact_json
from scripts.test_vertical_gravity_flux_candidate import fixture
from scripts.run_selected_regression import sources


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    before=sources();a.output.mkdir(parents=True);cases=[];started=time.perf_counter()
    for n in (8,16,32):
        m,y0=fixture(n);rho=m.material.density;gravity=np.array(m.gravity);length=y0[6]
        traction=np.array([[0.,1000.,0.],[0.,1000.+rho*9.81*length,0.]])
        carrier=m.dry_mass+rho*(m.total_length-length)
        forces=np.vstack((-traction[0]-carrier*gravity,traction[1]-m.hook_mass*gravity))
        g0=y0[14:17];potential=candidate.original.f.batch_law(m.material,g0[None,:])[1][0]
        drive=float(-traction[0]@g0+potential)
        for name,amplitude in (('static',0.),('velocity_wave',.01)):
            y=y0.copy();y[14+3*n+1::3]=amplitude*np.sin(np.pi*(np.arange(n)+.5)/n)
            energy0=candidate.evaluate(m,y,drive,forces)[1]['energy'];runs=[]
            for tol,step in ((1e-8,2e-6),(1e-9,1e-6)):
                def rhs(t,z):
                    dy,row=candidate.evaluate(m,z[:-2],drive,forces)
                    return np.r_[dy,row['numerical_energy_defect_rate'],row['external_power']]
                sol=solve_ivp(rhs,(0.,.00005),np.r_[y,0.,0.],method='DOP853',rtol=tol,atol=tol*.01,max_step=step)
                if not sol.success:raise RuntimeError(sol.message)
                energies=[];closures=[]
                for z in sol.y.T:
                    _,row=candidate.evaluate(m,z[:-2],drive,forces)
                    energies.append(abs(row['energy']+z[-2]-z[-1]-energy0));closures.append(float(max(abs(row['closure']))))
                runs.append(dict(tolerance=tol,maximum_step_s=step,state=sol.y[:,-1].tolist(),accepted_steps=len(sol.t)-1,nfev=sol.nfev,
                    max_energy_error_J=max(energies),max_closure_m=max(closures)))
            left=np.array(runs[0]['state']);right=np.array(runs[1]['state']);state_error=float(max(abs(left-right)))
            tension_error=float(max(abs(candidate.original.f.batch_law(m.material,left[14:14+3*n].reshape(n,3))[0]-candidate.original.f.batch_law(m.material,right[14:14+3*n].reshape(n,3))[0]).ravel()))
            initial_error=float(max(abs(right[:-2]-y)))
            checks=dict(temporal_state=state_error<1e-7,temporal_tension=tension_error<.01,energy=all(r['max_energy_error_J']<1e-6 for r in runs),closure=all(r['max_closure_m']<1e-9 for r in runs),
                static_preserved=name!='static' or initial_error<1e-7,nonzero_wave=name!='velocity_wave' or initial_error>1e-4)
            case=dict(cells=n,name=name,runs=runs,checks=checks,maximum_temporal_state_error=state_error,maximum_temporal_tension_error_N=tension_error,maximum_change_from_initial=initial_error,
                support_forces_N=forces.tolist(),drive_force_N=drive)
            cases.append(case);(a.output/f'{n}-{name}.json').write_text(artifact_json.dumps(case),encoding='utf-8');print(dict(cells=n,name=name,checks=checks),flush=True)
    result=dict(passed=all(all(r['checks'].values()) for r in cases) and before==sources(),sources_unchanged=before==sources(),source_manifest=before,
        elapsed_s=time.perf_counter()-started,cases=len(cases),scope='Six 50 microsecond vertical static/perturbed cases at two temporal resolutions. Explicit external support forces; not a person/receiver equilibrium, cross-mesh wave convergence or full 3D/mission adoption.')
    (a.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k!='source_manifest'})
    if not result['passed']:raise RuntimeError('Vertical candidate gate failed')
