"""Transfer one recorded arm reconstruction to archived static, virtual holds."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.spatial.transform import Rotation

from scripts import nine_levels as levels, nine_flex_hold as flex

ROOT,read,require = flex.ROOT,flex.read,flex.require
OUTPUT = 'project/nine-span-transfer.json'


def sources():
    keys = ['project/nine-'+k+'.json' for k in ('radii','both','levels','spans-replay','frame-store','flex-hold')]
    keys += ['project/rig-profiles.json','desk/rig-model.js','desk/hand.js']
    keys += ['scripts/'+s for s in ('nine_span_transfer.py','nine_span_transfer.js','nine_twist_hold.py',
             'nine_targets.js','nine_lower.js','nine_radii.js','nine_ends.js','nine_grip_cases.js',
             'nine_detour.py','nine_elbow.js','guided_fit.js','arm_gaps.js','pull_occupancy.js')]
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in keys}


def registration(frame,f,case):
    q = np.asarray(case['q'])
    rotate = flex.rigid.rotation(q[3:6])
    lower = rotate@flex.rx(f['lowerRad'])
    upper = lower@Rotation.from_rotvec(case['jointVectorRad']).as_matrix()
    delta = np.array(f['joint'])@rotate.T+q[:3]
    world = np.asarray(frame['rotation']).T@lower.T
    seg = np.asarray(frame['segmentsMm'])
    position = (seg@world)/1000+delta
    tips = position[[5,13,7,15],1]
    eyes = position[[2,10],1]
    anchors = np.asarray(f['anchors'])
    depth = tips[:,2]-f['wallZ']
    errors = {}
    for label,pts,target in [('tips',tips,f['tips']),('eyes',eyes,f['eyes'])]:
        errors[label] = float(np.max(abs(pts-(np.asarray(target)@rotate.T+q[:3]))))*1000
    require(max(errors.values())<1e-7 and case['ok'],'Changed support registration')
    np.testing.assert_allclose(depth,case['contactDepthM'],atol=1e-10,rtol=0)
    np.testing.assert_allclose(np.linalg.norm(eyes-anchors,axis=1),case['lengthsM'],atol=1e-10,rtol=0)
    moment = np.array([case['momentKgMm']*.001/f['upperMass'],0,0])
    local = flex.rx(-f['lowerRad']-f['jointDeltaRad'])@f['upperArm']+moment
    np.testing.assert_allclose(upper@local,case['updatedUpperArmM'],atol=1e-10,rtol=0)
    projected = tips.copy()
    projected[:,2] = f['wallZ']
    return dict(upper=(upper.T@world.T).tolist(),normal=world[:,2].tolist(),up=world[:,1].tolist(),
                anchors=((anchors-delta)@world.T*1000).tolist(),wall=(f['wallZ']-delta[2])*1000,
                floor=(f['originM'][1]+delta[1])*1000,lateralMm=1000*delta[0],
                contacts=((projected-delta)@world.T*1000).tolist()),errors


def route(frame,f):
    # The alternative 2D convention moves the tip to the wall and rebuilds
    # the branch. Keep that diagnostic separate from all rigid centre lines.
    seg = np.asarray(frame['segmentsMm'])
    trial,via,low,high = [],[],[],[]
    for j in (0,1):
        a,b,c,d,e,l,h,t = seg[j*8:j*8+8]
        trial.extend((a,b,c,[c[1],l[1]],[c[1],t[1]]))
        via.append(l[0])
        low.extend((d,e,l))
        high.extend((h,t))
    for j in (0,1):
        wall,tip = np.array(f['contacts'])[[j,j+2]]
        origin = .1*via[j]+.9*wall
        h,t = high[2*j:2*j+2]
        bend = .6*origin+.4*tip+(h[1]-.6*h[0]-.4*t[1])
        low.append([via[j],wall])
        high.extend(([origin,bend],[bend,tip]))
    return dict(trial=dict(f=f,segments=np.asarray(trial).tolist(),via=np.asarray(via).tolist(),branch=1.9),
                low=np.asarray(low).tolist(),high=np.asarray(high).tolist())


def originals(frame):
    d = levels.d
    _,base,_,R,_,_ = next(v for v in d.prepare() if (v[0],v[1].kg)==('short',60))
    ref = read('project/nine-spans-replay.json')['reports']['sameJunction']
    geo, = [r['geometry'] for r in ref['results'] if (r['shape'],r['kg'])==('short',60)]
    np.testing.assert_allclose(R,frame['rotation'],atol=1e-11,rtol=0)
    fixed = np.asarray(frame['segmentsMm'])
    length,centre = d.centroid(fixed,R)
    require(abs(length-geo['lengthMm'])<1e-8,'Changed historical frame')
    m,delta = d.distribute(base,centre,0.,geo['frameKg'])
    ends = np.array(d.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'])
    for share in (.25,1.):
        q = m.balance(share,span=.08)
        f,_ = d.observe(base,m,delta,R,fixed[[0,1,2,5,7,8,9,10,13,15]],ends,q,int(share*200))
        yield route(frame,dict(f,lateralMm=0.))


def controls(rows,radius):
    def historical(cases):
        return [e for r in cases if (r['shape'],r['kg'])==('short',60)
                for g in r['results'] if g['label']=='second'
                for e in g['events'] if e['index']==3708 and e['mode']==2]
    def compare(current,expected):
        require([(h['i'],h['part']) for h in current]==[(h['i'],h['part']) for h in expected],
                'Different historical span')
        np.testing.assert_allclose([h['gap'] for h in current],[h['gap'] for h in expected],
                                   atol=1e-7,rtol=0)
    for s in radius['studies']:
        if s['mesh'] in (64,128):
            e, = historical(s['rows'])
            compare(rows[0][str(s['mesh'])][2]['torso']['hits'],[h for h in e['hits'] if h['gap']<=10])
    ref, = historical(read('project/nine-both.json')['rows'])
    compare(rows[1]['64'][2]['held']['hits'],ref['hits'])
    require(rows[1]['64'][2]['held']['wallGapMm']>0,'Different full support control')


def report(folder):
    pin = sources()
    data = (folder/'short-60.json').read_bytes()
    digest = sha256(data).hexdigest()
    require(digest==read(folder/'identity.json')['files']['short-60.json'],'Changed input')
    payload = json.loads(data)
    require((payload['id'],payload['kg'],payload['radius'])==('short',60,5.5),'Changed case')
    row, = [r for g in payload['groups'] if g['label']=='second' for r in g['rows'] if r['index']==3708]
    frame, = [f for f in read('project/nine-frame-store.json')['frames'] if (f['shape'],f['kg'])==('short',60)]
    routes = list(originals(frame))
    rows = [dict(case='quarter'),dict(case='full')]
    for hold in read(flex.OUTPUT)['rows']:
        if (hold['shape'],hold['kg'])!=('short',60):
            continue
        for case in hold['cases']:
            f,errors = registration(frame,hold['frozen'],case)
            routes.append(route(frame,f))
            rows.append(dict(case='hold',dt=hold['dt'],momentKgMm=case['momentKgMm'],errorMm=errors))
    require(len(routes)==8,'Unexpected number of cases')
    anchors = []
    for case,r in zip(rows,routes,strict=True):
        f = r['trial']['f']
        world = np.column_stack((np.cross(f['up'],f['normal']),f['up'],f['normal']))
        joint = [f['lateralMm'],f['floor'],-f['wall']]
        anchors.append(np.asarray(f['anchors'])@world+joint)
        case['anchorErrorMm'] = float(np.max(abs(anchors[-1]-anchors[0])))
        require(case['anchorErrorMm']<1e-7,'Changed world coordinates')
        case['jointHeightMm'] = f['floor']
    results = json.loads(subprocess.check_output(['node','scripts/nine_span_transfer.js'],cwd=ROOT,
                         input=json.dumps(dict(row=row,routes=routes),allow_nan=False).encode(),timeout=120))
    for n,meshes in results.items():
        for case,values in zip(rows,meshes,strict=True):
            case[n] = values
    radius = read('project/nine-radii.json')
    controls(rows,radius)
    require(pin==sources(),'Changed pins')
    return dict(sources=pin,inputHash=digest,clip='01_04',frame=3708,kg=60,shape='short',modes=radius['modes'],
                radiusMm=10,lineRadiusMm=5.5,links=radius['links'],rows=rows,
                physicalFit=None,loadedMotion=None,gripKnown=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write('\n')
