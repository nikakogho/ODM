"""Map the split contacts into the original pelvic drawing and check contact compatibility."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import wide_contact as a, end_routes as e

ROOT,READ,require = a.ROOT,a.READ,a.require
OUTPUT = 'project/contact-fit.json'
JS = 'scripts/contact_fit.js'


def sources():
    for module in (a,e):
        require(READ(module.OUTPUT)['sources']==module.sources(),'Changed reference')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in [a.OUTPUT,e.OUTPUT,JS,'scripts/contact_fit.py',*e.previous.replay.sources(),
                      'scripts/pull_occupancy.js','scripts/waist_route.js','scripts/arm_gaps.js',
                      'project/rig-profiles.json','project/rig-poses.json','desk/rig-model.js',
                      'scripts/reach_paths.py','scripts/reach_paths.js','scripts/line_clearance.py',
                      'scripts/shoulder_travel.js','scripts/torso_routes.js','desk/hand.js']}


def rotation(f):
    q = a.V.quat_normalize(f['body_state_26'][3:7])
    return np.array([a.V.rotate(q,u) for u in np.eye(3)])


def demands(sequence,span,window=121):
    """A lower bound for every full window, independent of the wall placement."""
    n = np.array(sequence)
    require(n.ndim==2 and n.shape[1]==3 and len(n)>=window,'Invalid sequence')
    np.testing.assert_allclose(np.linalg.norm(n,axis=1),1.,rtol=0,atol=1e-8)
    smallest = np.ones(len(n)-window+1)
    for lag in range(1,window):
        cos = np.abs((n[lag:]*n[:-lag]).sum(axis=1))
        values = np.lib.stride_tricks.sliding_window_view(cos,window-lag)
        smallest = np.minimum(smallest,values.min(axis=1))
    return span*np.sqrt(np.maximum(0,(1-smallest)/2))


def mobility(payload,kg):
    records,_ = e.previous.replay.w.line.recordings()
    d = payload['layouts'][kg]
    points = np.array(d['tips'])
    x,y = points[1]-points[0],points[2]-points[0]
    np.testing.assert_allclose(points[3],points[0]+x+y,atol=1e-8,rtol=0)
    require(abs(x@y)<1e-6,'Nonorthogonal frame')
    span = min(np.linalg.norm(x),np.linalg.norm(y))
    z = np.cross(x,y)
    z /= np.linalg.norm(z)
    results = {}
    for clip,(waist,_,_) in records.items():
        ids = np.array([i for name,i in payload['times'] if name==clip])
        chunks = np.split(ids,np.flatnonzero(np.diff(ids)!=1)+1)
        groups = []
        for seq in chunks:
            if len(seq)<121:
                continue
            basis = e.previous.replay.w.reach.registration(waist[seq])
            axes = basis@z
            groups.append(axes)
        def summarize(smooth):
            values = []
            for axes in groups:
                if smooth:
                    axes = np.lib.stride_tricks.sliding_window_view(axes,7,axis=0).mean(axis=2)
                    axes /= np.linalg.norm(axes,axis=1)[:,None]
                if len(axes)>=121:
                    values.extend(demands(axes,span))
            require(len(values)>0,'No contiguous windows')
            v = np.array(values)
            return dict(windows=len(values),belowObserved=int(np.sum(v<=d['maxDepth'])),
                        lowerBoundMm=np.percentile(v,[0,50,100]).round(4).tolist(),
                        belowMm={str(t):int(np.sum(v<=t)) for t in (10,25,50,100)})
        results[clip] = dict(raw=summarize(False),smoothed=summarize(True))
    return results


def project(original,folder,kg):
    ref,_ = a.base.trial.prior.reference(original,kg)
    record = READ(a.OUTPUT)
    v, = [x for x in record['starts'] if x['kg']==kg and x['dt']==.00025]
    width = record['plan']['halfWidthM']
    tips = np.array([np.add(tip,[d,0,0]) for tip in v['tips'] for d in (-width,width)])
    centre = np.mean([ref['lines'][s]['eye_m'] for s in ('left','right')],axis=0)
    origin = ref['body_state_26'][:3]
    R = rotation(ref)
    def local(x):
        return 1000*(np.asarray(x)@R+origin-centre)
    pos = local(tips)
    deepest = 0.
    controls = []
    z_axis = np.cross(tips[1]-tips[0],tips[2]-tips[0])
    z_axis /= np.linalg.norm(z_axis)
    span = 1000*min(np.linalg.norm(tips[i]-tips[0]) for i in (1,2))
    first = None
    for r in record['rows']:
        if r['kg']!=kg:
            continue
        raw = READ(folder/f"shared/{kg}-{r['sign']}-{round(r['dt']*1e6)}.json")['raw']
        require(a.base.low.DIGEST(raw['frames'])==r['framesHash']
                and a.base.low.DIGEST(raw['inputs'])==r['inputHash']
                and r['passed'] and r['continuous'],'Different motion')
        geometry = raw['inputs']['geometry']
        z = geometry['wall_plane_z_m']
        axes = []
        for f in raw['frames']:
            B = rotation(f)
            if abs(f['elapsed_s']-.02*len(axes))<1e-9:
                axes.append(z_axis@B)
            p = np.asarray(f['body_state_26'][:3])
            depth = 1000*((tips@B)[:,2]+p[2]-z)
            require(min(depth)>0,'Unexpected separation')
            deepest = max(deepest,float(max(depth)))
            wall = 1000*(z-((centre-origin)@R.T@B+p)[2])
            normal = (R.T@B)[:,2]
            np.testing.assert_allclose(pos@normal-wall,depth,atol=1e-8,rtol=0)
            if f['elapsed_s']==0:
                frame = dict(wall=float(wall),normal=normal.tolist(),depth=depth.tolist())
                require(first is None or first==frame,'Different starting frame')
                first = frame
        require(len(axes)==int(np.floor(r['endS']*50+1e-8))+1,'Unexpected frame clock')
        bound = demands(axes,span,51)
        require(bound.max()<=deepest,'Run rejected by necessary condition')
        controls.append(dict(kg=kg,sign=r['sign'],dt=r['dt'],windows=len(bound),maxBoundMm=float(bound.max())))
    require(len(controls)==6,'Missing motion runs')
    high = local([geometry[k+'_eye_lower_local_m'] for k in ['left','right']])
    right = READ(e.previous.OUTPUT)['cases']['450'][str(kg)]['right']
    np.testing.assert_allclose(high,[[-right[0],*right[1:]],right],atol=1e-7,rtol=0)
    return dict(**first,controls=controls,high=high.tolist(),tips=pos.tolist(),maxDepth=deepest,
                oldWall=float(1000*(z-centre[2])))


def prepare(original,raised,folder):
    rows,times,standing = e.previous.replay.samples(original,raised)
    require(len(times)==len(rows)==7768 and len(set(times))==7768,'Incomplete pose replay')
    layouts = {}
    for kg,old in standing.items():
        layout = layouts[kg] = project(original,folder,int(kg))
        require(abs(old['wall']-layout['oldWall'])<1e-7,'Different reference wall')
        delta = layout['wall']-layout['oldWall']
        for row in rows:
            if kg not in row['cases']:
                continue
            c = row['cases'][kg]
            n = np.array(c['normal'])
            require(abs(np.linalg.norm(n)-1)<1e-9,'Bad normal')
            c['wall'] += delta
            depth = np.array(layout['tips'])@n-c['wall']
            c.update(overlap=bool(min(depth)>0),bounded=bool(min(depth)>0 and max(depth)<=layout['maxDepth']),
                     movable=bool(np.ptp(depth)<layout['maxDepth']))
    return dict(rows=rows,times=times,layouts=layouts)

def summarize(payload,data):
    require(len(data)==13,'Missing body shapes')
    results = {}
    for j,kg in enumerate(('60','120')):
        layout = payload['layouts'][kg]
        matrix = np.array([v['rows'] for v in data.values()])[:,:,j,:]
        require(matrix.shape==(13,7768,7),'Unexpected grid')
        arms,body,fixed,registered = matrix[:,:,:4].transpose(2,0,1)
        variants = matrix[:,:,4:]
        require(np.array_equal(arms,np.bitwise_or.reduce(variants,axis=2)),'Lost shoulder check')
        still = np.array([v['standing'] for v in data.values()])[:,j,:]
        require(np.all(still[:,:3]==[0,0,1]),'Invalid standing control')
        cases = [r['cases'][kg] for r in payload['rows'] if kg in r['cases']]
        spread = np.ptp(np.array([c['normal'] for c in cases])@np.array(layout['tips']).T,axis=1)
        require(len(cases)*13==READ(e.OUTPUT)['cases'][kg]['registered'],'Different wall subset')
        def count(mask):
            return int(np.count_nonzero(mask))
        def crossings(bits):
            hits = ((arms|body)&bits)!=0
            all_three = ((variants&bits)!=0).all(2)
            filtered = hits&fixed.astype(bool)
            return dict(anyPose=count(hits),arms=count(arms&bits),body=count(body&bits),
                        fixed=count(filtered),fixedAllModels=count(all_three&fixed.astype(bool)),
                        fixedFrames=count(filtered.any(0)),fixedProfiles=count(filtered.any(1)))
        alignment = dict(available=len(cases),missing=len(payload['rows'])-len(cases),
                         bodyClear=count(registered),allPositive=sum(c['overlap'] for c in cases),
                         withinRange=sum(c['bounded'] for c in cases),translationOnly=sum(c['movable'] for c in cases),
                         spreadMm=np.percentile(spread,[0,50,100]).round(4).tolist(),
                         belowMm={str(v):count(spread<v) for v in (10,25,50,100)})
        posed = np.array([v['poses'] for v in data.values()])[:,:,j,:]
        require(posed.shape==(13,16,5),'Missing synthetic poses')
        stills = {p['id']:dict(clear=count(r[:,2]),upper=count(r[:,2]&((r[:,0]&4)>0)),
                               lower=count(r[:,2]&((r[:,0]&8)>0)),belt=count(r[:,2]&((r[:,0]&32)>0)))
                  for p,r in zip(READ('project/rig-poses.json')['poses'],posed.transpose(1,0,2),strict=True)}
        results[kg] = dict(stills=stills,standing=count(still[:,2]),scenes=int(arms.size),fixedClear=count(fixed),
                           alignment=alignment,tests={key:crossings(bits) for key,bits in
                           [('lower',1),('upper',2),('topLink',4),('bottomLink',8),('column',16),
                            ('beltLink',32),('bothLinks',12),('topColumn',20),('bottomColumn',24)]})
    return results


def report(original,raised,folder):
    identity = sources()
    payload = prepare(original,raised,folder)
    tables = {}
    for n in (32,64):
        d = json.loads(subprocess.check_output(['node',JS,str(n)],cwd=ROOT,
                       input=json.dumps(payload,allow_nan=False),text=True))
        tables[str(n)] = summarize(payload,d)
    require(identity==sources(),'Inputs changed')
    return dict(sources=identity,layouts=payload['layouts'],cases=tables,
                motion={kg:mobility(payload,kg) for kg in payload['layouts']})


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('original','raised','folder','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    result = report(args.original,args.raised,args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
