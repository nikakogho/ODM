"""Predeclared architecture stress grid plus comparison, not trajectory proof."""
import argparse,hashlib,itertools,json
from pathlib import Path
from scripts.n02_feasibility import ROOT,Design,assess,brakes


def run(output):
    if output.exists():raise ValueError('Fresh output required')
    spec_path=ROOT/'simulation/configs/pfs47-catalogue-screen.json';spec,_=brakes.parse(spec_path.read_bytes())
    files=[Path(__file__),ROOT/'scripts/n02_feasibility.py',spec_path]
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    # Existing exploratory fields are frozen here before the stress campaign.
    designs={'traction_light':Design(architecture='traction_capstan',core_m=.02,width_m=.08,traction_radius_m=.024,disc_m=.1524),
        'winding_comparator':Design(core_m=.04,width_m=.12,calipers_per_drive=2)}
    rows=[]
    for name,d in designs.items():
        for person,angle,lines,acc,mu,wear in itertools.product((60.,90.,120.),(0.,30.,60.),(1,2),(0.,.5,1.),(.08,.16,.3),(0.,.003048)):
            rows.append(dict(name=name,**assess(d,spec,person_kg=person,angle_deg=angle,lines=lines,acceleration=acc,mu=mu,wear_m=wear)))
    summary=dict(source_manifest=before,sources_unchanged=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in before.items()),cases=len(rows),
        by_design={n:dict(cases=sum(r['name']==n for r in rows),all_targets_pass=sum(r['conditional_candidate'] and r['name']==n for r in rows),
            bounds_except_mass_pass=sum(r['conditional_except_provisional_mass_goal'] and r['name']==n for r in rows)) for n in designs},
        scope='Conditional algebraic envelope; no dynamic capture/thermal/structural/hardware acceptance.')
    output.mkdir(parents=True)
    for name,obj in [('cases',rows),('summary',summary)]:
        (output/f'{name}.json').write_text(json.dumps(obj,indent=2,allow_nan=False),encoding='utf-8')
    print(summary)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.output)
