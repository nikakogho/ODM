"""Qualify a declared engineering failure boundary, not the later fall.

Both holding capacities are physically removed. Stop at the existing N-output
fault-descent limit using a solver root. This never reclassifies the retained
half-second release spatial failures as passes or predicts later body impact.
"""
import argparse,copy,hashlib,json,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
from scripts import n09_supported_stress as stress,n09_assembly_compare as comparison,artifact_json


CONTRACT=Path('simulation/configs/n-programme-v1.json')


def sources():
    return {**stress.sources(),str(Path(__file__).relative_to(stress.a.restart.ROOT)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'scripts/n09_assembly_compare.py':hashlib.sha256(Path(comparison.__file__).read_bytes()).hexdigest(),
        CONTRACT.as_posix():hashlib.sha256(CONTRACT.read_bytes()).hexdigest()}


def run(cells,tolerance=1e-7,maximum_step=.001,jacobian_step=1e-8,mechanical_jacobian='finite'):
    before=sources();began=time.perf_counter();c,m,env,state,fixed,_,caps=stress.fixture('brake_release',cells);mm=m.mechanical
    threshold=json.loads(CONTRACT.read_text())['acceptance']['engineering_limits']['fault_descent_m']
    initial=state;initial_y=state.drive.q[-7];base=stress.a.energy(m,env,state)
    scale=stress.initial_energy_scale(m,env,state);gate=1e-6+1e-5*scale
    frames=[];intervals=[];peaks={};failure=None;event=None;worst=0.
    def outputs(drive):
        q=np.array(drive.q);v=np.array(drive.v);result={}
        for i,spring in enumerate(env.springs):
            f,_,_=spring.evaluate(mm,q,v);name='receiver' if i==len(env.springs)-1 else f'strap_{i}'
            vector=f[-11:-8] if name=='receiver' else f[-8:-5]
            result[name+'_force_N']=float(np.linalg.norm(vector));result[name+'_force_vector_N']=vector.tolist()
        return result
    def diagnostic(drive):
        o=outputs(drive);o={k:v for k,v in o.items() if 'vector' not in k}
        from dataclasses import replace
        o['energy_error_J']=abs(stress.a.energy(m,env,replace(state,drive=drive))-base)
        return o
    def record(s):
        d=s.drive;frames.append(dict(time_s=d.time,q=d.q,v=d.v,circuit=d.circuit,modes=s.modes,
            energy_error_J=stress.a.energy(m,env,s)-base,outputs=outputs(d)))
    record(state)
    try:
        while state.drive.time<.5-1e-12:
            if time.perf_counter()-began>600:raise RuntimeError('Failure-boundary case review budget exceeded')
            target=min(.5,(np.floor((state.drive.time+1e-10)/.01)+1)*.01)
            state,row=stress.stiff.advance(m,env,state,float(target-state.drive.time),fixed=fixed,
                clutch_capacity=caps[0],brake_capacity=caps[1],isolated=True,method='Radau',tolerance=tolerance,
                maximum_step=maximum_step,jacobian_step=jacobian_step,mechanical_jacobian=mechanical_jacobian,diagnostics=diagnostic,
                state_events=(('fault_descent_exceeded',lambda d:initial_y-d.q[-7]-threshold,1),))
            intervals.append(row);record(state)
            worst=max(worst,row['accepted_midpoint_diagnostic_peaks']['energy_error_J'],abs(frames[-1]['energy_error_J']))
            for name,value in row['accepted_midpoint_diagnostic_peaks'].items():peaks[name]=max(peaks.get(name,0.),value)
            if row['event']:
                event=row['event']
                if event!='fault_descent_exceeded':raise RuntimeError('Unexpected terminal event: '+event)
                break
        if event is None:raise RuntimeError('Expected failure boundary not reached within declared horizon')
    except Exception as error:failure=repr(error)
    # Mechanical gravity-work scale from actual mass-point height change;
    # chemical store and absolute gravitational datum never inflate this gate.
    from dataclasses import replace
    zero=replace(mm,gravity=(0.,0.,0.))
    def gravity(s):
        q=np.array(s.drive.q);return stress.a.w.potential(mm,q)-stress.a.w.potential(zero,q)
    scale=max(scale,abs(gravity(state)-gravity(initial)));gate=1e-6+1e-5*scale
    return dict(kind='brake_release_to_fault_limit',cells=cells,completed=failure is None,failure=failure,
        conservation_pass=bool(intervals) and worst<=gate,energy_error_J=worst,energy_gate_J=gate,
        accepted_end_s=state.drive.time,horizon_s=.5,fault_limit_m=threshold,terminal_event=event,
        engineering_outcome='descent_limit_exceeded' if event=='fault_descent_exceeded' else 'unassessed',
        ea_N=mm.ea,viscosity_N_s=env.dissipation.strain_viscosity,tolerance=tolerance,
        maximum_step_s=maximum_step,jacobian_step=jacobian_step,frames=frames,intervals=intervals,peaks=peaks,
        mechanical_jacobian=mechanical_jacobian,
        input=c,model=asdict(m),environment=asdict(env),initial_state=asdict(initial),final_state=asdict(state),
        sources=before,sources_unchanged=before==sources(),wall_s=time.perf_counter()-began,
        scope='Failure-threshold trajectory only; not half-second release qualification, safe stopping or later impact')


def compare(a,b):
    for r in (a,b):
        if not all(r[k] for k in ('completed','conservation_pass','sources_unchanged')):raise ValueError('Complete conservative failure-boundary cases required')
        if r['terminal_event']!='fault_descent_exceeded' or r['engineering_outcome']!='descent_limit_exceeded':raise ValueError('Same explicit engineering failure required')
        if abs(r['frames'][-1]['time_s']-r['accepted_end_s'])>1e-12:raise ValueError('Actual terminal frame required')
        descent=r['frames'][0]['q'][-7]-r['frames'][-1]['q'][-7]
        if abs(descent-r['fault_limit_m'])>1e-8:raise ValueError('Actual threshold crossing required')
    if a['fault_limit_m']!=b['fault_limit_m']:raise ValueError('Same declared descent threshold required')
    end=.01*np.floor(min(a['accepted_end_s'],b['accepted_end_s'])/.01+1e-10)
    def prefix(r):
        result=copy.deepcopy(r);result.update(duration_s=float(end),accepted_end_s=float(end),events=[])
        result['frames']=[f for f in result['frames'] if f['time_s']<=end+1e-12]
        return result
    history=comparison.compare(prefix(a),prefix(b))
    time_error=abs(a['accepted_end_s']-b['accepted_end_s']);terminal={}
    for name,field,sl,limit in (('carrier_position','q',slice(0,3),.002),('carrier_velocity','v',slice(0,3),.005),
        ('carrier_orientation','q',slice(3,6),.005),('person_orientation','q',slice(-5,-2),.005),
        ('person_position','q',slice(-8,-5),.002),('person_velocity','v',slice(-8,-5),.005),
        ('hook_position','q',slice(-11,-8),.002),('hook_velocity','v',slice(-11,-8),.005)):
        error=float(np.linalg.norm(np.array(a['frames'][-1][field][sl])-b['frames'][-1][field][sl]))
        terminal[name]=dict(error=error,limit=limit,passed=error<=limit)
    for name,field,index,limit in (('paid_length','q',6,.002),('paid_rate','v',6,.005),('current','circuit',0,.2)):
        error=abs(a['frames'][-1][field][index]-b['frames'][-1][field][index])
        terminal[name]=dict(error=error,limit=limit,passed=error<=limit)
    for name in ('receiver','strap_0','strap_1'):
        key=name+'_force_vector_N';x=np.array(a['frames'][-1]['outputs'][key]);y=np.array(b['frames'][-1]['outputs'][key]);error=float(np.linalg.norm(x-y));limit=2.+.005*max(np.linalg.norm(x),np.linalg.norm(y))
        terminal[key]=dict(error=error,limit=float(limit),passed=bool(error<=limit))
    return dict(passed=history['passed'] and time_error<=.0001 and all(v['passed'] for v in terminal.values()),
        common_prefix_end_s=float(end),prefix_comparison=history,terminal_time_error_s=time_error,terminal_outputs=terminal,
        engineering_outcome='descent_limit_exceeded',scope='Numerical agreement on the same unsafe threshold outcome; no pass for later fall')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cells',type=int,default=16);p.add_argument('--tolerance',type=float,default=1e-7);p.add_argument('--maximum-step',type=float,default=.001)
    p.add_argument('--mechanical-jacobian',choices=('finite','free'),default='finite');p.add_argument('--compare',nargs=2,type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    if args.compare:
        result=compare(*(json.loads(path.read_text()) for path in args.compare));result['input_sha256']={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in args.compare};result['comparison_sources']=sources()
    else:result=run(args.cells,args.tolerance,args.maximum_step,mechanical_jacobian=args.mechanical_jacobian)
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(json.dumps(artifact_json.normalize(result),separators=(',',':'),allow_nan=False))
    print({k:v for k,v in result.items() if k not in ('frames','intervals','input','model','environment','initial_state','final_state','sources','comparison_sources')},flush=True)
    raise SystemExit(0 if result.get('passed',result.get('completed',False) and result.get('conservation_pass',False)) else 1)
