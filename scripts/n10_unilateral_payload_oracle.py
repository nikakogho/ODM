"""Exact harmonic/ballistic one-cell held-line oracle, including slack.

No common-runtime integrator, force routine or event localizer is reused.
The scalar reference excludes lateral motion, damping and moving boundaries.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path


def trajectory(*,mass,density,length,ea,gravity,outlet,x0,v0,dt):
    values=(mass,density,length,ea,gravity,outlet,x0,v0,dt)
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in values) or min(mass,length,ea,gravity)<=0 or min(density,dt)<0:
        raise ValueError('Finite scalar physical inputs required')
    inertia=mass+density*length/3.;weight=mass+density*length/2.
    g=weight*gravity/inertia;k=ea/length;omega=math.sqrt(k/inertia)
    boundary=outlet+length;equilibrium=boundary+g/omega**2
    x=x0;v=v0;t=0.;events=[]
    slack=x<boundary or (x==boundary and v<0.)
    energy=lambda xx,vv:.5*inertia*vv**2+.5*k*max(0.,xx-boundary)**2-weight*gravity*(xx-boundary)
    initial_energy=energy(x,v)
    while t<dt:
        if len(events)>10000:raise ValueError('Oracle event budget exceeded')
        if slack:
            crossing=(-v+math.sqrt(max(0.,v*v-2*g*(x-boundary))))/g
            step=min(dt-t,crossing)
            x,v=x+v*step+.5*g*step*step,v+g*step
        else:
            a=x-equilibrium;b=v/omega;amplitude=math.hypot(a,b)
            if amplitude<=equilibrium-boundary:crossing=math.inf
            else:
                phase=math.atan2(b,a);theta=math.acos(-(equilibrium-boundary)/amplitude)
                crossing=((theta+phase)%(2*math.pi))/omega
            step=min(dt-t,crossing);angle=omega*step
            x,v=equilibrium+a*math.cos(angle)+b*math.sin(angle),omega*(-a*math.sin(angle)+b*math.cos(angle))
        t+=step
        if step==crossing:
            events.append(dict(time_s=t,kind='retension' if slack else 'slack'))
            x=boundary;slack=not slack
        if x<=outlet:raise ValueError('Positive axial span required; folded cable outside oracle')
    return dict(position=x,velocity=v,events=events,slack=slack,
        energy_error_J=energy(x,v)-initial_energy,effective_inertia_kg=inertia)


def run(source,checkpoint,output):
    if output.exists():raise ValueError('Fresh oracle receipt required')
    doc=json.loads(source.read_bytes());cp=json.loads(checkpoint.read_bytes());saved=cp['runtime']['payload']
    if doc['completed'] is not True or doc['failure'] is not None or doc['sources_unchanged'] is not True:
        raise ValueError('Complete source-frozen diagnostic required')
    p=doc['model']['mechanical'];q=doc['initial']['drive']['q'];v=doc['initial']['drive']['v']
    fixed=(0,1,2,3,4,5,8,9)
    if p['cells']!=1 or p['person_mass'] or p['lower_mass'] or p['winding_pitch'] or p['guide_axial_inertia'] or p['mesh_fractions']:
        raise ValueError('Straight uniform one-cell point-load scope required')
    if not set(fixed).issubset(cp['fixed']) or any(abs(q[i])+abs(v[i])>1e-15 for i in fixed) or p['gravity'][1:]!=[0.,0.] or p['outlet'][1:]!=[0.,0.]:
        raise ValueError('Fixed axial origin and no lateral velocity required')
    if saved['model']!=doc['model'] or saved['springs'] or saved['bending']['rigidity']!=0. or saved['self_contact']['enabled'] is not False or saved['dissipation']['air_density'] or saved['dissipation']['strain_viscosity']:
        raise ValueError('Same undamped spring-free and contact-free model required')
    index=next(i for i,r in enumerate(doc['frames']) if r['kind']=='after_brake_zero_slip')
    start=doc['frames'][index];rows=doc['frames'][index:]+[r for r in doc['samples'] if r['time_s']>start['time_s']]
    if any(r['modes'][1]!=0 or abs(r['paid_length_m']-start['paid_length_m'])>1e-12 for r in rows):
        raise ValueError('Uninterrupted held length required')
    errors=[];predictions=[]
    for row in rows:
        pred=trajectory(mass=p['hook_mass'],density=p['density'],length=start['paid_length_m'],ea=p['ea'],gravity=p['gravity'][0],outlet=p['outlet'][0],x0=start['payload_down_m'],v0=start['payload_speed_m_s'],dt=row['time_s']-start['time_s'])
        errors.append((abs(pred['position']-row['payload_down_m']),abs(pred['velocity']-row['payload_speed_m_s'])))
        predictions.append(dict(time_s=row['time_s'],**pred))
    final=max(predictions,key=lambda r:r['time_s'])
    result=dict(passed=max(e[0] for e in errors)<1e-7 and max(e[1] for e in errors)<1e-5,
        start_s=start['time_s'],end_s=final['time_s'],observations=len(rows),
        maximum_position_error_m=max(e[0] for e in errors),maximum_velocity_error_m_s=max(e[1] for e in errors),
        final=final,source_manifest={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source,checkpoint,Path(__file__))},
        scope='Exact piecewise one-cell fixed-length axial oracle. Slack and elastic recapture, not a settled stop or distributed cable validation.')
    output.mkdir(parents=True);(output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k!='source_manifest'});return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('checkpoint',type=Path);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();raise SystemExit(0 if run(a.source,a.checkpoint,a.output)['passed'] else 1)
