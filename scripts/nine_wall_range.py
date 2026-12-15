"""Reach-to-wall envelopes at archived motion samples, without replay."""
import argparse
from hashlib import sha256
import json
from math import sin, cos, acos, atan2, hypot, inf
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_hand_review as hands, nine_profile_link as link

ROOT, read, require = hands.ROOT, hands.read, hands.require
OUTPUT = 'project/nine-wall-range.json'
WORKER = hands.space.WORKER.split('function cap')[0]+r"""
function hull(a){
 a.sort((p,q)=>p[0]-q[0]||p[1]-q[1]);
 function chain(points){
  const r=[];
  for(const p of points){
   while(r.length>=2){
    const u=r.at(-2),v=r.at(-1);
    if((v[0]-u[0])*(p[1]-u[1])>(v[1]-u[1])*(p[0]-u[0]))break;
    r.pop();
   }
   r.push(p);
  }
  return r.slice(0,-1);
 }
 return chain(a).concat(chain(a.reverse()));
}
function run(p,n){
 const mm=p.stature/640,o=m.shape(p,m.standing()).spine.o;
 return poses.map(q=>{
  const g=m.shape(p,q||m.standing()),pts=[];
  if(m.len(m.sub(o,g.spine.o))>1e-9)throw Error('Moving origin');
  for(const v of m.figure(g,n,.5,true).body){
   for(let i=0;i<v.positions.length;i+=3)
    pts.push([(v.positions[i+1]-o[1])*mm,(v.positions[i+2]-o[2])*mm]);
  }
  return hull(pts);
 });
}
process.stdout.write(JSON.stringify(profiles.flatMap(p=>[28,56].map(mesh=>({
 shape:p.id,mesh,hulls:run(p,mesh)
})))));
"""


def rotate(pair,a):
    y,z = pair
    return np.array([y*cos(a)-z*sin(a),y*sin(a)+z*cos(a)])


def candidates(m,delta,height,force,both):
    # Joint-to-COM and each joint-to-sole edge in the flat drawing frame.
    f = m.upperMass*m.gravity/m.weight
    centre = f*rotate(m.upper,m.flat-delta)-(1-f)*rotate(m.lower,m.flat)
    for sole in m.sole:
        y,z = centre-sole
        if height>hypot(y,z)+1e-10:
            continue
        alpha = acos(min(1,height/hypot(y,z)))
        for angle in (-atan2(z,y)+alpha,-atan2(z,y)-alpha):
            if abs(max(rotate(centre-p,angle)[0] for p in m.sole)-height)>1e-9:
                continue
            low,high = sorted(rotate(np.subtract(p,m.lower),angle+m.flat)[1] for p in m.tips)
            # W >= k*sum(depth_i), where k is per row. Positive force
            # requires at least one tip past the plane.
            bound = max(high-force/m.stiffness,(low+high-force/m.stiffness)/2)
            limit = low if both else high if force else inf
            if bound<=limit+1e-9:
                yield angle,bound*1000,limit*1000


def states(m,run):
    kg = run['kg']
    series = link.SERIES[run['shape'],kg]
    folder = f'tall-533/{kg}' if series=='tall' else ('row-motion' if series=='row' else series)
    data = (ROOT/f"tmp/{folder}/revised-{round(1000*run['stepMs'])}.json").read_bytes()
    require(sha256(data).hexdigest()==run['recording'],'Raw mismatch')
    d = json.loads(data)
    body = d['body']
    require((body['lowerCentre'],body['upperCentre'])==([0.,*m.lower],[0.,*m.upper])
            and abs(body['movingKg']-m.weight/m.gravity)<1e-9
            and abs(body['upperKg']-m.upperMass)<1e-9,'Different body')
    trip = d['result']['trip']
    trace = d['ascent']['trace']+[p for p in (trip or {}).get('trace',[]) if p['s']>12]
    require((trip is None)==(run['endS']==22) and len(trace)==(601 if trip else 481),'Coverage')
    require((trip or d['ascent'])['stats']['minWeakShareFree']>0,'Single row in flight')
    f = m.upperMass*m.gravity/m.weight
    angles = d['rotationRad']
    start = (f*rotate(m.upper,m.flat-angles[0])-(1-f)*rotate(m.lower,m.flat))[0]-min(p[0] for p in m.sole)
    out = []
    for p in trace:
        delta = angles[round(p['s']/d['dt'])]
        tick = round(p['s']/d['dt'])
        free = [x for x in d['result']['events'] if round(x['s']/d['dt'])<=tick][-1]['mode']=='free'
        require('mode' not in p or free==(p['mode']=='free'),'Mode disagreement')
        height = start+(p['riseMm']-p['gapMm']+trace[0]['gapMm'])/1000
        feasible = list(candidates(m,delta,height,p['wallN'],free or p.get('weakN',0)>0))
        require(feasible,f"Empty sample {p['s']}")
        out.append((p['s'],free,feasible))
    return out


def models():
    tall = hands.space.tall
    for shape,kg in link.SERIES:
        _,m,_,_ = (tall.prepare(kg) if shape=='tall' else
                   (tall.model.motion if kg==60 else tall.model).prepare('revised'))
        for profile in read(link.OUTPUT)['profiles']:
            for r in profile['runs']:
                if (r['shape'],r['kg'])==(shape,kg):
                    yield r,states(m,r)

