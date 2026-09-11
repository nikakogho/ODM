"""Resolved stiff-brake zero-slip event reference for a future implicit join."""
import argparse,json,sys,hashlib
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.run_supported_flux_reference import fixture,h
from scripts import flux_hybrid_checkpoint as checkpoint


def initial(case='arrest'):
    m,s=fixture(4);y=np.array(s.physical);g=y[14:26].reshape(4,3);y[7]=.001;y[26:38]=(.001*g).ravel();y[11:14]=.001*g[-1]
    if case=='capacity':
        y[7]=0.;y[11:14]=0.;y[26:38]=0.;y[4]=-.01;y[26:38].reshape(4,3)[:,1]=-.01*(1-(np.arange(4)+.5)/4)
    elif case!='arrest':raise ValueError('Known event reference case')
    return m,replace(s,physical=tuple(y))


def run(dt,case='arrest'):
    m,s=initial(case);reference=h.accounted(m,s);duration=2e-6 if case=='arrest' else 1e-4;capacity=150. if case=='arrest' else 109.55
    while s.time<duration:s=h.step(m,s,min(dt,duration-s.time),caps=(0.,capacity))
    return dict(model=asdict(m),state=asdict(s),energy_error=h.accounted(m,s)-reference,dt=dt)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--case',choices=['arrest','capacity'],default='arrest');a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);sources={**checkpoint.sources(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),str(Path('scripts/run_supported_flux_reference.py').resolve()):hashlib.sha256(Path('scripts/run_supported_flux_reference.py').read_bytes()).hexdigest()};rows=[run(1e-7,a.case),run(5e-8,a.case)];error=float(np.max(abs(np.asarray(rows[0]['state']['physical'])-rows[1]['state']['physical'])))
    for i,row in enumerate(rows):(a.output/f'{i}.json').write_text(json.dumps(row,indent=2))
    checks=dict(target_mode=all(row['state']['modes']==(2,0 if a.case=='arrest' else 1) for row in rows),event_present=all(any(e['kind']==('zero_slip' if a.case=='arrest' else 'capacity') for e in row['state']['events']) for row in rows),refinement=error<1e-6,energy=max(abs(row['energy_error']) for row in rows)<1e-6)
    checks['sources_unchanged']=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==digest for p,digest in sources.items())
    report=dict(passed=all(checks.values()),checks=checks,state_error=error,source_manifest=sources,scope=f'Short full-weight pre-attached {a.case} event reference only')
    (a.output/'summary.json').write_text(json.dumps(report,indent=2));print(report);print(rows[0]['state']['events']);raise SystemExit(0 if report['passed'] else 1)
