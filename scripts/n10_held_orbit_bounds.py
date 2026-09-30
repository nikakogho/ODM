"""Independent infinite-time bounds for the conservative held one-cell model.

Uses scalar energy and turning points, not time integration or sampled peaks.
Only the existing unilateral oracle's explicitly restricted model is accepted.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
from scripts import n10_unilateral_payload_oracle as oracle


def bounds(*,mass,density,length,ea,gravity,outlet,x0,v0):
    values=(mass,density,length,ea,gravity,outlet,x0,v0)
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in values) or min(mass,length,ea,gravity)<=0 or density<0 or x0<=outlet:
        raise ValueError('Finite positive axial one-cell domain required')
    inertia=mass+density*length/3.;weight=(mass+density*length/2.)*gravity
    k=ea/length;boundary=outlet+length;extension=x0-boundary
    energy=.5*inertia*v0*v0+.5*k*max(0.,extension)**2-weight*extension
    equilibrium=weight/k;omega=math.sqrt(k/inertia)
    # Stable expression for energy above the minimum when taut.
    excess=.5*inertia*v0*v0+.5*k*(extension-equilibrium)**2 if extension>=0 else energy+.5*weight*equilibrium
    amplitude=math.sqrt(2*excess/k)
    upper=equilibrium+amplitude
    lower=-energy/weight if energy>0 else equilibrium-amplitude
    if boundary+lower<=outlet:raise ValueError('Orbit leaves positive axial span; folded route outside model')
    slack=energy>0
    period=2*math.pi/omega
    if slack:
        crossing_speed=math.sqrt(2*energy/inertia)
        period=2*math.acos(-equilibrium/amplitude)/omega+2*crossing_speed/(weight/inertia)
    return dict(minimum_position_m=boundary+lower,maximum_position_m=boundary+upper,
        maximum_speed_m_s=math.sqrt(2*excess/inertia),maximum_tension_N=k*upper,
        minimum_tension_N=max(0.,k*lower),enters_slack=slack,period_s=period,
        energy_above_equilibrium_J=excess,effective_inertia_kg=inertia,
        settled_without_dissipation=excess==0.)


def run(source,checkpoint,output):
    if output.exists():raise ValueError('Fresh bounds output required')
    # This validates the saved model's scope and compares its actual tail to
    # the independently integrated piecewise analytical motion first.
    output.mkdir(parents=True)
    validation=oracle.run(source,checkpoint,output/'oracle-check')
    if not validation['passed']:raise ValueError('Saved held tail fails independent oracle')
    doc=json.loads(source.read_bytes());p=doc['model']['mechanical']
    start=next(r for r in doc['frames'] if r['kind']=='after_brake_zero_slip')
    result=bounds(mass=p['hook_mass'],density=p['density'],length=start['paid_length_m'],
        ea=p['ea'],gravity=p['gravity'][0],outlet=p['outlet'][0],x0=start['payload_down_m'],v0=start['payload_speed_m_s'])
    fault_position=doc['fault_join']['before']['drive']['q'][7]
    result.update(start_s=start['time_s'],maximum_post_lock_drop_from_fault_m=max(0.,result['maximum_position_m']-fault_position),
        post_lock_drop_within_0_15_m=result['maximum_position_m']-fault_position<=.15,
        hardware_safe=False,source_manifest={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source,checkpoint,Path(__file__),Path(oracle.__file__))},
        scope='Infinite-time bounds only while this undamped fixed-length one-cell boundary remains unchanged. Excludes earlier braking peak, moving housing, distributed waves and real dissipative material.')
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print(result,flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('checkpoint',type=Path);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();run(a.source,a.checkpoint,a.output)
