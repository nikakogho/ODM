"""Recorded launch replay; slack is labelled unresolved, never invented sag."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scripts import n04_model as a,artifact_json


def scene(config,raw):
    if config['receiver']['normal']!=[0.,1.,0.]:raise ValueError('This reduced viewer currently requires the vertical receiver benchmark')
    m,env,initial,ownership=a.build(config['input']);mm=m.mechanical;q0=np.asarray(initial.drive.q)
    doc=a.package.derived(config['input']['package']);side=config['input']['active_side']
    origins={'carrier':q0[:3],'person':q0[mm.size-8:mm.size-5]}
    rotations={'carrier':a.w.rotation(q0[3:6])[0],'person':a.w.rotation(q0[mm.size-5:mm.size-2])[0]}
    boxes=[]
    for part in doc['components']:
        if part['name'].startswith(side+'_') and part['owner'] in ('projectile','variable_rope'):continue
        actor='person' if part['owner']=='person_harness' else 'carrier';R=rotations[actor]
        boxes.append(dict(name=part['name'],actor=actor,group=part['group'],center=(R.T@(np.asarray(part['center_m'])-origins[actor])).tolist(),
            rotation=(R.T@np.asarray(part['rotation'])).tolist(),dimensions=part['dimensions_m']))
    person=config['input']['person'];R=rotations['person']
    boxes.append(dict(name='person',actor='person',group='person',center=(R.T@(np.asarray(person['center_assembly_m'])-origins['person'])).tolist(),rotation=R.T.tolist(),dimensions=person['dimensions_m']))
    frames=[]
    for row in raw:
        q=np.array(row['q']);v=np.array(row['v']);a.w.validate(mm,q,v);_,_,_,points,_=a.w.kinematics(mm,q)
        separation=float(np.sum(np.linalg.norm(np.diff(points,axis=0),axis=1)))
        frames.append(dict(time=row['time'],phase=row['phase'],paid_m=float(q[6]),separation_m=separation,excess_m=max(0.,q[6]-separation),
            cable=points.tolist(),energy_error_J=row['energy_error_J'],loads=row['loads'],
            poses=dict(carrier=dict(center=q[:3].tolist(),rotation=a.w.rotation(q[3:6])[0].tolist()),
                person=dict(center=q[mm.size-8:mm.size-5].tolist(),rotation=a.w.rotation(q[mm.size-5:mm.size-2])[0].tolist())),
            straps=[dict(a=a.e.point(mm,q,spring.a)[0].tolist(),b=a.e.point(mm,q,spring.b)[0].tolist()) for spring in env.springs]))
    if not frames or any(b['time']<=a['time'] for a,b in zip(frames,frames[1:])):raise ValueError('Strict recorded clock')
    return dict(boxes=boxes,frames=frames,receiver=config['receiver'],equipment_kg=ownership['total_mass_kg']-person['mass_kg'],person_kg=person['mass_kg'])


def export(campaign,output):
    if output.exists():raise ValueError('Fresh output required')
    data=dict(schema='n06-replay-v1',cases={},sources={})
    for case in ('hit','miss','partial','weak_receiver','command_loss','interrupted','end_of_line'):
        source=campaign/case;files=[source/(key+'.json') for key in ('config','summary','frames')]
        config,report,raw=[json.loads(p.read_text(encoding='utf-8')) for p in files]
        data['cases'][case]={**scene(config,raw), 'result':{key:report[key] for key in ('numerical_pass','expected_outcome','error','scope','events')}}
        data['sources'].update({str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    template=a.restart.ROOT/'simulation/viewer/n06-launch-template.html'
    for path in (template,Path(__file__)):data['sources'][str(path.resolve())]=hashlib.sha256(path.read_bytes()).hexdigest()
    text=template.read_text(encoding='utf-8')
    if text.count('__N06_DATA__')!=1:raise ValueError('One data slot')
    output.mkdir(parents=True);(output/'replay.json').write_text(artifact_json.dumps(data),encoding='utf-8')
    (output/'replay.html').write_text(text.replace('__N06_DATA__',artifact_json.dumps(data).replace('<','\\u003c')),encoding='utf-8')
    print(dict(cases=list(data['cases']),frames={k:len(v['frames']) for k,v in data['cases'].items()},browser_checked=False),flush=True);return data


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--campaign',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args();export(args.campaign,args.output)
