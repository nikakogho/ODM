"""Test fore-aft adjustment under three assumptions about the remaining upper load."""
import argparse
from hashlib import sha256
import json
from math import cos,pi,sin
from pathlib import Path
from unittest.mock import patch
import numpy as np

from scripts import adjust_layout as study

ROOT,rear = study.ROOT,study.rear
pb,V,cargo = rear.pb,rear.V,rear.pitch.cargo
OUTPUT = 'project/adjust-results.json'


def hashes():
    return {**study.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/adjust_results.py',study.OUTPUT)}}


def assumptions(items):
    front = [b for b in items if b['key'] not in study.search.KEYS]
    weights = [b['kg'][0] for b in front]
    _,y,z = np.average([b['centre'] for b in front],weights=weights,axis=0)
    cap = max(b['centre'][2]+b['mm'][2]/2 for b in front)
    if len(front)!=4 or cap!=263.5 or any(b['kg'][0]!=b['kg'][1] for b in front):
        raise ValueError('Changed front group')
    return dict(edge=[420,cap],front=[float(y),float(z)],centred=[0,0])


def centre(items,j,location):
    placed = round(sum(b['kg'][j] for b in items),8)
    missing = round(24-placed,8)
    if missing<0:
        raise ValueError('Overweight')
    y,z = [(sum(b['kg'][j]*b['centre'][axis] for b in items)+missing*x)/24
           for axis,x in enumerate(location,1)]
    return dict(placedKg=placed,missingKg=missing,heightMm=y,forwardMm=z)


def contact(ref):
    # Use the same setting for every mass placement. Direction 28/64
    # comes from the previously saved equilibrium, without a new search.
    f,mid,radius,_,_,neutral,lo,hi = cargo.pitch.contact(ref)
    angle = 2*pi*28/64
    centre = V.add(mid,(0,radius*cos(angle),radius*sin(angle)))
    tilt = neutral+.02
    step = (0,f.span*cos(tilt)/2,-f.span*sin(tilt)/2)
    trial = dict(ref,tips=[V.sub(centre,step),V.add(centre,step)])
    frame = pb.frame(trial)
    if not lo<tilt<=hi:
        raise ValueError('Changed contact range')
    def share(x):
        _,loads = pb.support(frame,x)
        return min(loads)/sum(loads)-.100001
    left = pb.zero(share,lo,tilt)
    return trial,frame,left,tilt


def balance(test,profile,origin,position):
    trial,frame,left,right = test
    person = .45*trial['kg']
    if abs(person+24-trial['upperKg'])>1e-8:
        raise ValueError('Changed mass split')
    loc = (0,position['heightMm'],position['forwardMm'])
    relative = np.add(loc,V.sub(profile[origin],profile['waist']))
    c = tuple((person*np.asarray(frame.original)+24*relative/1000)/(person+24))
    def residual(x):
        return pb.state(frame,c,x)['moment']
    if residual(left)*residual(right)>0:
        return None
    lower = pb.zero(residual,left,right)
    result = pb.state(frame,c,lower)
    return dict(minimumShare=result['share'],lowerPitch=lower,upperPitch=result['upper'],
                residuals=pb.validate(trial,c,result))


def check(ref,profile,test,position):
    y,z = position['heightMm'],position['forwardMm']
    limits = {}
    for origin in ('waist','hip'):
        box = dict(cargo.BOX,y=[y,y])
        depth = cargo.pitch.necessary(ref,profile,origin,box)['minDepthMm']
        witness = balance(test,profile,origin,position)
        if witness and depth>z:
            raise ValueError('Contradiction')
        limits[origin] = dict(minDepthMm=depth,witness=witness)
    return limits


def scenarios():
    for name in ('close','separate','together'):
        yield name,'short',60
    for p in ('hip-broad','chest-broad'):
        for name in ('separate','together','both',p):
            yield name,p,80
            yield name,p,120


def report():
    before = hashes()
    data = study.maps.layout.read(study.OUTPUT)
    if data['sources']!=study.hashes():
        raise ValueError('Stale replay')
    items = {s['name']:s['items'] for s in data['settings']}
    profiles = {p['id']:p for p in cargo.model.profiles()}
    refs = {r['kg']:r for r in cargo.references()}
    rows = []
    locations = assumptions(items['close'])
    with patch.object(cargo.model,'configuration',cargo.configuration), \
            patch.dict(cargo.pitch.bounds.PLAN,midpointRadiusM=cargo.RADIUS_M):
        tests = {kg:contact(r) for kg,r in refs.items()}
        for name,p,kg in scenarios():
            for label,location in locations.items():
                for j in (0,1):
                    pos = centre(items[name],j,location)
                    origins = check(refs[kg],profiles[p],tests[kg],pos)
                    rows.append(dict(name=name,profile=p,kg=kg,placement=label,**pos,**origins))
            print(name,p,kg,flush=True)
    if hashes()!=before:
        raise ValueError('Changed sources')
    return dict(sources=before,locations=locations,sample=28,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
