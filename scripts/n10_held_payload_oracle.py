"""Independent closed-form axial payload oracle for a taut, held one-cell line."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def trajectory(*,mass,density,length,ea,gravity,outlet,x0,v0,dt):
    if any(not math.isfinite(x) for x in (mass,density,length,ea,gravity,outlet,x0,v0,dt)) or min(mass,length,ea)<=0 or min(density,gravity,dt)<0:
        raise ValueError('Physical scalar oscillator inputs required')
    inertia=mass+density*length/3
    weight_mass=mass+density*length/2
    stiffness=ea/length;omega=math.sqrt(stiffness/inertia)
    equilibrium=outlet+length+weight_mass*gravity/stiffness
    a=x0-equilibrium;b=v0/omega;amplitude=math.hypot(a,b)
    if equilibrium-amplitude<=outlet+length:raise ValueError('Taut-only analytical reference would enter slack')
    return dict(position=equilibrium+a*math.cos(omega*dt)+b*math.sin(omega*dt),
        velocity=-a*omega*math.sin(omega*dt)+b*omega*math.cos(omega*dt),
        frequency_Hz=omega/(2*math.pi),amplitude_m=amplitude,
        velocity_amplitude_m_s=omega*amplitude,effective_inertia_kg=inertia)


def run(source,checkpoint,output):
    if output.exists():raise ValueError('Fresh oracle receipt required')
    raw=source.read_bytes();doc=json.loads(raw);saved=json.loads(checkpoint.read_bytes())['runtime']['payload']
    if not doc['completed'] or doc['failure'] is not None:raise ValueError('Completed diagnostic required')
    p=doc['model']['mechanical'];q=doc['initial']['drive']['q']
    if p['cells']!=1 or p['person_mass'] or p['lower_mass'] or p['winding_pitch'] or p['guide_axial_inertia'] or max(abs(x) for x in q[:6])>1e-15 or p['gravity'][1:]!=[0.,0.] or p['outlet'][1:]!=[0.,0.]:
        raise ValueError('Fixed origin, straight axial one-cell point-load scope required')
    if saved['model']!=doc['model'] or saved['springs'] or saved['dissipation']['air_density'] or saved['dissipation']['strain_viscosity']:
        raise ValueError('Same undamped spring-free environment required')
    index=next(i for i,r in enumerate(doc['frames']) if r['kind']=='after_brake_zero_slip')
    # Pre- and post-event states can share a clock; begin at the actual joined
    # state, not the pre-event slipping row at that same time.
    tail=doc['frames'][index:];start=tail[0]
    if any(r['modes'][1]!=0 or abs(r['paid_length_m']-start['paid_length_m'])>1e-12 for r in tail):raise ValueError('Uninterrupted held length required')
    errors=[];predicted=None
    for row in tail:
        predicted=trajectory(mass=p['hook_mass'],density=p['density'],length=start['paid_length_m'],ea=p['ea'],gravity=p['gravity'][0],outlet=p['outlet'][0],x0=start['payload_down_m'],v0=start['payload_speed_m_s'],dt=row['time_s']-start['time_s'])
        errors.append((abs(predicted['position']-row['payload_down_m']),abs(predicted['velocity']-row['payload_speed_m_s'])))
    result=dict(passed=max(x[0] for x in errors)<1e-8 and max(x[1] for x in errors)<1e-7,
        start_s=start['time_s'],end_s=tail[-1]['time_s'],observations=len(tail),
        maximum_position_error_m=max(x[0] for x in errors),maximum_velocity_error_m_s=max(x[1] for x in errors),
        predicted_final=predicted,source_manifest={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source,checkpoint,Path(__file__))},
        scope='Closed-form undamped, taut, axial one-cell limit. Verifies elastic payload oscillation, not a safe stop or calibrated rope damping.')
    output.mkdir(parents=True);(output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k!='source_manifest'});return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('checkpoint',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.source,a.checkpoint,a.output)
