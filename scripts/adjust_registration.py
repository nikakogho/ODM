"""Short 60 kg necessary condition with depth-only translation in world axes."""
import argparse
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import numpy as np
from scripts import adjust_results as comparison

ROOT,study,pitch = comparison.ROOT,comparison.study,comparison.rear.pitch
OUTPUT = 'project/adjust-registration.json'


def hashes():
    return {**comparison.hashes(),**{s:sha256((ROOT/s).read_bytes()).hexdigest()
            for s in ('scripts/contact_span.py','scripts/adjust_registration.py')}}


def torque(params):
    # Same enclosing pitch cells as rear_pitch.torque_floor. The original
    # registration rotates about the pair centre, then translates in world
    # depth only. Thus displacement never adds to its vertical moment arm.
    f,mid,radius,cap,fraction,neutral,lo,hi = params
    edges = np.linspace(lo,hi,4097)
    left,right = edges[:-1,None],edges[1:,None]
    dz = np.linspace(-radius,radius,129)
    lever = pitch.V.sub(mid,f.eye)
    sn,cs = np.sin(left),np.cos(left)
    variation = hypot(*lever[1:])*(right-left)
    h = f.end[2]-f.law.wall_plane_z_m+lever[1]*sn+lever[2]*cs
    low,high = pitch.force_limits(f,h-variation+dz[:-1],h+variation+dz[1:])
    if not (np.all(low>0) and np.all(high<=cap+1e-7)):
        raise ValueError('Contact range')
    arm = -lever[1]*cs+lever[2]*sn+variation
    diff = np.maximum(0,-f.law.wall_stiffness_n_per_m*f.span/2*np.sin(left-neutral-.02))
    def moment(normal):
        return normal*arm+np.minimum(fraction*normal,diff)*f.span/2
    peak = np.maximum.reduce([moment(low),moment(high),moment(np.clip(diff/fraction,low,high))])
    base = pitch.V.sub(pitch.V.scale(f.joint,f.upper),f.eye)
    gravity = f.weight*(base[1]*sn+base[2]*cs+hypot(*base[1:])*(right-left))
    return edges[:-1],edges[1:],-peak.max(axis=1)-gravity[:,0]-1e-7


def report():
    before = hashes()
    data = study.maps.layout.read(study.OUTPUT)
    if data['sources']!=study.hashes():
        raise ValueError('Stale layout')
    ref,p,params,relaxed = pitch._inputs(tuple(sorted(pitch.hashes().items())))
    constrained = torque(params)
    if np.any(constrained[2]<relaxed[2]-1e-10):
        raise ValueError('Restriction weakened bound')
    items = data['settings'][0]['items']
    rows = []
    for label,location in comparison.assumptions(items).items():
        for j in (0,1):
            v = comparison.centre(items,j,location)
            floors = [pitch.necessary(ref,p,key,params,constrained,-150,v['heightMm'])
                      for key in ('hip','waist')]
            gap = min(r['minDepthMm'] for r in floors)-v['forwardMm']
            rows.append(dict(placement=label,**v,floors=floors,shortfallMm=gap))
    if hashes()!=before:
        raise ValueError('Source change')
    return dict(sources=before,kg=60,profile='short',maxDepthShiftMm=20,verticalShiftMm=0,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
