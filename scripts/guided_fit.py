"""Replay the four-point trajectories in the body drawings under two waist registrations."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import contact_fit as fit

a,READ,ROOT,require = fit.a,fit.READ,fit.ROOT,fit.require
OUTPUT = 'project/guided-fit.json'
JS = 'scripts/guided_fit.js'
SCENE = 'simulation/scenarios/integration_i2_supported_transition_3d.json'


def sources():
    require(READ(fit.OUTPUT)['sources']==fit.sources(),'Changed pose comparison')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in [JS,'scripts/guided_fit.py',fit.OUTPUT,SCENE,*fit.sources()]}


def project(original,folder,r):
    kg,sign,dt = r['kg'],r['sign'],r['dt']
    raw = READ(folder/f"shared/{kg}-{sign}-{round(dt*1e6)}.json")['raw']
    require(all(a.base.low.DIGEST(raw[k])==r[name] for k,name in
                [('frames','framesHash'),('inputs','inputHash'),('samples','sensorsHash')])
            and r['passed'] and r['continuous'],'Changed virtual climb')
    ref,_ = a.base.trial.prior.reference(original,kg)
    R = fit.rotation(ref)
    origin = np.array(ref['body_state_26'][:3])
    sides = ('left','right')
    centre = np.mean([ref['lines'][s]['eye_m'] for s in sides],axis=0)
    body = raw['inputs']['body']
    hinge = np.array(body['lower_com_to_joint_local_m'])
    offset = 1000*(origin+hinge@R-centre)
    layout = READ(fit.OUTPUT)['layouts'][str(kg)]
    high,tips = np.array(layout['high']),np.array(layout['tips'])
    ends = np.array(a.base.trial.reference(kg)['ends'])
    wall_z = raw['inputs']['geometry']['wall_plane_z_m']
    ground = READ(SCENE)['ground_contact']['plane_y']['value']
    samples = {s['elapsed_i2_2c_s']:s for s in raw['samples']}
    rows,errors = [],[]
    for f in raw['frames']:
        t,y = f['elapsed_s'],f['body_state_26']
        B,U = fit.rotation(f),fit.rotation(dict(body_state_26=y[13:]))
        # Drawing vectors multiply this matrix on the left to enter world coordinates.
        world = R.T@B
        waist = (centre-origin)@world+y[:3]
        local = U@world.T
        top = y[13:16]-np.array(body['joint_to_upper_com_local_m'])@U
        joint = y[:3]+hinge@B
        err = 1000*np.linalg.norm(top-joint)
        errors.append(err)
        require(err<1e-6,'Separated body segments')
        np.testing.assert_allclose(waist+offset@world/1000,joint,atol=1e-9,rtol=0)
        np.testing.assert_allclose(waist+(offset/1000+np.array(body['joint_to_upper_com_local_m'])@local)@world,
                                   y[13:16],atol=1e-9,rtol=0)
        np.testing.assert_allclose(waist+high@world/1000,[f['lines'][s]['eye_m'] for s in sides],
                                   atol=1e-9,rtol=0)
        # A landmark off the joint axis must agree with the upper COM representation as well.
        probe = np.array([.19,.41,.08])
        np.testing.assert_allclose(waist+(offset/1000+probe@local)@world,
                                   y[13:16]+(probe-body['joint_to_upper_com_local_m'])@U,atol=1e-9,rtol=0)
        anchors = (ends-waist)@world.T*1000
        centres = [f['lines'][s]['anchor_m'] for s in sides]
        np.testing.assert_allclose(np.linalg.norm(ends-centres,axis=1),.1,atol=1e-9,rtol=0)
        normal = world[:,2]
        wall = 1000*(wall_z-waist[2])
        depth = tips@normal-wall
        require(min(depth)>0 and max(depth)<=layout['maxDepth']+1e-8,'Point depth changed')
        np.testing.assert_allclose(max(depth),1000*samples[t]['wall_penetration_m'],atol=1e-7,rtol=0)
        contacts = tips-depth[:,None]*normal
        np.testing.assert_allclose(contacts@normal,wall,atol=1e-8,rtol=0)
        if rows and t==rows[-1]['t']:
            require(t==r['endS'] and y==raw['frames'][-2]['body_state_26'],'Repeated state')
            continue
        rows.append(dict(t=t,upper=local.tolist(),floor=1000*(waist[1]-ground),up=world[:,1].tolist(),
                         wall=wall,normal=normal.tolist(),contacts=contacts.tolist(),anchors=anchors.tolist()))
    clock = np.array([v['t'] for v in rows])
    require(clock[0]==0 and clock[-1]==r['endS'] and min(np.diff(clock))>0 and max(np.diff(clock))<=.020001,
            'Missing observation')
    return dict(kg=kg,sign=sign,dt=dt,frames=rows,offset=offset.tolist(),high=high.tolist(),
                maxJointMm=max(errors),duplicates=len(raw['frames'])-len(rows))


def prepare(original,folder):
    cases = [project(original,folder,r) for r in READ(a.OUTPUT)['rows']]
    require(len(cases)==12,'Missing run')
    route = READ(fit.e.OUTPUT)['cases']['60']['rows'][0]
    require(route['id']==24 and route['point']==[155,450,-500],'Different support path')
    return dict(cases=cases,bend=route['point'])


def summarize(payload,table):
    require(len(table)==13 and all(len(rr)==12 for rr in table.values()),'Missing drawings')
    groups = {}
    for index,name in enumerate(('joint','waist')):
        groups[name] = {}
        for kg in (60,120):
            result = {}
            for pose in ['stand','arms-low','hands-in','elbows-high']:
                flags,counts,wall,floor,arms = [],[],[],[],[]
                for profile,items in table.items():
                    mask = 0
                    for j,run in enumerate(payload['cases']):
                        if run['kg']!=kg:
                            continue
                        rows = items[j][index]
                        n = len(run['frames'])
                        combined = 0
                        for key in ('legs','torso',pose):
                            r = rows[key]
                            require(all(0<=x<=n for x in r['counts'])
                                    and r['mask']==sum(1<<i for i,x in enumerate(r['counts']) if x)
                                    and (r['failed']>0)==bool(r['mask']&223),'Incomplete contact flags')
                            combined |= r['mask']
                            for target,label in ((wall,'wall'),(floor,'floor')):
                                target.append(dict(mm=r[label],profile=profile,part=r[label+'Part'],
                                                   sign=run['sign'],dt=run['dt'],t=r[label+'Time']))
                        arms.append(rows[pose]['gap'])
                        counts.append(combined)
                        mask |= combined
                    flags.append(mask)
                require(len(counts)==78,'Missing cases')
                def failures(bits):
                    return dict(profiles=sum(bool(v&bits) for v in flags),cases=sum(bool(v&bits) for v in counts))
                def worst(target):
                    w = min(target,key=lambda v:v['mm'])
                    return dict(w,mm=round(w['mm'],5))
                result[pose] = dict(wall=worst(wall),floor=worst(floor),
                                    gapMm=np.min(arms,axis=0).round(5).tolist(),
                                    flags=dict(zip(table,flags,strict=True)),
                                    direct=failures(223),viaBelt=failures(253),
                                    each=[failures(1<<j) for j in range(8)])
            groups[name][str(kg)] = result
    return groups


def report(original,folder):
    identity = sources()
    payload = prepare(original,folder)
    tables = {}
    for n in (32,64):
        table = json.loads(subprocess.check_output(['node',JS,str(n)],cwd=ROOT,
                           input=json.dumps(payload,allow_nan=False),text=True))
        tables[str(n)] = summarize(payload,table)
    require(sources()==identity,'Changed inputs')
    summary,preview = [],{}
    for c in payload['cases']:
        frames = c['frames']
        info = {k:v for k,v in c.items() if k!='frames'}
        summary.append(dict(info,observations=len(frames),lastS=frames[-1]['t']))
        if c['sign']==1 and c['dt']==.00025:
            sample, = [v for v in frames if v['t']==2.2]
            preview[str(c['kg'])] = dict(**sample,high=c['high'],offset=c['offset'],bend=payload['bend'])
    return dict(sources=identity,runs=summary,preview=preview,results=tables)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['original','folder','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.original,args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
