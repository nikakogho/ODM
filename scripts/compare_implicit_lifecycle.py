"""Explicitly scoped refinement/cross-solver gate with physical/source checks."""
import argparse,json,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from experiments import variational_winding as w


def compare(a,b,kind):
    if kind not in ('refinement','tolerance-refinement','cross-solver'):raise ValueError('Named comparison kind')
    for row in (a,b):
        if not row['completed_horizon'] or not row['source_unchanged']:raise ValueError('Completed source-frozen runs')
    for key in ('model','environment','receiver','controller_parameters','controller_period','energy_reference'):
        if a[key]!=b[key]:raise ValueError('Matching physical model and controller required')
    manifests=[{k.replace('\\','/'):v for k,v in row['source_manifest'].items()} for row in (a,b)]
    common=set(manifests[0])&set(manifests[1])
    required={'experiments/variational_winding.py','experiments/variational_compiled.py','experiments/variational_electrical.py','experiments/variational_hybrid.py','work/material_runtime/controller.py'}
    if not required<=common or any(manifests[0][k]!=manifests[1][k] for k in common):raise ValueError('Shared physics sources differ or are missing')
    if kind=='refinement':
        if manifests[0]!=manifests[1] or a['method']!=b['method'] or a['tolerance']!=b['tolerance'] or b['outer_dt']!=a['outer_dt']/2:raise ValueError('Identical sources/tolerance and halved outer interval required')
    elif kind=='tolerance-refinement':
        if manifests[0]!=manifests[1] or a['method']!=b['method'] or a['outer_dt']!=b['outer_dt'] or not 0<b['tolerance']<a['tolerance']<1:
            raise ValueError('Identical sources/method/outer interval and strictly tighter positive tolerance required')
    else:
        methods=[r.get('method','explicit-adaptive' if r.get('adaptive') else 'unknown') for r in (a,b)]
        allowed={'scripts/adaptive_trial.py','scripts/implicit_drive_trial.py','scripts/implicit_hybrid_candidate.py','scripts/implicit_capture_candidate.py','scripts/run_implicit_lifecycle_candidate.py','scripts/passive_heat_quadrature.py'}
        if set(methods)!={'Radau-candidate','explicit-adaptive'} or not (set(manifests[0])^set(manifests[1]))<=allowed:raise ValueError('Only declared solver implementation difference permitted')
    states=[row['final_state']['hybrid']['drive'] for row in (a,b)]
    captures=[row['final_state'] for row in (a,b)];hybrids=[row['hybrid'] for row in captures]
    model=w.Model(**{k:tuple(v) if isinstance(v,list) else v for k,v in a['model']['mechanical'].items()})
    for state,row in zip(states,(a,b)):
        w.validate(model,state['q'],state['v'])
        if np.shape(state['circuit'])!=(10,) or not np.all(np.isfinite(state['circuit'])) or not np.isfinite(state['time']) or state['time']<0 or not np.isfinite(row['max_energy_error']) or row['max_energy_error']<0:raise ValueError('Complete finite physical state and energy error')
    if abs(states[0]['time']-states[1]['time'])>1e-10:raise ValueError('Matching physical horizon')
    errors={k:float(np.max(abs(np.array(states[0][k])-states[1][k]))) for k in ('q','v','circuit')}
    ledgers=[]
    for state,hybrid,capture in zip(states,hybrids,captures):
        values=[state['clutch_heat'],state['brake_heat'],state['environment_heat'],hybrid['projection_work'],capture['fracture_heat']]
        if not np.all(np.isfinite(values)) or min(values[:3]+values[4:])<0:raise ValueError('Complete finite physical heat and projection ledgers')
        if any(type(row[key]) is not bool for row,keys in ((state,('bms_open','isolated')),(capture,('crossed','failed'))) for key in keys):raise ValueError('Typed physical topology')
        ledgers.append(values)
    errors['ledgers']=float(np.max(abs(np.array(ledgers[0])-ledgers[1])))
    physical_topology=(all(states[0][key]==states[1][key] for key in ('bms_open','isolated')) and hybrids[0]['modes']==hybrids[1]['modes'] and all(captures[0][key]==captures[1][key] for key in ('crossed','failed')) and (captures[0]['anchor'] is None)==(captures[1]['anchor'] is None))
    errors['anchor']=float(np.max(abs(np.array(captures[0]['anchor'])-captures[1]['anchor']))) if all(r['anchor'] is not None for r in captures) else 0.
    topology=[x['kind'] for x in a['events']]==[x['kind'] for x in b['events']]
    errors['event_time']=max((abs(x['time']-y['time']) for x,y in zip(a['events'],b['events'])),default=0.) if topology else None
    limits=dict(q=1e-6,v=1e-5,circuit=1e-5,event_time=1e-7,ledgers=1e-6,anchor=1e-6);passed=topology and physical_topology and all(errors[k] is not None and errors[k]<bound for k,bound in limits.items()) and max(a['max_energy_error'],b['max_energy_error'])<1e-6
    return dict(passed=passed,kind=kind,errors=errors,limits=limits,energy_limit=1e-6,horizon=states[0]['time'],scope='Matched endpoint/event solver check only; not mesh or full-duty qualification')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('coarse',type=Path);p.add_argument('fine',type=Path);p.add_argument('--kind',choices=('refinement','tolerance-refinement','cross-solver'),required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    result=compare(*[json.loads(path.read_text()) for path in (a.coarse,a.fine)],a.kind)
    result['inputs']={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in (a.coarse,a.fine)};result['checker_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
