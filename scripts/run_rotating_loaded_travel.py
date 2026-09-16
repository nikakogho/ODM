"""100 ms open-loop loaded rotating travel, with independent refinement.

This is deliberately not the old sampled translating controller. One held duty
is used throughout, no position feedback or implicit brake handover is claimed.
"""
import argparse,hashlib,sys,time
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import run_rotating_loaded_window as window
from scripts import artifact_json,ale_port_checkpoint as checkpoint


def case(n,mode,step,fast,tolerance=1e-9):
    m,initial,duty,info=window.fixture.initial(n)
    requested=duty-(.01 if mode=='powered' else 0.)
    maximum_current=0.
    def observe(model,state,*args,**kwargs):
        nonlocal maximum_current
        maximum_current=max(maximum_current,abs(float(state[24+6*model.mechanical.cells])))
        return fast.evaluate(model,state,*args,**kwargs)
    observed=SimpleNamespace(**{**vars(fast),'evaluate':observe})
    advance=window.compiled.k.injected(window.compiled.interval.advance,current=observed)
    original=fast.evaluate(m,initial,requested)[1]['accounted']
    state=initial.copy();defect=0.;rows=[];samples=[initial.tolist()]
    for i in range(10):
        state,report=advance(m,state,.01,clutch=True,caps=(150.,0.),duty=requested,
                            maximum_step=step,method='Radau',tolerance=tolerance)
        defect+=report['numerical_defect'];physical=fast.evaluate(m,state,requested)[1]
        rows.append(dict(time=(i+1)*.01,report=report,energy_error=float(physical['accounted']+defect-original),
            closure=float(max(abs(physical['closure'])))))
        samples.append(state.tolist())
        print(dict(cells=n,mode=mode,step=step,time=(i+1)*.01,height=float(state[1]),
            current=float(state[24+6*n]),energy_error=rows[-1]['energy_error'],wall_s=report['elapsed_s']),flush=True)
    return dict(cells=n,mode=mode,step=step,tolerance=tolerance,initial=info,final=state.tolist(),
        samples=samples,rows=rows,maximum_rhs_current=maximum_current,
        maximum_clutch=max(r['report']['maximum_load'][0] for r in rows),
        wall_s=sum(r['report']['elapsed_s'] for r in rows))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():p.error('Fresh output required')
    args.output.mkdir(parents=True)
    files=[Path(__file__),Path(window.__file__),Path(window.fixture.__file__),Path(window.compiled.__file__),Path(window.compiled.k.__file__),Path(window.compiled.interval.__file__)]
    sources={**checkpoint.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    (args.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),
        duration=.1,limits=dict(energy=1e-6,closure=1e-9,spatial=1e-4,temporal=1e-5,current=100.,clutch=150.,minimum_extra_rise=1e-5),
        scope='160kg dry, ideal fixed anchor, rotating lumped carrier, 25:1 gear, held duty; assumed 150Nm capacity, no hardware qualification.')))
    rows=[]
    try:
        fast,_=window.compiled.adapters();m,y,duty,_=window.fixture.initial(8);start=time.perf_counter();fast.evaluate(m,y,duty);warmup=time.perf_counter()-start
        for n,mode,step in [(16,'hold',.001),(8,'powered',.001),(16,'powered',.001),(16,'powered',.0005)]:
            row=case(n,mode,step,fast);rows.append(row)
            (args.output/f'{mode}-{n}-{step}.json').write_text(artifact_json.dumps(row))
        spatial=max(float(max(abs(np.array(a[:24])-b[:24]))) for a,b in zip(rows[1]['samples'],rows[2]['samples']))
        temporal=max(float(max(abs(np.array(a)-b))) for a,b in zip(rows[2]['samples'],rows[3]['samples']))
        rise=rows[2]['final'][1]-rows[0]['final'][1]
        checks=dict(energy=max(abs(r['energy_error']) for c in rows for r in c['rows'])<1e-6,
            closure=max(r['closure'] for c in rows for r in c['rows'])<1e-9,spatial=spatial<1e-4,temporal=temporal<1e-5,
            current=max(c['maximum_rhs_current'] for c in rows)<100.,clutch=max(c['maximum_clutch'] for c in rows)<150.,
            meaningful_rise=rise>1e-5,source_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,spatial=spatial,temporal=temporal,extra_rise=rise,warmup_s=warmup)
        (args.output/'summary.json').write_text(artifact_json.dumps(result));print(result,flush=True)
        raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (args.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
