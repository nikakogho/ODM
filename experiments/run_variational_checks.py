"""Bounded rotating-winding reference checks, independent of the old fixture."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments import variational_winding as w


def sources():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('experiments').glob('*.py')}


def run(ea,dt,duration):
    m=w.Model(ea=ea,outlet=(0.,.2,0.));q,v=w.initial(m,stretch=1+60/ea)
    v[:3]=(.1,-.2,.3)
    for i in range(m.cells):v[7+3*i:10+3*i]=v[:3]
    v[-2]=10.;start=w.evaluate(m,q,v);errors=dict(energy=0.,momentum=0.,angular_momentum=0.)
    count=round(duration/dt);begin=time.perf_counter()
    for _ in range(count):
        q,v=w.step(m,q,v,dt);row=w.evaluate(m,q,v)
        for key in errors:errors[key]=max(errors[key],float(np.linalg.norm(row[key]-start[key])))
    return dict(ea=ea,dt=dt,duration=duration,steps=count,wall_seconds=time.perf_counter()-begin,
                maximum_errors=errors,q=q.tolist(),v=v.tolist())


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    a.output.mkdir(parents=True);before=sources();results=[]
    for ea,dt,duration in ((6000.,2e-5,.002),(2500000.,1e-6,.0002)):
        coarse=run(ea,dt,duration);fine=run(ea,dt/2,duration)
        qerror=float(np.max(np.abs(np.asarray(coarse['q'])-fine['q'])))
        gates=dict(energy=max(r['maximum_errors']['energy'] for r in (coarse,fine))<1e-6,
                   momentum=max(r['maximum_errors']['momentum'] for r in (coarse,fine))<1e-8,
                   angular_momentum=max(r['maximum_errors']['angular_momentum'] for r in (coarse,fine))<1e-8,
                   coordinate_refinement=qerror<1e-6)
        results.append(dict(coarse=coarse,fine=fine,coordinate_difference=qerror,gates=gates,passed=all(gates.values())))
    report=dict(source_manifest=before,sources_unchanged=before==sources(),cases=results,
                scope='Independent rotating-carrier reference; no drive circuit, capture, contact or articulated/harness integration')
    report['passed']=report['sources_unchanged'] and all(r['passed'] for r in results)
    (a.output/'summary.json').write_text(json.dumps(report,indent=2));print(report)
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
