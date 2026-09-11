"""Shared-clock split reel clutch/brake campaign; failures are retained."""
import argparse,json,hashlib,sys,time
from pathlib import Path
from dataclasses import asdict,replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import flux_split_hybrid as h


def case(kind,scale,wound=False):
    m=h.drive.Model()
    if wound:m=replace(m,mechanical=replace(m.mechanical,winding=h.drive.rigid.reel.storage.Winding()))
    s=h.initial(m,speed=.02 if kind=='brake' else 0.);size=14+6*m.mechanical.cells
    if kind=='engage':
        y=np.array(s.physical);y[size+2]=1.;s=replace(s,physical=tuple(y))
    reference=h.accounted(m,s);began=time.perf_counter();maximum=0.;count=0
    try:
        for segment,end in enumerate((.01,.02)):
            caps=(1.,0.) if kind in ('engage','isolation') else (0.,.1) if kind=='brake' else (0.,1. if segment==0 else .001)
            isolated=kind=='isolation' and segment==1;duty=.1 if kind in ('engage','isolation') else 0.
            while s.time<end:
                s=h.step(m,s,min(scale*1e-5,end-s.time),duty,caps,connected=not isolated,isolated=isolated);count+=1;maximum=max(maximum,abs(h.accounted(m,s)-reference))
                if time.perf_counter()-began>120:raise RuntimeError('Declared per-case runtime budget')
        result=dict(completed=True)
    except Exception as error:result=dict(completed=False,error=repr(error))
    result.update(kind=kind,dt_scale=scale,model=asdict(m),final_state=asdict(s),energy_reference=reference,max_energy_error=maximum,steps=count,elapsed_s=time.perf_counter()-began);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--wound',action='store_true');a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    paths=[Path(__file__),Path(h.__file__),Path(h.drive.__file__),Path(h.drive.rigid.__file__),Path(h.drive.rigid.reel.__file__),Path(h.drive.rigid.reel.f.__file__),Path(h.drive.rigid.reel.storage.__file__),Path(h.drive.reduced_coulomb.__file__),Path(h.drive.reduced_coulomb.modes.__file__),Path(h.drive.rigid.geared.__file__),Path('simulation/src/odm_sim/r08_circuit.py')];manifest={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};rows=[];a.output.mkdir(parents=True)
    paths.append(Path(h.drive.rigid.environment_port.__file__));manifest={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    for kind in ('engage','brake','capacity_drop','isolation'):
        for scale in (1.,.5):
            row=case(kind,scale,a.wound);rows.append(row);(a.output/f'{kind}-{scale}.json').write_text(json.dumps(row,indent=2));print({k:v for k,v in row.items() if k not in ('model','final_state')},flush=True)
    differences=[];topology=True;event_error=0.
    for arow,brow in zip(rows[::2],rows[1::2]):
        astate=arow['final_state'];bstate=brow['final_state'];differences.append(float(max(abs(np.array(astate['physical'])-bstate['physical']))));topology&=astate['modes']==bstate['modes'] and [(e['kind'],e['before'],e['after']) for e in astate['events']]==[(e['kind'],e['before'],e['after']) for e in bstate['events']]
        event_error=max(event_error,max((abs(x['time']-y['time']) for x,y in zip(astate['events'],bstate['events'])),default=0.))
    checks=dict(completed=all(r['completed'] for r in rows),physical_refinement=max(differences)<1e-6,event_topology=bool(topology),event_time=event_error<1e-8,energy=max(r['max_energy_error'] for r in rows)<1e-6,sources_unchanged=manifest=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    report=dict(passed=all(checks.values()),checks=checks,physical_errors=differences,event_time_error=event_error,source_manifest=manifest,scope='20 ms shared current, ALE reel, independent clutch/brake events; fixed housing, soft cable, no guide/contact/body or full-duty qualification')
    (a.output/'summary.json').write_text(json.dumps(report,indent=2));print(report);raise SystemExit(0 if report['passed'] else 1)
