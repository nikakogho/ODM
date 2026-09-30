"""New physical-law seed experiment; NEVER an old restart/source waiver."""
import argparse,json,time,hashlib
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
from scripts import run_n10_service as service


def run(source,output,stop=5.):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);raw=source.read_bytes();saved=json.loads(raw)
    template,env,_,fixed,_=service.fixture();old=saved['model']
    additions={key:getattr(template.pneumatic.plant,key) for key in ('flow_viscosity_Pa_s','restriction_length_m','discharge_coefficient','parallel_flow_paths')}
    if any(k in old['pneumatic']['plant'] for k in additions):raise ValueError('This experiment expects the explicitly old inviscid seed schema')
    old['pneumatic']['plant'].update(additions);m=service.restart.restore(template,old)
    if replace(m,numerical_backend='reference')!=template:raise ValueError('No unrecorded physical changes allowed')
    m=replace(m,numerical_backend='reference');s=saved['final'];drive=service.restart.restore(service.d.initial(m),s['drive'])
    history=tuple({**r,'before':tuple(r['before']),'after':tuple(r['after'])} for r in s['events'])
    state=service.h.State(drive,tuple(s['modes']),s['projection_work'],history)
    sources={**service.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};rows=[];baseline=service.h.accounted(m,state)
    for name,tolerance in (('normal',1e-7),('refined',1e-8)):
        began=time.perf_counter();end=state;receipts=[];failure=None
        try:
            while end.drive.time<stop-1e-12:
                end,row=service.stiff.advance(m,env,end,min(.01,stop-end.drive.time),fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=tolerance,maximum_step=.001)
                if not row['completed_interval']:raise ValueError('Unexpected physical event in held-tail experiment')
                error=service.h.accounted(m,end)-baseline
                if abs(error)>1e-5:raise ValueError('Cumulative tail energy gate failed')
                receipts.append(dict(**row,cumulative_energy_J=error))
        except Exception as error:failure=repr(error)
        row=dict(name=name,completed=failure is None,elapsed_s=time.perf_counter()-began,final=asdict(end),receipts=receipts,failure=failure)
        rows.append(row);print({k:v for k,v in row.items() if k not in ('final','receipts')},flush=True)
    errors=None
    if all(r['completed'] for r in rows):
        one=rows[0]['final']['drive'];two=rows[1]['final']['drive'];errors={k:float(np.max(abs(np.asarray(one[k])-two[k]))) for k in ('q','v','circuit','pneumatic_state','thermal_energy')}
    passed=errors is not None and errors['q']<1e-8 and errors['v']<1e-6 and max(errors[k] for k in ('circuit','pneumatic_state','thermal_energy'))<1e-7
    report=dict(passed=passed and sources=={**service.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},rows=rows,errors=errors,source_manifest=sources,input_sha256=hashlib.sha256(raw).hexdigest(),added_physical_parameters=additions,
        scope='New viscous-law experiment from saved physical coordinates; not an old-model restart or full service mission.')
    (output/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(dict(passed=report['passed'],errors=errors),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--stop',type=float,default=5.);args=p.parse_args();run(args.source,args.output,args.stop)
