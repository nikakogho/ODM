"""Bounded common-duty architecture screen with explicit unresolved cases."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim.e03_architecture import drum,screen
from simulation.scripts.run_regression import manifest
import math


def main():
    p=argparse.ArgumentParser(); p.add_argument('--config',type=Path,required=True); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    raw=a.config.read_bytes(); c=json.loads(raw); before=manifest(); rows=[]; s=c['storage']
    dead=s['dead_wraps']*math.hypot(2*math.pi*(s['core_radius_m']+s['diameter_m']/2),s['diameter_m']*s['pitch_factor'])
    for arch in ('winding_drum','traction_capstan'):
        for fraction in (0.,.25,.5,.75,1.):
            stored=dead+fraction*c['duty']['useful_line_length_m']
            for load in c['duty']['line_loads_n']:
                for speed in c['duty']['speeds_m_s']: rows.append(screen(c,arch,stored,speed,load))
    friction=[dict(mu=mu,**screen(c,'traction_capstan',dead+c['duty']['useful_line_length_m'],c['duty']['nominal_line_speed_m_s'],1200,mu=mu)) for mu in (.08,.1,.12,.16)]
    result=dict(rows=rows,friction_sensitivity=friction,dead_wrap_length_m=dead,source_manifest=before,
                sources_unchanged=before==manifest(),input_unchanged=raw==a.config.read_bytes(),input_sha256=hashlib.sha256(raw).hexdigest(),
                hardware_predictive=False,architecture_selected=None,
                decision='Conditional E04 loaded-motion candidate: existing traction capstan, with an explicit load-side brake. No final hardware selection; launch energy/payout and friction remain separate unresolved design screens.',
                limits=['No launch dynamics','No dynamic braking/stopping distance','No measured friction or termination rating','No fabricated mass or price estimate','No level-wind reliability or capstan flaked-store routing mechanism'])
    a.output.mkdir(parents=True); (a.output/'input.json').write_bytes(raw); (a.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False))
    print(json.dumps(dict(cases=len(rows),loaded_passes={arch:sum(r['loaded_motion_passed'] for r in rows if r['architecture']==arch) for arch in ('winding_drum','traction_capstan')},
                         payout_forces={arch:sorted(set(round(r['payout_force_at_declared_acceleration_n'],3) for r in rows if r['architecture']==arch)) for arch in ('winding_drum','traction_capstan')},
                         friction=[(r['mu'],r['retention_capacity_n']) for r in friction],decision=result['decision']),indent=2))


if __name__=='__main__': main()
