"""One cost-reviewed tight 100-cell trajectory, reusing accepted normal work.

Saved normal 52/100 yaw-rate difference is 0.006305 rad/s versus the unchanged
0.005 spatial gate, down from 0.039895 for 28/52. This is diagnostic only until
time refinement. Allow 750 s/interval, 1800 s total; no accuracy relaxation.
"""
import argparse,hashlib,json,subprocess,sys,time,types
from pathlib import Path
from dataclasses import asdict,fields,replace
from contextlib import contextmanager
import numpy as np
from scripts import artifact_json,n09_mesh_bound_provenance as bounds
from work import n09_swivel_local_candidate as old

REV='ef4369bc'


def historical(name):
    path='experiments/variational_'+name+'.py';text=subprocess.check_output(['git','show',REV+':'+path],text=True)
    key='experiments._n09_old_'+name;module=types.ModuleType(key);module.__package__='experiments';sys.modules[key]=module;exec(compile(text,path,'exec'),module.__dict__);return module


def no_actuator_parity(m,e,s,fixed):
    legacy=historical('electrical');hybrid=historical('hybrid');hybrid.drive=legacy
    lm=legacy.Model(**{f.name:getattr(m,f.name) for f in fields(legacy.Model)})
    if m.pneumatic_mount is not None:raise ValueError('Disabled optional mount required')
    rows=[]
    for angle,speed in ((0.,1.),(.002,-.4),(-.002,.4)):
        q=np.array(s.drive.q);v=np.array(s.drive.v);q[m.mechanical.swivel_index]+=angle;v[m.mechanical.swivel_index]=speed;current=replace(s.drive,q=tuple(q),v=tuple(v));prior=legacy.State(**asdict(current))
        args=dict(request=0.,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True)
        with old.base.response.installed():
            a,ra,_=old.base.a.d.interval(m,current,**args);b,rb,_=legacy.interval(lm,prior,**args);A=ra(a);B=rb(b)
        difference=float(np.max(abs(A-B)));row=dict(angle=angle,speed=speed,maximum_rhs_difference=difference,passed=bool(np.array_equal(a,b) and np.array_equal(A,B)));rows.append(row)
        if not row['passed']:raise ValueError('Disabled-piston RHS changed from parent')
    # Mode equations must also remain identical, not merely the advancing RHS.
    A=old.base.a.h.system(m,current,e,fixed);B=hybrid.system(lm,prior,e,fixed)
    if not all(np.array_equal(a,b) for a,b in zip(A,B)):raise ValueError('Disabled-piston mode dynamics changed')
    return rows


@contextmanager
def reviewed_budget():
    stiff=old.base.probe.stiff;original=stiff.advance
    def advance(*args,heat_refinements=1,**kwargs):
        requested=kwargs.get('tolerance',1e-8);limit=10*requested;began=time.perf_counter();attempts=[];budget=stiff.EvaluationBudget(wall_s=750.)
        for attempt in range(heat_refinements+1):
            tol=requested*10.**(-attempt);remaining=750-(time.perf_counter()-began)
            if tol<1e-11 or remaining<=0:raise RuntimeError('Reviewed interval budget/tolerance boundary')
            try:end,row=stiff._advance(*args,**{**kwargs,'tolerance':tol},heat_error_limit=limit,wall_budget=remaining,_budget=budget)
            except stiff.HeatConsistencyError as error:
                attempts.append(error.audit)
                if attempt==heat_refinements:raise
                continue
            row.update(accepted_attempt_calls=row['calls'],numerical_attempts=[*attempts,dict(accepted=True,tolerance=tol,heat_limit_J=limit,heat_error_J=row['heat_quadrature_correction_J'])],requested_tolerance=requested,elapsed_s=time.perf_counter()-began,evaluation_counts_including_retries=budget.counts.copy(),reviewed_wall_budget_s=750.)
            row['calls']+=sum(a['calls'] for a in attempts);return end,row
    stiff.advance=advance
    try:yield
    finally:stiff.advance=original


def run(parent,fine,static,output):
    if output.exists():raise ValueError('Fresh tight recovery required')
    output.mkdir();began=time.perf_counter();sources={**old.base.probe.initial.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,old.__file__,old.base.__file__,old.local.__file__,old.contact.__file__,old.spatial.__file__,old.base.tangent.__file__,old.base.response.__file__)}}
    sources[str(Path(bounds.__file__))]=hashlib.sha256(Path(bounds.__file__).read_bytes()).hexdigest()
    paths=[parent/'summary.json',parent/'100.json',parent/'100-1e-07.json',fine/'summary.json',fine/'52-1e-08.json',static/'52.json'];inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    result=dict(scope=__doc__,passed=False,sources=sources,inputs=inputs,budget_s=1800,legacy_revision=REV)
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        allowed={'experiments/variational_electrical.py','experiments/variational_hybrid.py','scripts/variational_restart.py'}
        for folder in (parent,fine):
            receipt=json.loads((folder/'summary.json').read_bytes())
            if not receipt['sources_unchanged']:raise ValueError('Parent source race rejected')
            for p,h in receipt['sources'].items():
                if hashlib.sha256(Path(p).read_bytes()).hexdigest()==h:continue
                relative=Path(p).resolve().relative_to(Path.cwd()).as_posix()
                if relative not in allowed and not bounds.accepts(p,h):raise ValueError('Unreviewed parent source change: '+p)
        m,e,s,fixed=old.load(parent,100);saved=json.loads((parent/'100.json').read_bytes())
        native=artifact_json.normalize(asdict(m))
        if any(native[k]!=v for k,v in saved['model'].items()):raise ValueError('Old physical model fields changed')
        normal=json.loads((parent/'100-1e-07.json').read_bytes())
        if not normal['completed'] or not normal['energy_passed']:raise ValueError('Only complete accepted normal trajectory reusable')
        result['disabled_mount_equivalence']=no_actuator_parity(m,e,s,fixed)
        old.local.Prepared(m,e,s.drive,fixed).evaluate(s.drive,False)
        result['preparation_s']=time.perf_counter()-began
        with old.local.installed(),reviewed_budget():tight=old.base.segmented_probe(m,e,s,fixed,1e-8,began+1800,output/'accepted-prefix.json')
        (output/'100-1e-08.json').write_text(artifact_json.dumps(tight),encoding='utf-8')
        if not tight['completed'] or not tight['energy_passed']:raise RuntimeError('Tight physical/heat trajectory failed')
        result['temporal']=old.spatial.compare(m,e,normal,m,e,tight,temporal=True)
        if not result['temporal']['passed']:raise RuntimeError('Time-refinement gate failed')
        mm,ee,_,_=old.load(static,52);prior=json.loads((fine/'52-1e-08.json').read_bytes());result['spatial']=old.spatial.compare(mm,ee,prior,m,e,tight,temporal=False);result['passed']=result['spatial']['passed']
    except Exception as error:result['failure']=repr(error)
    result.update(sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in {**sources,**inputs}.items()),elapsed_s=time.perf_counter()-began)
    result['passed'] &= result['sources_unchanged'] and result['elapsed_s']<=1800
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','inputs')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('fine',type=Path);p.add_argument('static',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.parent,a.fine,a.static,a.output)['passed'] else 1)
