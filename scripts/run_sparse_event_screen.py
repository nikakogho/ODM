"""Sparse fixed-mode solver inside unchanged event localization, independent checks."""
import argparse, hashlib, json, sys, time
from pathlib import Path
from types import SimpleNamespace
from dataclasses import asdict, replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import sparse_interval_backend as sparse, compiled_continuation as cp, run_flux_arrest_reference as arrest

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);q=p.parse_args()
    if q.output.exists():p.error('Fresh output required')
    q.output.mkdir(parents=True)
    files=[Path(__file__),Path(sparse.__file__),Path(arrest.__file__),Path('scripts/run_supported_flux_reference.py')]
    sources={**cp.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (q.output/'manifest.json').write_text(json.dumps(dict(sources=sources,runtime=cp.runtime()),indent=2))
    implicit=SimpleNamespace(**{**vars(sparse.compiled.implicit),'advance':sparse.advance})
    hybrid=sparse.compiled.injected(sparse.compiled.events.advance,implicit=implicit)
    rows=[]
    try:
        for kind in ('arrest','capacity','clutch'):
            if kind=='clutch':
                m,s=arrest.fixture(4);y=np.array(s.physical);y[40]=2.;s=replace(s,physical=tuple(y));duration=1e-4;caps=(1.,0.)
            else:
                m,s=arrest.initial(kind);duration=2e-6 if kind=='arrest' else 1e-4;caps=(0.,150. if kind=='arrest' else 109.55)
            energy=arrest.h.accounted(m,s)
            for method in ('dense','sparse','explicit'):
                began=time.perf_counter()
                if method=='explicit':
                    end=s
                    while end.time<duration:end=arrest.h.step(m,end,min(5e-8,duration-end.time),caps=caps)
                else:
                    advance=hybrid if method=='sparse' else sparse.compiled.hybrid_advance
                    end,_=advance(m,s,duration,clutch_capacity=caps[0],brake_capacity=caps[1],tolerance=1e-9)
                row=dict(kind=kind,method=method,state=asdict(end),elapsed_s=time.perf_counter()-began,energy_error=arrest.h.accounted(m,end)-energy)
                rows.append(row);(q.output/f'{kind}-{method}.json').write_text(json.dumps(row,indent=2));print({k:v for k,v in row.items() if k!='state'},flush=True)
        errors=[]
        for i in range(0,len(rows),3):
            a,b,d=rows[i:i+3]
            errors.append(dict(kind=a['kind'],state_error=max(float(np.max(abs(np.array(x['state']['physical'])-d['state']['physical']))) for x in (a,b)),event_error=max(abs(x['state']['events'][-1]['time']-d['state']['events'][-1]['time']) for x in (a,b)),topology=all(x['state']['modes']==d['state']['modes'] and [e['kind'] for e in x['state']['events']]==[e['kind'] for e in d['state']['events']] for x in (a,b))))
        checks=dict(state=max(r['state_error'] for r in errors)<1e-6,event=max(r['event_error'] for r in errors)<1e-9,topology=all(r['topology'] for r in errors),energy=max(abs(r['energy_error']) for r in rows)<1e-6,sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,errors=errors,scope='Three short four-cell events; no broad mesh, supervisor restart or full lifecycle qualification')
        (q.output/'summary.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
        raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (q.output/'failure.json').write_text(json.dumps(dict(error=repr(exc),completed_cases=len(rows)),indent=2));raise
