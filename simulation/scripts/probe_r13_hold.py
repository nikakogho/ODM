"""Do not infer static holding from short slipping-drive energy tests."""
from dataclasses import replace
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.tests.test_r13_drive_world import fixture
from simulation.src.odm_sim import r13_drive_world as m


def trial(dt):
    model,s=fixture(dt)
    model=replace(model,mechanical=replace(model.mechanical,connectors=()))
    physical=replace(s.mechanical,rotor_angles=(0.,)*4,rotor_speeds=(0.,)*4,
                     cable=replace(s.mechanical.cable,b=.2))
    s=replace(s,mechanical=physical,electrical=replace(s.electrical,current=0.))
    initial=m.accounted(model,s)
    for _ in range(round(.005/dt)): s=m.step(model,s,m.Command(duty=.2,brake=1.))
    return {'dt':dt,'rotor_angles':s.mechanical.rotor_angles,'rotor_speeds':s.mechanical.rotor_speeds,
            'contact_heat':s.contact_heat,'energy_error':abs(m.accounted(model,s)-initial)}


if __name__=='__main__':
    out=ROOT/'results/r13c/holding-probe-resolved.json'; rows=[]
    for dt in (1e-5,5e-6,2.5e-6):
        row=trial(dt); rows.append(row); print(json.dumps(row),flush=True)
    report={'rows':rows,'sources':m.sources(),'passed':all(max(abs(x) for x in r['rotor_angles'][1:])<1e-12 and max(abs(x) for x in r['rotor_speeds'][1:])<1e-12 for r in rows)}
    out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed']}),flush=True)
