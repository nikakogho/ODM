"""Hold output through existing clutch while isolated motor settles, then open."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_rotor_sync_reference as ref
from scripts import continue_n10_service_cycle as cycle


def run_case(model,origin,hold_s,tolerance,deadline):
    if origin[3]!=0. or not 0<hold_s<2.:raise ValueError('Exactly held output and bounded prospective sequencing required')
    rhs,energy,parts=ref.system(model,origin,None);initial=np.r_[origin,0.,0.];state=initial.copy();histories=[];peak_reaction=0.
    for start,end,held in ((0.,hold_s,True),(hold_s,2.,False)):
        def actual(t,y):
            nonlocal peak_reaction
            if time.perf_counter()>deadline:raise RuntimeError('Sequenced-disconnect reference budget')
            rate=rhs(t,y)
            if held:
                peak_reaction=max(peak_reaction,abs(rate[3]*model['mechanical']['gear_axial_inertia']))
                rate[1]=rate[3]=0.
            return rate
        def jac(t,y):
            J=np.zeros((7,7))
            for k in range(5):
                h=1e-7*max(1.,abs(y[k]));plus=y.copy();minus=y.copy();plus[k]+=h;minus[k]-=h
                J[:,k]=(actual(t,plus)-actual(t,minus))/(2*h)
            return J
        grid=np.linspace(start,end,round((end-start)/.001)+1)
        sol=solve_ivp(actual,(start,end),state,method='Radau',jac=jac,rtol=tolerance,atol=np.array([1e-12]*5+[1e-15]*2)*(tolerance/1e-8),max_step=.0005,t_eval=grid)
        if not sol.success:raise RuntimeError('Complete phase required')
        history=sol.y.T;histories.extend(history if not histories else history[1:]);state=history[-1]
    history=np.array(histories);last=history[-101:];errors=[energy(y)+y[5]-y[6]-energy(initial) for y in history]
    mesh_peak=max(abs(parts(y)[0]['torque']) for y in last)
    ready=bool(max(abs(last[:,3]))<.001 and max(abs(last[:,4]))<1. and mesh_peak<1.)
    return history,dict(hold_s=hold_s,tolerance=tolerance,ready_last_100ms=ready,maximum_energy_error_J=float(max(abs(np.array(errors)))),
        peak_hold_reaction_probe_Nm=peak_reaction,peak_gear_speed_last_100ms=float(max(abs(last[:,3]))),peak_mesh_last_100ms_Nm=mesh_peak,final=history[-1].tolist())


def run(checkpoint,output):
    if output.exists():raise ValueError('Fresh sequence screen required')
    output.mkdir(parents=True);began=time.perf_counter();cp=json.loads(checkpoint.read_bytes());ref.provenance.verify(cp['source_manifest'])
    m,e,s,_,_,_=cycle.core.restart.unpack(cycle.core.restart.canonical(cp['runtime']))
    if not s.drive.isolated or s.drive.mode!='both' or s.drive.v[-1]!=0.:raise ValueError('Actual pre-opening brake/clutch held isolated state required')
    model=cp['runtime']['payload']['model'];origin=ref.state(dict(drive=cycle.asdict(s.drive)));cases=[];failure=None
    files=(checkpoint,Path(__file__),Path(ref.__file__),Path(ref.mesh.__file__),Path(ref.loss.__file__),Path(ref.r07_motor_gear.__file__),Path(ref.r08_circuit.__file__),Path(ref.provenance.__file__))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    try:
        for hold_s in (.1,.3,.5,.7):
            histories=[];runs=[];case=dict(hold_s=hold_s,completed=False,runs=runs);cases.append(case)
            for tol in (1e-8,1e-9):
                h,r=run_case(model,origin,hold_s,tol,began+120);histories.append(h);runs.append(r)
                with (output/'runs.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(r,allow_nan=False)+'\n')
            errors=np.max(abs(histories[0]-histories[1]),axis=0)
            case.update(completed=True,pair_errors=errors.tolist(),passed=all(r['ready_last_100ms'] and r['maximum_energy_error_J']<=1e-9 and r['peak_hold_reaction_probe_Nm']<1. for r in runs) and bool(np.all(errors[:5]<=np.array([1e-7,1e-7,1e-5,1e-5,1e-6]))))
            print(case,flush=True)
    except Exception as error:failure=repr(error)
    result=dict(passed=failure is None and len(cases)==4 and any(c['passed'] for c in cases),cases=cases,failure=failure,elapsed_s=time.perf_counter()-began,
        source_and_input=before,sources_unchanged=before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},hardware_safe=False,
        scope='Alternative sequence from actual pre-opening kinematics; closed-clutch/held-output subsystem constraint has zero work. No physical-state reset. Requires full-runtime and finite-clutch qualification.')
    result['passed'] &= result['sources_unchanged'];(output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('cases','source_and_input')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('checkpoint',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args();raise SystemExit(0 if run(args.checkpoint,args.output)['passed'] else 1)
