"""Fixed short full-weight articulated two-brake release/hold gate."""
import argparse,json,hashlib
from dataclasses import asdict
from pathlib import Path
import numpy as np
from scripts import supported_articulated_dual as fixture


def assess(a,b,hold):
    m,_,_=fixture.fixture()
    for r in (a,b,hold):
        if not r.get('completed_horizon') or not r.get('sources_unchanged') or r['model']!=json.loads(json.dumps(asdict(m))):raise ValueError('Complete source-frozen matching full-weight fixture')
    if a['source_manifest']!=b['source_manifest'] or a['source_manifest']!=hold['source_manifest']:raise ValueError('Matching solver sources')
    if a['commands']!=b['commands'] or a['commands'][0]['brake_capacities']!=[10.,50.] or hold['commands'][0]['brake_capacities']!=[50.,50.]:raise ValueError('Explicit release and hold commands')
    if a['duration']!=.002 or b['duration']!=a['duration'] or hold['duration']!=a['duration'] or a['dt']!=2*b['dt']:raise ValueError('Fixed horizon and half timestep')
    states=[r['final_state']['drive'] for r in (a,b,hold)]
    errors={key:float(np.max(abs(np.asarray(states[0][key])-np.asarray(states[1][key])))) for key in ('q','v','circuit','friction_heat')}
    errors['environment_heat']=abs(states[0]['environment_heat']-states[1]['environment_heat'])
    errors['projection_work']=abs(a['final_state']['projection_work']-b['final_state']['projection_work'])
    initial=np.asarray(a['initial_state']['q']);changes=[]
    for s in states:changes.append([float(s['q'][m.mechanical.cable.indices(i)[6]]-initial[m.mechanical.cable.indices(i)[6]]) for i in (0,1)])
    hold_motion=float(np.max(abs(np.asarray(states[2]['q'])-np.asarray(hold['initial_state']['q']))))
    limits=dict(q=1e-8,v=1e-6,circuit=1e-6,friction_heat=1e-6,environment_heat=1e-6,projection_work=1e-6)
    checks=dict(refinement=all(errors[k]<=v for k,v in limits.items()),released_line_pays_out=all(x[0]>1e-4 for x in changes[:2]),other_line_stays_braked=all(abs(x[1])<1e-10 for x in changes[:2]),release_heat=all(s['friction_heat'][1]>.001 for s in states[:2]),hold=hold_motion<1e-8 and max(abs(np.asarray(states[2]['v'])))<1e-7 and sum(states[2]['friction_heat'])<1e-8,energy=max(r['max_energy_error'] for r in (a,b,hold))<1e-6,modes=a['final_state']['modes']==b['final_state']['modes'])
    return dict(passed=bool(all(checks.values())),checks={k:bool(v) for k,v in checks.items()},errors=errors,limits=limits,payout_changes_m=changes,brake_heat_j=[s['friction_heat'] for s in states],hold_max_coordinate_change=hold_motion,scope='2 ms from full-weight equilibrium; no full fall, lift, stopping-distance, thermal or hardware-capacity qualification')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('half',type=Path);p.add_argument('hold',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    paths=(a.baseline,a.half,a.hold);result=assess(*(json.loads(p.read_text()) for p in paths));result['inputs']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result)
    raise SystemExit(0 if result['passed'] else 1)
