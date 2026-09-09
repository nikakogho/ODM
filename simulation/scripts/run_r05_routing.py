"""Finite analytical topology campaign; never declares launch feasibility."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim.r05_routing import Rotor,Link,launch_screen,holding_screen
from simulation.scripts.run_regression import manifest

def campaign():
    rows=[]
    for j in (.00018,.0005,.002,.06,.33):
        for drag in (.5,2.,5.):
            for tail in (0.,2.,40.):
                for speed in (5.,10.,15.):
                    rotor=Rotor('payout-assembly',j,6500.)
                    row=launch_screen((rotor,),(),'payout-assembly',radius_m=.03,projectile_mass_kg=.45,
                        launcher_work_j=78.75,desired_line_speed_m_s=speed,travel_m=8.,guide_drag_n=drag,tail_tension_n=tail)
                    row.update(inertia=j,guide_drag_n=drag,tail_tension_n=tail,desired_line_speed_m_s=speed)
                    rows.append(row)
    r=(Rotor('capstan',.00018,6500.,0.),Rotor('gear-output',.002,3000.,0.),Rotor('motor-brake',.001,8000.,9.8))
    links=(Link('output-disconnect','capstan','gear-output',1.),Link('gearbox','gear-output','motor-brake',16.))
    holds=[]
    for state in ('connected','output-open','gearbox-broken'):
        ls=tuple(replace(l,closed=False) if (state=='output-open' and l.name=='output-disconnect') or (state=='gearbox-broken' and l.name=='gearbox') else l for l in links)
        for extra in (0.,30.,70.):
            rs=(replace(r[0],brake_capacity_nm=extra),*r[1:])
            for tension in (800.,1200.,2200.):
                row=holding_screen(rs,ls,'capstan',radius_m=.03,line_tension_n=tension,tail_tension_n=0.)
                row.update(state=state,independent_output_brake_nm=extra,line_tension_n=tension); holds.append(row)
    return dict(launch=rows,holding=holds,hardware_predictive=False,
        scope='Analytical lower/upper bounds only; all physical inertia/drag/capacity inputs provisional, no dynamic join')

def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    before=manifest(); report=campaign(); report.update(source_manifest=before,sources_unchanged=before==manifest())
    a.output.mkdir(parents=True); (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps(dict(launch_cases=len(report['launch']),holding_cases=len(report['holding']),sources_unchanged=report['sources_unchanged'])))
    return 0 if report['sources_unchanged'] else 1

if __name__=='__main__': raise SystemExit(main())
