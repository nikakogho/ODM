"""Continuous lower bound on the required depth of the upper centre at 30 kg."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import cos, hypot
from pathlib import Path
import subprocess
from unittest.mock import patch
import numpy as np
from scripts import light_balance as light

a, cargo, m = light.a, light.cargo, light.m


def bounds(row):
    cfg = light.ref.config(row['kg'],30)
    with patch.object(m,'configuration',return_value=cfg), \
            patch.dict(cargo.pitch.bounds.PLAN,midpointRadiusM=cargo.RADIUS_M):
        params = cargo.pitch.contact(row)
    f = params[0]
    left,right,t = a.reg.torque(params)
    g,person = row['gravity'], row['upperKg']-24
    if (abs(person-.45*row['kg'])>1e-8 or abs(row['lowerKg']-.55*row['kg']-6)>1e-8 or
            f.weight<=0 or f.kg not in (60,80,120)):
        raise ValueError('Check allocation')
    k,stop,extra = f.jointLaw
    limit = cargo.pitch.bounds.PLAN['upperWindowRad']
    max_lower = max(abs(left[0]),abs(right[-1]))
    q = t/k
    upper = right+q
    if not (max_lower<stop and extra>=0 and limit<1.57 and np.max(abs(q))<stop and
            np.all(left+q>0) and np.all(upper<limit)):
        raise ValueError('Check spring branch')
    # Same torque enclosure and gravity inequality as rear_pitch.necessary,
    # with actual upper person mass, unchanged 24 kg equipment and new lower mass.
    def minimum(profile,highest):
        shift = light.V.sub(profile['hip'],profile['waist'])
        def moment(i,distance):
            return g*(person*f.original[i]+24*(distance+shift[i])/1000)
        height = moment(1,highest)
        reach = max(abs(moment(2,z)) for z in cargo.BOX['z'])
        if not (0<moment(1,-150)<=height<k*cos(max_lower) and
                cargo.pitch.bounds.spring(f,limit-max_lower)>hypot(height,reach)):
            raise ValueError('Check pitch enclosure')
        num = t-height*np.sin(upper)
        depth = (float(np.min(num/np.where(num<0,np.cos(upper),1.)))-moment(2,0))*1000/(24*g)
        return round(depth-.0001,6)
    return minimum

ROOT = light.ROOT
OUTPUT = 'project/shift-study.json'
JS = 'scripts/shift_cover.js'
CUT = -25


def hashes():
    return {**light.hashes(), **{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in
            [light.OUTPUT, JS, 'scripts/shift_study.py','scripts/front_scan.js']}}


def region(items):
    lo = [max(edge-b['centre'][i]+b['mm'][i]/2 for b in items)
          for i,edge in enumerate([-310,-150,-420])]
    hi = [min(edge-b['centre'][i]-b['mm'][i]/2 for b in items)
          for i,edge in enumerate([310,420,350])]
    if not (lo[0]<=0<=hi[0] and lo[2]<CUT and hi[1]==1):
        raise ValueError('Changed drawing')
    return [0,lo[1],lo[2]], [0,hi[1],hi[2]]


def verify(points,boxes,lower,upper):
    # Reconstruct a continuous cover from the selected points, using half
    # the producer's inward tolerance. Split only at actual rectangle edges.
    intervals = []
    for pose,part,index,end,t,i,x,y,z in points:
        b = boxes[i]
        if not (0<=pose<=16 and 0<=t<=1 and
                abs(x-b['centre'][0])<b['mm'][0]/2-.0005):
            raise ValueError('Invalid witness')
        cy,cz = y-b['centre'][1],z-b['centre'][2]
        h,d = b['mm'][1]/2-.0005,b['mm'][2]/2-.0005
        intervals.append((cy-h,cy+h,cz-d,cz+d))
    edges = sorted({lower[1],upper[1]} | {q for r in intervals for q in r[:2] if lower[1]<q<upper[1]})
    for left,right in zip(edges,edges[1:]):
        at = lower[2]
        for lo,hi in sorted((lo,hi) for y0,y1,lo,hi in intervals if y0<=left and y1>=right):
            if lo>at:
                break
            at=max(at,hi)
        if at<upper[2]:
            return False
    return True


def report():
    before = hashes()
    prior = m.read(light.OUTPUT)
    if prior['sources']!=light.hashes():
        raise ValueError('Stale balance comparison')
    items, = [c['items'] for c in m.read(light.packed.layout.OUTPUT)['cases'] if c['name']=='refined']
    lower,upper = region(items)
    limit = [0,lower[1],CUT]
    boxes = {b['index']:b for b in items if b['key'] in ('motor','limiter')}
    names = {p['id']:p for p in m.profiles()}
    front = m.read(light.packed.OUTPUT)['locations']['front']
    centres = [a.reg.comparison.centre(items,j,front) for j in (0,1)]
    records = [s['reference'] for s in m.read(light.ref.OUTPUT)['rows'] if s['gear']==30]
    floors = {r['kg']:bounds(r) for r in records}

    def check(job):
        name,n = job
        spec = dict(id=name,n=n,items=list(boxes.values()),lower=limit,upper=upper)
        result = json.loads(subprocess.check_output(['node',str(ROOT/JS)],input=json.dumps(spec).encode(),
                                                    timeout=300))
        blocked = verify(result['points'],boxes,limit,upper)
        if result['id']!=name or result['n']!=n or blocked!=(result['max']<=CUT):
            raise ValueError('Cover disagreement')
        return dict(profile=name,mesh=n,blocked=blocked,points=result['points'])

    with ThreadPoolExecutor(max_workers=4) as pool:
        proof = list(pool.map(check,[(p,n) for p in names for n in (28,56)]))
    rows=[]
    for name,profile in names.items():
        required = [dict(wearer=w,placedKg=c['placedKg'],
                         minimumShiftMm=round(f(profile,c['heightMm']+upper[1])-c['forwardMm'],6))
                    for w,f in floors.items() for c in centres]
        masks = [r['blocked'] for r in proof if r['profile']==name]
        if min(r['minimumShiftMm'] for r in required)<=CUT or len(masks)!=2:
            raise ValueError('Need a wider geometric check')
        if not all(masks):
            if name!='short' or any(r['count'] for r in prior['geometry'] if r['profile']==name):
                raise ValueError('New survivor needs a geometry and equilibrium check')
            for r in required:
                old, = [x for x in prior['rows'] if x['profile']==name and x['wearer']==r['wearer']
                        and x['gear']==30 and x['placedKg']==r['placedKg']]
                if r['minimumShiftMm']>0 or not old['trials'][4]['solution']:
                    raise ValueError('Zero-shift control missing')
        rows.append(dict(profile=name,excluded=all(masks),limits=required))
    if before!=hashes():
        raise ValueError('Inputs changed')
    return dict(sources=before,lower=lower,upper=upper,cutMm=CUT,rows=rows,proof=proof)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,allow_nan=False,separators=(',',':')),file=stream)
