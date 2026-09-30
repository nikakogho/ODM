"""Same saved physical hold state, old versus pressure-resolved derivatives.

Explicit numerical experiment, NOT an authorized cross-source restart. The
original source-bound restart is untouched. No physical parameters are refit.
"""
import argparse,json,time,hashlib
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
from scripts import run_n10_service as service,n10_pneumatic as pneumatic


def run(source,output):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);raw=source.read_bytes();old=json.loads(raw)
    template,env,_,fixed,_=service.fixture();m=service.restart.restore(template,old['model'])
    if replace(m,numerical_backend='reference')!=template:raise ValueError('Physical seed does not match current unchanged plant')
    env=replace(env,mechanical=m.mechanical)
    saved=old['final'];drive=service.restart.restore(service.d.initial(m),saved['drive']);service.d.validate(m,drive)
    history=tuple({**row,'before':tuple(row['before']),'after':tuple(row['after'])} for row in saved['events'])
    state=service.h.State(drive,tuple(saved['modes']),saved['projection_work'],history)
    sources={**service.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};rows=[];law=pneumatic.derivative_steps
    began=time.perf_counter();service.d.accounted(m,drive)
    y,rhs,_=service.d.interval(m,drive,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,environment=env)
    rhs(y);compile_s=time.perf_counter()-began
    try:
        for name,tolerance in (('pressure-resolved',1e-7),('pressure-resolved-refined',1e-8),('legacy-relative',1e-7)):
            pneumatic.derivative_steps=(lambda p,y,c,steps,**kw:steps) if name=='legacy-relative' else law
            start=time.perf_counter()
            try:
                end,row=service.stiff.advance(m,env,state,.002,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=tolerance,maximum_step=.001)
                result=dict(name=name,tolerance=tolerance,completed=row['completed_interval'],elapsed_s=time.perf_counter()-start,receipt=row,final=asdict(end),failure=None)
            except Exception as error:result=dict(name=name,tolerance=tolerance,completed=False,elapsed_s=time.perf_counter()-start,failure=repr(error))
            rows.append(result);print({k:v for k,v in result.items() if k not in ('receipt','final')},flush=True)
    finally:pneumatic.derivative_steps=law
    comparisons=[]
    if all(row['completed'] for row in rows):
        for i in (1,2):
            one=rows[0]['final']['drive'];two=rows[i]['final']['drive']
            errors={key:float(np.max(abs(np.asarray(one[key])-two[key]))) for key in ('q','v','circuit','pneumatic_state','thermal_energy')}
            checks=dict(q=errors['q']<1e-8,v=errors['v']<1e-6,circuit=errors['circuit']<1e-7,pneumatic_state=errors['pneumatic_state']<1e-7,thermal_energy=errors['thermal_energy']<1e-7)
            comparisons.append(dict(against=rows[i]['name'],errors=errors,checks=checks,passed=all(checks.values())))
    unchanged=sources=={**service.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    report=dict(passed=len(comparisons)==2 and all(x['passed'] for x in comparisons) and unchanged,source_manifest=sources,sources_unchanged=unchanged,
        physical_seed_sha256=hashlib.sha256(raw).hexdigest(),physical_seed_file=str(source),compile_and_prime_s=compile_s,rows=rows,comparisons=comparisons,
        scope='Fresh derivative experiment at retained physical state; not cross-source restart authorization, long hold or completed mission qualification.')
    (output/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(dict(passed=report['passed'],comparisons=comparisons),flush=True);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    raise SystemExit(0 if run(args.source,args.output)['passed'] else 1)
