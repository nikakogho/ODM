"""Check the fixed frame against all nine boxes at the two loaded depth poses."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_depth as depth, nine_levels as levels

b, require, d = depth.b, depth.require, levels.d
OUTPUT = 'project/nine-depth-frame.json'


def sources():
    pin = depth.sources()
    require(b.read(depth.OUTPUT)['sources']==pin,'Changed adjustment study')
    earlier = levels.sources()
    require(earlier==b.read(levels.OUTPUT)['sources'] and
            all(pin[k]==earlier[k] for k in pin.keys() & earlier.keys()),'Different frame sources')
    return {**pin,**earlier,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest() for k in
                               (depth.OUTPUT,levels.OUTPUT,'scripts/nine_depth_frame.py')}}


def frame():
    # Capture the actual segments from the retained frame at construction.
    geometry = depth.load.study.cases.spans
    solve = geometry.geometry
    records = []
    def capture(case,*args):
        route, info = solve(case,*args)
        segments = route['trial']['segments']
        fixed = np.array([span for j in range(2) for span in
            [*segments[5*j:5*j+3],*route['low'][3*j:3*j+3],*route['high'][2*j:2*j+2]]])
        require(case[0]=='short' and case[1].kg==60 and case[4]==155 and
                d.centroid(fixed,case[3])[0]==info['lengthMm'],'Wrong route')
        records.append((fixed,case[3],case[5]))
        return route,info
    with patch.object(geometry,'geometry',capture):
        _, model, _, _ = depth.load.study.transfer(60,'short')
    (fixed, R, boxes), = records
    require(len(fixed)==16 and len(boxes)==9,'Incomplete geometry')
    return model,fixed,R,boxes


def clearance(parts,plane,angles):
    fixed,R,items = parts
    boxes = [(i,centre-[0,0,plane-depth.CONTROL],size) for i,centre,size in items]
    lower,upper = angles
    transform = R.T@d.c.basis(lower)@d.c.basis(upper).T
    distances = [(*levels.box_distance(a,z,c,size),k,i)
                 for k,(a,z) in enumerate(fixed@transform) for i,c,size in boxes]
    gap,t,k,i = min(distances)
    hits = d.c.check(fixed,R,dict(lower=lower,upper=upper),boxes)
    require(bool(hits)==(gap<1e-7),'Box collision checks disagree')
    return dict(minBoxMm=gap,fraction=t,span=k,box=i,
                withinRadius=sum(g[0]<=levels.LIMIT for g in distances))


def report():
    pin = sources()
    control,*parts = frame()
    old, = [x for x in b.read(levels.OUTPUT)['rows'] if x['shape']=='short' and x['kg']==60]
    for ref in old['checks']:
        q = control.balance(ref['level']/100,span=.08)
        gap = clearance(parts,depth.CONTROL,(q['lower'],q['upper']))
        require(all(gap[k]==ref[k] for k in gap),'Changed frame control')
    rows = []
    for r in b.read(depth.OUTPUT)['rows']:
        plane = r['planeMm']
        rows.append(dict(planeMm=plane,entry=r['entry'],
                         start=clearance(parts,plane,r['loadedRad']),
                         full=clearance(parts,plane,r['endRad'])))
    require(sorted(r['planeMm'] for r in rows)==list(depth.PLANES) and pin==sources(),'Changed poses')
    return dict(sources=pin,controls=len(old['checks']),radiusMm=levels.LIMIT,rows=rows,
                motion=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
