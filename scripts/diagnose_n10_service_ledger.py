"""Read a retained failing state and inspect its next interval, without acceptance."""
import argparse,json,time
from pathlib import Path
from dataclasses import replace
import numpy as np
from scripts import run_n10_service as service


def run(directory,output,experiment=False):
    if output.exists():raise ValueError('Fresh diagnostic output required')
    output.mkdir(parents=True)
    saved=json.loads((directory/'failure.json').read_bytes())
    if experiment:
        old=json.loads((directory/'summary.json').read_bytes())
        template,env,_,_,_=service.fixture();m=service.restart.restore(template,old['model'])
        if replace(m,numerical_backend='reference')!=template:raise ValueError('Unchanged physical parameters required')
        raw=old['final'];drive=service.restart.restore(service.d.initial(m),raw['drive']);service.d.validate(m,drive)
        history=tuple({**r,'before':tuple(r['before']),'after':tuple(r['after'])} for r in raw['events'])
        state=service.h.State(drive,tuple(raw['modes']),raw['projection_work'],history)
    else:m,env,state,_,_,_=service.restart.unpack(service.restart.canonical(saved['runtime']))
    # Backend-only diagnostic: preserve original state/physics/source receipt.
    m=replace(m,numerical_backend='reference')
    original=service.stiff.global_quadrature.integrate_segments;rows=[]
    def inspect(rate,points,positive_indices,**kwargs):
        times=np.linspace(points[0],points[-1],1001)
        values=np.asarray([rate(t) for t in times])
        row=dict(points=points.tolist(),times=times.tolist(),rates=values.tolist(),positive_indices=positive_indices)
        rows.append(row)
        try:
            value,info=original(rate,points,positive_indices,**kwargs,max_refinements=1024)
            row.update(value=value.tolist(),info=info)
            return value,info
        except Exception as error:
            row['failure']=repr(error)
            raise
    service.stiff.global_quadrature.integrate_segments=inspect;began=time.perf_counter();failure=None
    try:
        service.stiff.advance(m,env,state,.01,fixed=tuple(saved['fixed']),request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=saved['tolerance'],maximum_step=.001)
    except Exception as error:failure=repr(error)
    finally:service.stiff.global_quadrature.integrate_segments=original
    report=dict(failure=failure,elapsed_s=time.perf_counter()-began,rows=rows,experiment=experiment,source_manifest=service.sources(),scope='Diagnostic interval only; no mission acceptance or cross-source restart claim.')
    (output/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    for row in rows:
        values=np.asarray(row['rates']);print(dict(maximum_rate=np.max(abs(values),axis=0).tolist(),maximum_second_difference=np.max(abs(np.diff(values,n=2,axis=0)),axis=0).tolist(),failure=row.get('failure')),flush=True)
    print(dict(failure=failure,elapsed_s=report['elapsed_s']),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--experiment',action='store_true');args=p.parse_args();run(args.directory,args.output,args.experiment)
