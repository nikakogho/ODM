"""Actual-state geometry export for N05; no fabricated intermediate dynamics."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scripts import n04_model as a,artifact_json


def export(source,output):
    if output.exists():raise ValueError('Fresh output required')
    config=json.loads((source/'config.json').read_text());summary=json.loads((source/'summary.json').read_text());raw=json.loads((source/'frames.json').read_text())
    m,env,initial,ownership=a.build(config['input']);mm=m.mechanical;q0=np.asarray(initial.drive.q)
    doc=a.package.derived(config['input']['package']);side=config['input']['active_side']
    origins={'carrier':q0[:3],'person':q0[mm.size-8:mm.size-5]}
    rotations={'carrier':a.w.rotation(q0[3:6])[0],'person':a.w.rotation(q0[mm.size-5:mm.size-2])[0]}
    boxes=[]
    for part in doc['components']:
        if part['name'].startswith(side+'_') and part['owner'] in ('projectile','variable_rope'):continue
        actor='person' if part['owner']=='person_harness' else 'carrier';R=rotations[actor]
        boxes.append(dict(name=part['name'],actor=actor,mass_kg=part['mass_kg'],group=part['group'],
            center=(R.T@(np.asarray(part['center_m'])-origins[actor])).tolist(),rotation=(R.T@np.asarray(part['rotation'])).tolist(),dimensions=part['dimensions_m']))
    person=config['input']['person'];R=rotations['person']
    boxes.append(dict(name='person_rigid_proxy',actor='person',mass_kg=person['mass_kg'],group='person',
        center=(R.T@(np.asarray(person['center_assembly_m'])-origins['person'])).tolist(),rotation=R.T.tolist(),dimensions=person['dimensions_m']))
    frames=[]
    for row in raw:
        q=np.asarray(row['q']);v=np.asarray(row['v']);a.w.validate(mm,q,v)
        _,_,_,points,_=a.w.kinematics(mm,q)
        poses=dict(carrier=dict(center=q[:3].tolist(),rotation=a.w.rotation(q[3:6])[0].tolist()),
            person=dict(center=q[mm.size-8:mm.size-5].tolist(),rotation=a.w.rotation(q[mm.size-5:mm.size-2])[0].tolist()))
        straps=[dict(a=a.e.point(mm,q,spring.a)[0].tolist(),b=a.e.point(mm,q,spring.b)[0].tolist()) for spring in env.springs]
        phase='Brake-only hold' if row['isolated'] else 'Preload / brake held' if not row['released'] else 'Retrieve' if row['time']<4 else 'Settle / brake transfer'
        frames.append(dict(time=row['time'],poses=poses,cable=points.tolist(),straps=straps,phase=phase,
            travel_m=row['person_travel_m'],speed_m_s=row['person_speed_m_s'],current_A=row['circuit'][0],
            tension_N=max(row['line_tensions_N']),paid_m=float(q[6]),energy_error_J=row['energy_error_J'],modes=row['modes']))
    if not frames or any(b['time']<=a['time'] for a,b in zip(frames,frames[1:])):raise ValueError('Strict actual-state clock required')
    template=a.restart.ROOT/'simulation/viewer/n05-supported-template.html'
    dependencies=[Path(__file__),template,source/'config.json',source/'summary.json',source/'frames.json']
    hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in dependencies}
    data=dict(schema='n05-supported-replay-v1',frames=frames,boxes=boxes,receiver=summary['initial_equilibrium']['receiver_anchor_m'],
        person_kg=person['mass_kg'],equipment_kg=summary['initial_equilibrium']['total_mass_kg']-person['mass_kg'],
        result=dict(passed=summary['passed'],error=summary['error'],checks=summary['checks']),sources=hashes,
        scope=summary['scope'])
    text=template.read_text(encoding='utf-8')
    if text.count('__N05_DATA__')!=1:raise ValueError('One replay data slot')
    output.mkdir(parents=True);(output/'replay.html').write_text(text.replace('__N05_DATA__',artifact_json.dumps(data).replace('<','\\u003c')),encoding='utf-8')
    (output/'replay.json').write_text(artifact_json.dumps(data),encoding='utf-8')
    report=dict(frames=len(frames),first_time_s=frames[0]['time'],last_time_s=frames[-1]['time'],sources=hashes,
        geometry_export_pass=True,browser_checked=False,scope='Recorded poses and input geometry only; export does not advance or qualify physics')
    (output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8');print({k:v for k,v in report.items() if k!='sources'});return data


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args();export(args.source,args.output)
