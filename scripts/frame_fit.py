"""Check the shared frame against held poses on the six existing fine ascents."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import guided_fit as g, fixed_ascent_report as a, replay_entry as replay

READ,ROOT,require = g.READ,g.ROOT,g.require
OUTPUT = 'project/frame-fit.json'
JS = 'scripts/frame_fit.js'
POSES = ('stand','arms-low','hands-in','elbows-high')
LINKS = ('top','bottom','rear','rise','line','belt','wall','floor')


def sources():
    earlier,climb = g.sources(),a.sources()
    require(READ(g.OUTPUT)['sources']==earlier and READ(a.run.OUTPUT)['sources']==climb,'Changed baseline')
    return {**earlier,**climb,**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in [JS,'scripts/frame_fit.py',g.OUTPUT,a.run.OUTPUT,'scripts/replay_entry.py']}}


def expand(rows):
    w = a.run.wide.WIDTH
    return np.array([(x+dx,y,z) for x,y,z in rows for dx in (-w,w)])


def registration(kg):
    # Recover the earlier coordinate transform from public paired landmarks.
    if kg==90:
        (r,s),(q,v) = map(registration,(60,120))
        u,_,vt = np.linalg.svd((r+q)/2)
        return u@vt,(s+v)/2
    starts = [s['tips'] for s in READ(g.a.OUTPUT)['starts'] if s['kg']==kg]
    require(len(starts)==2 and starts[0]==starts[1],'Inconsistent landmarks')
    local = expand(starts[0])
    placed = np.array(READ(g.fit.OUTPUT)['layouts'][str(kg)]['tips'])/1000
    u,_,vt = np.linalg.svd((local-local.mean(0)).T@(placed-placed.mean(0)))
    R = u@np.diag([1,1,np.sign(np.linalg.det(u@vt))])@vt
    shift = (local@R-placed).mean(0)
    np.testing.assert_allclose(local@R-shift,placed,atol=1e-11,rtol=0)
    return R,shift


def project(folder,r,cfg):
    kg,mode,dt = r['kg'],r['mode'],r['dt']
    raw = READ(folder/f"{mode}-{kg}-250.json")['raw']
    require(dt==.00025==raw['dt_s'] and r['passed'] and a.run.prior.DIGEST(raw['frames'])==r['framesHash']
            and a.independent(raw['frames'],raw['samples'])==r['sampled'],'Changed ascent')
    R,shift = registration(kg)
    sides = ('left','right')
    body,geom = cfg['body'],cfg['geometry']
    hinge = np.array(body['lower_com_to_joint_local_m'])
    offset = 1000*(hinge@R-shift)
    if kg!=90:
        np.testing.assert_allclose(offset,READ(g.OUTPUT)['preview'][str(kg)]['offset'],atol=1e-7,rtol=0)
    high = 1000*(np.array([geom[s+'_eye_lower_local_m'] for s in sides])@R-shift)
    tips = 1000*(expand(READ(a.run.entry.mid.source.OUTPUT)['meanTips'])@R-shift)
    ends = np.array(g.a.base.trial.reference(60)['ends'])
    np.testing.assert_array_equal(ends,g.a.base.trial.reference(120)['ends'])
    wall_z = geom['wall_plane_z_m']
    ground = READ(g.SCENE)['ground_contact']['plane_y']['value']
    samples = {s['elapsed_i2_2c_s']:s for s in raw['samples']}
    rows,errors = [],[]
    for f in raw['frames']:
        t,y = f['elapsed_s'],f['body_state_26']
        B,U = g.fit.rotation(f),g.fit.rotation(dict(body_state_26=y[13:]))
        # Drawing vectors multiply this matrix on the left to enter world coordinates.
        world = R.T@B
        waist = shift@world+y[:3]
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
        require(min(depth)>0 and max(depth)<=r['peakDepthMm']+1e-8,'Point depth changed')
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
    return dict(kg=kg,mode=mode,dt=dt,frames=rows,offset=offset.tolist(),high=high.tolist(),
                maxJointMm=max(errors),duplicates=len(raw['frames'])-len(rows))


def prepare(folder):
    with replay.inputs() as folders:
        configs = {m:replay.entry.mid.config(folders[m],m) for m in ('allocated','reference')}
        cases = [project(folder,p['runs'][1],configs[p['mode']]) for p in READ(a.run.OUTPUT)['pairs']]
    require(sorted((c['mode'],c['kg']) for c in cases)==[(m,k) for m in sorted(configs) for k in (60,90,120)],
            'Missing runs')
    route = READ(g.fit.e.OUTPUT)['cases']['60']['rows'][0]
    require(route['id']==24 and route['point']==[155,450,-500],'Different support path')
    return dict(cases=cases,bend=route['point'])


def evaluate(payload,n,workers=4):
    data = json.dumps(payload,allow_nan=False)
    def chunk(i):
        return json.loads(subprocess.check_output(['node',JS,str(n),str(i),str(workers)],
                         cwd=ROOT,input=data,text=True))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        table = {k:v for part in pool.map(chunk,range(workers)) for k,v in part.items()}
    return dict(sorted(table.items()))


def summarize(payload,table):
    profiles = sorted(p['id'] for p in READ('project/rig-profiles.json')['profiles'])
    require(sorted(table)==profiles and len(profiles)==13 and all(len(t)==6 for t in table.values()),
            'Missing drawing or run')
    results = {}
    for j,c in enumerate(payload['cases']):
        target = results.setdefault(str(c['kg']),{}).setdefault(c['mode'],{})
        for i,name in enumerate(('joint','waist')):
            target[name] = {}
            for pose in POSES:
                flags,arm,wall,floor = {},[],[],[]
                crossings = {}
                for profile in profiles:
                    rows = table[profile][j][i]
                    flags[profile] = 0
                    for key in ('legs','torso',pose):
                        row = rows[key]
                        require(len(row['counts'])==8 and all(0<=x<=len(c['frames']) for x in row['counts'])
                                and row['mask']==sum(1<<k for k,x in enumerate(row['counts']) if x)
                                and (row['failed']>0)==bool(row['mask']&223),'Invalid flags')
                        flags[profile] |= row['mask']
                        for k,count in enumerate(row['counts'][:6]):
                            if count:
                                hit = row['witness'][k]
                                require(hit is not None and row['gap'][k]==0,'Missing crossing')
                                crossings.setdefault(LINKS[k],[]).append(dict(profile=profile,group=key,
                                                                              frames=count,**hit))
                        for dest,label in ((wall,'wall'),(floor,'floor')):
                            dest.append(dict(mm=row[label],profile=profile,part=row[label+'Part'],
                                             t=row[label+'Time']))
                    gaps = rows[pose]['gap'][:5]
                    gap = min(gaps)
                    if gap<31:
                        arm.append(dict(mm=gap,profile=profile,link=LINKS[gaps.index(gap)],**rows[pose]['closest']))
                def least(items):
                    v = min(items,key=lambda x:x['mm'])
                    return dict(v,mm=round(v['mm'],5))
                target[name][pose] = dict(arm=least(arm) if arm else dict(mm=31),wall=least(wall),floor=least(floor),
                    direct=sum(bool(x&223) for x in flags.values()),viaBelt=sum(bool(x&253) for x in flags.values()),
                    flags=flags,crossings=crossings)
    return results


def report(folder):
    identity = sources()
    payload = prepare(folder)
    results = {str(n):summarize(payload,evaluate(payload,n)) for n in (32,64)}
    require(identity==sources(),'Changed inputs')
    runs = [dict(kg=c['kg'],mode=c['mode'],dt=c['dt'],observations=len(c['frames']),
                 duplicates=c['duplicates'],offset=c['offset'],maxJointMm=c['maxJointMm']) for c in payload['cases']]
    # Preserve a single limiting state for a triangle-by-triangle public check.
    mm,kg,mode,pose = min((r['arm']['mm'],kg,m,p) for kg,loads in results['64'].items()
                          for m,q in loads.items() for p,r in q['joint'].items())
    require(mm<31,'No unique close approach to inspect')
    arm = results['64'][kg][mode]['joint'][pose]['arm']
    c, = [c for c in payload['cases'] if str(c['kg'])==kg and c['mode']==mode]
    frame, = [v for v in c['frames'] if v['t']==arm['t']]
    closest = dict(kg=kg,mode=mode,pose=pose,frame=frame,offset=c['offset'],high=c['high'],bend=payload['bend'])
    return dict(sources=identity,runs=runs,results=results,closest=closest)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('folder','output'):
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,separators=(',',':'))
        fp.write('\n')
