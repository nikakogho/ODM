"""Check layout-specific pitch requirements, with an independent bound for the whole rear grid."""
import argparse
from hashlib import sha256
import json
from math import sin,cos,pi
from pathlib import Path
from unittest.mock import patch
import numpy as np
from scripts import rear_cases as cases, rear_pitch as pitch

bound,ROOT = cases.bound,cases.ROOT
OUTPUT = 'project/rear-results.json'
HEIGHTS = (-150,420)
pb,V = pitch.pb,pitch.V


def hashes():
    return {**pitch.hashes(),**cases.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (cases.OUTPUT,'scripts/rear_results.py')}}


def required(floors):
    # The lower envelope of affine functions of height is concave.
    # Its minimum after adding the slope term occurs at an endpoint.
    return min(v['minDepthMm']+bound.SLOPE*y for y,rows in zip(HEIGHTS,floors,strict=True) for v in rows)


def check_state(y,z):
    ref,profile,params,_ = pitch._inputs(tuple(sorted(pitch.hashes().items())))
    frame,mid,radius,_,_,neutral,lo,hi = params
    # Favourable hip convention. Shift the unallocated mass to the extreme
    # corner, keep the lower body centred, check the static equations only.
    cargo = np.array([0,y,z])+np.subtract(profile['hip'],profile['waist'])
    centre = tuple((27*np.array(frame.original)+24*cargo/1000)/51)
    best = None
    with patch.object(pitch.cargo.model,'configuration',pitch.cargo.configuration):
        for i in range(64):
            a = 2*pi*i/64
            m = V.add(mid,(0,radius*cos(a),radius*sin(a)))
            tilt = neutral+.02
            step = (0,frame.span*cos(tilt)/2,-frame.span*sin(tilt)/2)
            trial = dict(ref,tips=[V.sub(m,step),V.add(m,step)])
            f = pb.frame(trial)
            def state(x):
                return pb.state(f,centre,x)
            def fraction(x):
                return state(x)['share']-.100001
            if not lo<tilt<=hi or fraction(lo)>0 or fraction(tilt)<0:
                raise ValueError('Share bracket')
            left = pb.zero(fraction,lo,tilt)
            if state(left)['moment']*state(tilt)['moment']>0:
                continue
            lower = pb.zero(lambda x:state(x)['moment'],left,tilt)
            found = state(lower)
            errors = pb.validate(trial,centre,found)
            if best is None or best['minimumShare']<found['share']:
                best = dict(sample=i,minimumShare=found['share'],residuals=errors,
                            lowerPitch=lower,upperPitch=found['upper'])
    return best


def summarize(row):
    props = []
    for v in row['properties']:
        height = (v['placedKg']*v['centreMm'][1]+v['missingUpperKg']*420)/24
        z = v['bestMm']
        limit = min(t['minDepthMm'] for t in pitch.limits(ymax=height))
        witness = check_state(height,z) if z>=limit else None
        props.append(dict(heightMm=height,bestMm=z,limitMm=limit,shortfallMm=limit-z,witness=witness))
    return dict(margin=row['margin'],slope=row['slope'],drawings=row['motion']['drawings'],
                overlap=row['motion']['overlap'],poses=row['poses']['overlap'],endpoints=props)


def report(folder):
    before = hashes()
    data = cases.maps.layout.read(cases.OUTPUT)
    grid,masks = cases.maps.load(folder)
    if data['sources']!=cases.hashes() or data['masks']!=masks:
        raise ValueError('Stale cases')
    floors = [pitch.limits(ymax=y) for y in HEIGHTS]
    needed = required(floors)
    rows = [summarize(row) for row in data['cases']]
    certificates = []
    for margin in (0,1,2):
        for j in (0,1):
            rec = bound.optimize(grid,margin,j)
            certificates.append(dict(margin=margin,endpoint=j,**rec,shortfallMm=needed-rec['upper']))
    if hashes()!=before:
        raise ValueError('Changed inputs')
    return dict(sources=before,floors=floors,needed=needed,slope=bound.SLOPE,planeMm=bound.PLANE,
                rows=rows,certificates=certificates)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