def sources():
    pins = {}
    for name in (link.OUTPUT,hands.OUTPUT):
        for path,digest in read(name)['sources'].items():
            require(pins.setdefault(path,digest)==digest,'Conflicting pin '+path)
    for path in (link.OUTPUT,hands.OUTPUT,'scripts/nine_wall_range.py'):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    for path,digest in pins.items():
        require(sha256((ROOT/path).read_bytes()).hexdigest()==digest,'Changed input '+path)
    return pins


def classify(hulls,triples):
    angle,low,high = np.array(triples).T
    normal = np.array([np.sin(angle),np.cos(angle)])
    projected = np.array([(hull@normal).max(axis=0) for hull in hulls])
    return (low-projected).min(axis=1),(high-projected).max(axis=1)


def continuous(hulls,triples):
    # Every point's projected depth is Lipschitz in angle with its own
    # radius as the constant. Cover the entire angle and distance box.
    a,d,D = np.array(triples).T
    grid = np.linspace(a.min(),a.max(),65)
    low,high = classify(hulls,[(v,d.min(),D.max()) for v in grid])
    error = (grid[1]-grid[0])/2*np.array([np.linalg.norm(h,axis=1).max() for h in hulls])
    return low-error,high+error


def groups(bounds,mapping):
    upper,lower = bounds[1],bounds[0]
    past = [k for k,j in mapping.items() if upper[j]<-1e-5]
    clear = [k for k,j in mapping.items() if lower[j]>1e-5]
    return past,clear,[k for k in mapping if k not in past+clear]


def summarize(data,run,t,windows):
    shape,mesh = data['shape'],data['mesh']
    hulls = list(map(np.asarray,data['hulls']))
    ref, = [r for r in read(hands.space.OUTPUT)['standing']
            if (r['shape'],r['kg'],r['mesh'])==(shape,run['kg'],mesh)]
    depth = ref['wallFromJointMm']
    standing = [i for i,h in enumerate(hulls[:51]) if h[:,1].max()>depth]
    require(standing==ref['pastIndices'],'Different standing projection')
    free = [item for _,f,items in t if f for item in items]
    samples = classify(hulls,free)
    box = continuous(hulls,free)
    all_modes = classify(hulls,[item for _,_,items in t for item in items])
    idx = {i:i for i in range(51)}
    past,clear,unknown = groups(samples,idx)
    envelope = groups(box,idx)
    all_states = groups(all_modes,idx)
    require(set(envelope[0])<=set(past) and set(envelope[1])<=set(clear),'Bad envelope')
    angle,low,high = zip(*free)
    prior, = [r for r in read(hands.OUTPUT)['rows'] if (r['shape'],r['mesh'])==(shape,mesh)]
    events = []
    for event in prior['events']:
        i = event['index']
        offsets = sorted(set().union(*event['hitOffsets'].values()))
        mapped = {d:windows[i][d] for d in offsets}
        require(np.array_equal(hulls[i],hulls[mapped[0]]),'Changed clock')
        p,c,u = groups(samples,mapped)
        bp,bc,bu = groups(box,mapped)
        ap,ac,au = groups(all_modes,mapped)
        events.append(dict(index=i,hitOffsets=offsets,pastAllOffsets=p,clearAllOffsets=c,
                           uncertainOffsets=u,boxPastOffsets=bp,boxClearOffsets=bc,boxUnknownOffsets=bu,
                           boxClearGapLowerMm=[box[0][mapped[d]] for d in bc],
                           allModesClearOffsets=ac,allModesPastOffsets=ap,allModesUnknownOffsets=au,
                           standingPastOffsets=[d for d,j in mapped.items() if hulls[j][:,1].max()>depth],
                           bestBoxGapBoundMm=max(box[1][j] for j in mapped.values()),
                           centralBestBoxGapBoundMm=box[1][i]))
    return dict(shape=shape,kg=run['kg'],mesh=mesh,stepMs=run['stepMs'],rawHash=run['recording'],
                endS=run['endS'],stop='No unique final equilibrium' if run['endS']==22 else None,
                samples=len(t),lastSampleS=t[-1][0],freeSamples=sum(f for _,f,_ in t),
                freePitchRad=[min(angle),max(angle)],freeWallMm=[min(low),max(high)],
                standingPastIndices=standing,pastAllIndices=past,clearAllIndices=clear,
                uncertainIndices=unknown,boxPastIndices=envelope[0],boxClearIndices=envelope[1],
                boxUnknownIndices=envelope[2],allModesPastIndices=all_states[0],
                allModesClearIndices=all_states[1],allModesUnknownIndices=all_states[2],events=events)


def report():
    pin = sources()
    poses,_,windows = hands.frames()
    profiles = [p for p in read(link.PROFILES)['profiles'] if p['id'] in ('short','tall')]
    data = json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,text=True,
                     input=json.dumps(dict(profiles=profiles,poses=poses)),timeout=60))
    rows = [summarize(d,r,t,windows) for r,t in models() for d in data if d['shape']==r['shape']]
    require(len(rows)==16 and pin==sources(),'Missing rows or changed inputs')
    return dict(sources=pin,rows=rows,middle=None,continuousTime=None,physicalFit=None,
                loadedFit=None,synchronized=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    path = parser.parse_args().output
    result = report()
    with path.open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write('\n')
