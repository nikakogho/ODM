"""Bounded fresh experiment at a failed physical seed, not a restart waiver."""
import argparse,json,time,hashlib
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
from scripts import run_n10_service as service,n10_pneumatic as gas,n10_pressure_resolution as candidate


def run(source,output,tail=False):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);raw=source.read_bytes();saved=json.loads(raw)
    template,env,_,fixed,_=service.fixture();m=service.restart.restore(template,saved['model'])
    if replace(m,numerical_backend='reference')!=template:raise ValueError('Identical physical plant required')
    m=replace(m,numerical_backend='reference');s=saved['final'];drive=service.restart.restore(service.d.initial(m),s['drive'])
    history=tuple({**r,'before':tuple(r['before']),'after':tuple(r['after'])} for r in s['events'])
    state=service.h.State(drive,tuple(s['modes']),s['projection_work'],history)
    old=gas.derivative_steps;rows=[];manifest=service.sources();candidate_hash=hashlib.sha256(Path(candidate.__file__).read_bytes()).hexdigest()
    cases=[('floating-equality',candidate.steps,1e-7),('floating-equality-refined',candidate.steps,1e-8)]
    if not tail:cases.append(('old-micro-Pa-equality',old,1e-7))
    try:
        for name,law,tolerance in cases:
            gas.derivative_steps=law;began=time.perf_counter()
            try:
                end=state;receipts=[];stop=3. if tail else state.drive.time+.01
                while end.drive.time<stop-1e-12:
                    end,row=service.stiff.advance(m,env,end,min(.01,stop-end.drive.time),fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=tolerance,maximum_step=.001)
                    if not row['completed_interval']:raise ValueError('Unexpected physical event in held-tail experiment')
                    receipts.append(row)
                entry=dict(name=name,completed=True,elapsed_s=time.perf_counter()-began,receipts=receipts,final=asdict(end),failure=None)
            except Exception as error:entry=dict(name=name,completed=False,elapsed_s=time.perf_counter()-began,failure=repr(error))
            rows.append(entry);print({k:v for k,v in entry.items() if k not in ('receipts','final')},flush=True)
    finally:gas.derivative_steps=old
    errors=None
    if all(r['completed'] for r in rows[:2]):
        one=rows[0]['final']['drive'];two=rows[1]['final']['drive']
        errors={key:float(np.max(abs(np.asarray(one[key])-two[key]))) for key in ('q','v','circuit','pneumatic_state','thermal_energy')}
    passed=errors is not None and errors['q']<1e-8 and errors['v']<1e-6 and max(errors[k] for k in ('circuit','pneumatic_state','thermal_energy'))<1e-7
    report=dict(passed=passed and manifest==service.sources() and candidate_hash==hashlib.sha256(Path(candidate.__file__).read_bytes()).hexdigest(),tail_to_3s=tail,rows=rows,errors=errors,source_manifest=manifest,input_sha256=hashlib.sha256(raw).hexdigest(),
        candidate_sha256=candidate_hash,driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='Fresh reference-backend derivative experiment at saved physical state. No accepted cross-source continuation or mission pass.')
    (output/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(dict(passed=report['passed'],errors=errors),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--tail',action='store_true');args=p.parse_args();run(args.source,args.output,args.tail)
