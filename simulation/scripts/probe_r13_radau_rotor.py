"""Fixed-macro-clock fully coupled regularized six-turn contact campaign."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.r13_radau_rotor import Model, AbsoluteTolerances
from simulation.scripts.run_regression import manifest
from simulation.src.odm_sim.r13_reporting import dumps


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--banded',action='store_true')
    p.add_argument('--full-newton',action='store_true')
    p.add_argument('--save-macro-states',action='store_true')
    p.add_argument('--meshes',type=int,nargs='+')
    p.add_argument('--tail-force',type=float)
    p.add_argument('--allow-initial-load-jump',action='store_true')
    p.add_argument('--fixture',type=Path,default=ROOT/'simulation/results/r13-capstan-refined-leads/summary.json')
    p.add_argument('--rtols',type=float,nargs='+',default=[1e-6,1e-8]); p.add_argument('--macro-step',type=float,default=.001)
    p.add_argument('--duration',type=float,default=.01); p.add_argument('--epsilon',type=float,default=1e-6)
    p.add_argument('--pulse-duration',type=float)
    for name in ('position-m','velocity-m-s','angle-rad','spin-rad-s','energy-J'):
        p.add_argument('--atol-'+name,type=float)
    p.add_argument('--torque',type=float,default=5.); p.add_argument('--case-budget',type=float,default=180.); a=p.parse_args()
    if any(not np.isfinite(value) or value<=0 for value in (a.duration,a.macro_step,a.epsilon,a.case_budget)) or not np.isfinite(a.torque): p.error('Positive finite times, epsilon and budget; finite torque required')
    if a.pulse_duration is not None and (not np.isfinite(a.pulse_duration) or a.pulse_duration<=0): p.error('Positive finite pulse duration required')
    if any(not np.isfinite(tol) or not 3e-14<=tol<.1 for tol in a.rtols): p.error('Invalid relative tolerance')
    if a.tail_force is not None and (not np.isfinite(a.tail_force) or a.tail_force<0): p.error('Tail force must be finite and nonnegative')
    count=round(a.duration/a.macro_step)
    if count<1 or not np.isclose(count*a.macro_step,a.duration,rtol=1e-12,atol=0): p.error('Duration must be a positive integer number of macro intervals')
    tolerance_cases=[]
    for rtol in a.rtols:
        values=asdict(AbsoluteTolerances.legacy(rtol))
        for name in values:
            value=getattr(a,'atol_'+name)
            if value is not None: values[name]=value
        try: tolerance_cases.append((rtol,AbsoluteTolerances(**values)))
        except ValueError as exc: p.error(str(exc))
    if a.output.exists(): raise SystemExit('Refusing overwrite')
    fixture_bytes=a.fixture.read_bytes()
    fixture_hash=hashlib.sha256(fixture_bytes).hexdigest()
    fixtures=json.loads(fixture_bytes)['rows']
    if a.meshes is not None:
        if not set(a.meshes).issubset({f['mesh'] for f in fixtures}): p.error('Requested mesh is not present in the fixture')
        fixtures=[f for f in fixtures if f['mesh'] in a.meshes]
    a.output.mkdir(parents=True); before=manifest(); rows=[]
    (a.output/'input-fixture.json').write_bytes(fixture_bytes)
    for fixture in fixtures:
        x=np.array(fixture['positions']); rest=np.array(fixture['reference_lengths']); mass=np.zeros(len(x))
        mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest; mass[[0,-1]]+=.01
        forces=np.zeros_like(x); tail_direction=(x[-1]-x[-2])/np.linalg.norm(x[-1]-x[-2])
        if a.tail_force is not None: forces[-1]=a.tail_force*tail_direction
        model=Model(rest,mass,epsilon=a.epsilon,pinned=(0,len(x)-1) if a.tail_force is None else (0,),external_forces=forces); n=x.size
        initial_residual=model.initial_force_residual(x)
        if initial_residual>1e-6 and not a.allow_initial_load_jump:
            message=f'Initial free-node force imbalance {initial_residual:.9g} N exceeds 1e-6 N. Prepare a balanced fixture, or explicitly request a load-jump experiment.'
            (a.output/'failure.md').write_text(message); raise SystemExit(message)
        for rtol,tolerances in tolerance_cases:
            y=np.r_[x.ravel(),np.zeros(n+4)]; initial=y.copy(); e0=model.energy(y)
            dt=a.duration/count; trace=[]; saved=initial.copy() if count//2==0 else None; failure=None; restart=False
            stats={'nfev':0,'njev':0,'nlu':0,'internal_steps':0}; start=time.perf_counter()
            pulse_duration=a.duration if a.pulse_duration is None else a.pulse_duration
            torque=lambda t:a.torque*np.sin(np.pi*t/pulse_duration)**2 if t<=pulse_duration else 0.
            last_update=[0.]; diagnostics={}
            def progress(info):
                diagnostics.update(info)
                now=time.perf_counter()
                if now-last_update[0]>1.:
                    (a.output/'internal-progress.json').write_text(dumps({'mesh':fixture['mesh'],'rtol':rtol,'elapsed_s':now-start,**info}))
                    last_update[0]=now
            try:
                for index in range(count):
                    y,solution=model.step(y,index*dt,dt,torque,rtol,deadline=start+a.case_budget,banded=a.banded,absolute_tolerances=tolerances,full_newton=a.full_newton,progress=progress)
                    for key in ('nfev','njev','nlu'): stats[key]+=getattr(solution,key)
                    stats['internal_steps']+=len(solution.t)-1
                    for k in range(1,len(solution.t)):
                        state=solution.y[:,k]; xx,vv,ww=model.unpack(state); energy=model.energy(state)+state[-2]-state[-1]-e0
                        trace.append({'time':solution.t[k],'angle_rad':state[2*n],'omega_rad_s':ww,
                                      'maximum_displacement_m':float(np.max(np.linalg.norm(xx-x,axis=1))),
                                      'heat_J':state[-2],'shaft_work_J':state[-1],'energy_closure_J':energy,'quadrature_J':0.})
                        if abs(energy)>1e-7+1e-4*abs(state[-1]): raise RuntimeError('Radau physical energy-closure gate failed')
                    if index+1==count//2: saved=y.copy()
                    if a.save_macro_states:
                        snapshot={'mesh':fixture['mesh'],'rtol':rtol,'macro_index':index+1,'time_s':(index+1)*dt,
                                  'state':y,'fixture_sha256':fixture_hash,'source_manifest':before,
                                  'scope':'Accepted macro state for diagnosis; not a standalone authorized runtime checkpoint'}
                        (a.output/f'macro-{fixture["mesh"]}-{rtol:g}-{index+1:04d}.json').write_text(dumps(snapshot))
                    (a.output/'progress.json').write_text(dumps({'mesh':fixture['mesh'],'rtol':rtol,'phase':'forward','completed_macros':index+1,'total_macros':count,'elapsed_s':time.perf_counter()-start}))
                elapsed=time.perf_counter()-start; resumed=saved
                restart_start=time.perf_counter()
                for index in range(count//2,count):
                    resumed,_=model.step(resumed,index*dt,dt,torque,rtol,deadline=restart_start+a.case_budget,banded=a.banded,absolute_tolerances=tolerances,full_newton=a.full_newton)
                    (a.output/'progress.json').write_text(dumps({'mesh':fixture['mesh'],'rtol':rtol,'phase':'restart','completed_macros':index+1-count//2,'total_macros':count-count//2,'elapsed_s':time.perf_counter()-start}))
                restart=np.array_equal(y,resumed)
            except Exception as exc: failure=str(exc); elapsed=time.perf_counter()-start
            xx,vv,ww=model.unpack(y)
            row={'mesh':fixture['mesh'],'dt':dt,'rtol':rtol,'absolute_tolerances':asdict(tolerances),'duration':a.duration,'pulse_duration':pulse_duration,'amplitude_Nm':a.torque,'epsilon':a.epsilon,'tail_force_N':a.tail_force,'tail_force_direction':tail_direction,'initial_free_force_residual_N':initial_residual,'initial_load_jump_allowed':a.allow_initial_load_jump,
                 'failure':failure,'restart_exact':restart,'elapsed_s':elapsed,'total_with_restart_s':time.perf_counter()-start,
                 'angle':y[2*n],'omega':ww,'trace':trace,'final_positions':xx,'final_velocity':vv,'final_state':y,'statistics':stats,'last_internal_diagnostic':diagnostics}
            rows.append(row); (a.output/'partial.json').write_text(dumps({'rows':rows})); print(dumps({k:v for k,v in row.items() if k not in ('trace','final_positions','final_velocity','final_state')}),flush=True)
    (a.output/'summary.json').write_text(dumps({'rows':rows,'source_manifest':before,'sources_unchanged':before==manifest(),
        'fixture_sha256':fixture_hash,'fixture_unchanged':fixture_bytes==a.fixture.read_bytes(),'input_fixture_snapshot':'input-fixture.json',
        'case_budget_s_per_phase':a.case_budget,'method':'radau-regularized','banded':a.banded,'full_newton':a.full_newton,
        'physical_parameters':{'inertia_kg_m2':model.inertia,'ea_N':model.ea,'normal_line_stiffness_N_m2':model.stiffness,'radius_m':model.radius,'mu':model.mu,'density_kg_m':.015,'endpoint_mass_kg':.01,'pinned':'both endpoints' if a.tail_force is None else 'first endpoint','tail_force_N':a.tail_force,'external_force_energy':'constant-world-force potential -F dot x'},
        'scope':'Fixed cylinder carrier; exact restart only at declared macro boundaries, no internal-integrator restart claim. Numerical damping is not physical heat; quadrature_J=0 supplies no compensating ledger.'}))
