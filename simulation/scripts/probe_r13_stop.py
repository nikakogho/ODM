"""Longer drive stop/engagement probe, with a disconnected neutral cable."""
from dataclasses import replace
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.tests.test_r13_drive_world import fixture
from simulation.src.odm_sim import r13_drive_world as m


def trial(dt):
    model,s=fixture(dt); model=replace(model,mechanical=replace(model.mechanical,connectors=()))
    s=replace(s,mechanical=replace(s.mechanical,cable=replace(s.mechanical.cable,b=.2)))
    initial=m.accounted(model,s); maximum=0.; stops=[]; previous=s.mechanical.rotor_speeds
    for _ in range(round(.03/dt)):
        s=m.step(model,s,m.Command(control_power=False,brake=1.))
        maximum=max(maximum,abs(m.accounted(model,s)-initial))
        for i,(a,b) in enumerate(zip(previous,s.mechanical.rotor_speeds)):
            if abs(a)>1e-9 and abs(b)<=1e-9: stops.append({'rotor':i,'time':s.electrical.time})
        previous=s.mechanical.rotor_speeds
    return {'dt':dt,'rotor_speeds':s.mechanical.rotor_speeds,'rotor_angles':s.mechanical.rotor_angles,
            'contact_heat':s.contact_heat,'energy_error':maximum,'stops':stops}


if __name__=='__main__':
    rows=[]; out=ROOT/'results/r13c/stop-probe.json'
    for dt in (5e-5,2.5e-5,1.25e-5):
        row=trial(dt); rows.append(row); print(json.dumps(row),flush=True)
    changes=[max(abs(a-b) for a,b in zip(x['rotor_speeds'],y['rotor_speeds'])) for x,y in zip(rows,rows[1:])]
    report={'rows':rows,'sources':m.sources(),'changes':changes,'passed':all(r['stops'] and r['energy_error']<1e-5 for r in rows) and changes[-1]<max(1e-8,changes[0]*.6)}
    out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8'); print(json.dumps({'passed':report['passed'],'changes':changes}),flush=True)
