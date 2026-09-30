"""New-design open-clutch rotor experiment with an explicit output synchronizer."""
import argparse,copy,hashlib,json,time
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_rotor_sync_reference as ref
from scripts.n10_service_schedule import smooth


def torque(speed,t,capacity,delay=.05,ramp=.05,epsilon=1e-4):
    if capacity<0 or delay<0 or ramp<=0 or epsilon<=0:raise ValueError('Physical nonnegative capacity/delay and positive ramp/speed units required')
    return -capacity*smooth((t-delay)/ramp)*np.tanh(speed/epsilon)


def case(model,origin,capacity,tolerance,deadline,*,delay=.05):
    rhs,energy,parts=ref.system(model,origin,None);jg=model['mechanical']['gear_axial_inertia'];initial=np.r_[origin,0.,0.,0.]
    def actual(t,y):
        if time.perf_counter()>deadline:raise RuntimeError('Synchronizer reference review budget')
        rate=rhs(t,y[:7]);tau=torque(y[3],t,capacity,delay);rate[3]+=tau/jg
        return np.r_[rate,-tau*y[3]]
    def jac(t,y):
        # Ledger columns have exactly zero feedback. Explicit physical-state
        # differencing avoids adaptive finite-difference factors overflowing on
        # identically zero work/heat columns near rest.
        J=np.zeros((8,8))
        for k in range(5):
            h=1e-7*max(1.,abs(y[k]));plus=y.copy();minus=y.copy();plus[k]+=h;minus[k]-=h
            J[:,k]=(actual(t,plus)-actual(t,minus))/(2*h)
        return J
    grid=np.arange(2001)*.001
    sol=solve_ivp(actual,(0.,2.),initial,method='Radau',jac=jac,rtol=tolerance,atol=np.array([1e-12]*5+[1e-15]*3)*(tolerance/1e-8),max_step=.0005,t_eval=grid)
    if not sol.success or sol.y.shape[1]!=len(grid):raise RuntimeError('Complete synchronizer reference required')
    history=sol.y.T;last=history[-101:];errors=[energy(y)+y[5]-y[6]+y[7]-energy(initial) for y in history]
    mesh_peak=max(abs(parts(y)[0]['torque']) for y in last);ready=bool(max(abs(last[:,3]))<.001 and max(abs(last[:,4]))<1. and mesh_peak<1.)
    return history,dict(capacity_Nm=capacity,delay_s=delay,tolerance=tolerance,ready_last_100ms=ready,
        energy_passed=bool(max(abs(np.array(errors)))<=1e-9),maximum_energy_error_J=float(max(abs(np.array(errors)))),
        peak_gear_speed_last_100ms=float(max(abs(last[:,3]))),peak_current_A=float(max(abs(history[:,4]))),peak_mesh_last_100ms_Nm=mesh_peak,
        synchronizer_heat_J=float(history[-1,7]),final=history[-1].tolist(),evaluations=sol.nfev)


def run(parent,output):
    if output.exists():raise ValueError('Fresh new-design screen required')
    output.mkdir(parents=True);began=time.perf_counter();doc=json.loads(parent.read_bytes());ref.provenance.verify(doc['source_manifest'])
    model=copy.deepcopy(doc['model']);origin=ref.state(doc['final']);extra=1e-6
    model['mechanical']['gear_axial_inertia']+=extra;model['electrical']['gear']['output_inertia']+=extra
    files=(parent,Path(__file__),Path(ref.__file__),Path(ref.mesh.__file__),Path(ref.loss.__file__),Path(ref.r07_motor_gear.__file__),Path(ref.r08_circuit.__file__),Path(ref.provenance.__file__),Path('scripts/n10_service_schedule.py'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    rows=[];failure=None
    try:
        for capacity,delay in ((0.,.05),(.004,.05),(.04,.05),(.4,.05),(.04,2.5)):
            histories=[];runs=[];row=dict(capacity_Nm=capacity,delay_s=delay,completed=False,runs=runs);rows.append(row)
            for tol in (1e-8,1e-9):
                h,r=case(model,origin,capacity,tol,began+120,delay=delay);histories.append(h);runs.append(r)
                with (output/'runs.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(r,allow_nan=False)+'\n')
            errors=np.max(abs(histories[0]-histories[1]),axis=0)
            row.update(completed=True,pair_errors=errors.tolist(),numerical_passed=all(r['energy_passed'] for r in runs) and bool(np.all(errors[:5]<=np.array([1e-7,1e-7,1e-5,1e-5,1e-6]))),ready=all(r['ready_last_100ms'] for r in runs))
            print(row,flush=True)
    except Exception as error:failure=repr(error)
    result=dict(passed=failure is None and len(rows)==5 and all(r['numerical_passed'] for r in rows) and [r['ready'] for r in rows]==[False,True,True,True,False],
        cases=rows,failure=failure,elapsed_s=time.perf_counter()-began,added_rotor_inertia_kg_m2=extra,new_initial_model=model,new_initial_rotor_state=origin.tolist(),
        source_and_input=before,sources_unchanged=before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        hardware_safe=False,scope='Separate new-design reference initialized from prior kinematics, not a continuation with added mass. Smooth friction/ramp assumptions, no static lock or calibrated actuator/part rating.')
    result['passed'] &= result['sources_unchanged']
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('cases','new_initial_model','source_and_input')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args();raise SystemExit(0 if run(args.parent,args.output)['passed'] else 1)
