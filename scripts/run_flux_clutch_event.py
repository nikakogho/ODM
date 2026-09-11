"""Clutch sign reversal, refined explicit comparison and complete saved states."""
import argparse,json,hashlib,sys
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.run_supported_flux_reference import fixture,h
from scripts import flux_event_candidate as hybrid,flux_interval_checkpoint as checkpoint


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);sources={**checkpoint.sources(),str(Path(hybrid.__file__).resolve()):hashlib.sha256(Path(hybrid.__file__).read_bytes()).hexdigest(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),str(Path('scripts/run_supported_flux_reference.py').resolve()):hashlib.sha256(Path('scripts/run_supported_flux_reference.py').read_bytes()).hexdigest()}
    m,initial=fixture(4);y=np.array(initial.physical);y[40]=2.;initial=replace(initial,physical=tuple(y));reference=h.accounted(m,initial);rows=[]
    for method,scale in [('explicit',1.),('explicit',.5),('implicit',1.),('implicit',.5)]:
        state=initial
        if method=='explicit':
            while state.time<.0001:state=h.step(m,state,min(scale*1e-7,.0001-state.time),caps=(1.,0.))
        else:state,_=hybrid.advance(m,state,.0001,clutch_capacity=1.,brake_capacity=0.,tolerance=1e-8 if scale==1 else 1e-10)
        row=dict(method=method,scale=scale,model=asdict(m),state=asdict(state),energy_error=h.accounted(m,state)-reference);rows.append(row);(a.output/f'{method}-{scale}.json').write_text(json.dumps(row,indent=2));print(dict(method=method,scale=scale,energy_error=row['energy_error'],events=state.events),flush=True)
    error=max(float(np.max(abs(np.asarray(row['state']['physical'])-rows[1]['state']['physical']))) for row in rows);event_error=max(abs(row['state']['events'][0]['time']-rows[1]['state']['events'][0]['time']) for row in rows)
    checks=dict(state=error<1e-6,event_time=event_error<1e-9,topology=all(row['state']['modes']==(-1,2) and len(row['state']['events'])==1 and row['state']['events'][0]['kind']=='zero_slip' for row in rows),energy=max(abs(row['energy_error']) for row in rows)<1e-6,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()))
    report=dict(passed=all(checks.values()),checks=checks,state_error=error,event_time_error=event_error,source_manifest=sources,scope='100 microsecond weak-clutch reversal, fixed housing and pre-attached lumped load; no hardware qualification')
    (a.output/'summary.json').write_text(json.dumps(report,indent=2));print(report);raise SystemExit(0 if report['passed'] else 1)
