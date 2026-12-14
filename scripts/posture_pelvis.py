"""Tighten the lower-following pitch bound using correlated rear mass coordinates."""
import argparse
from hashlib import sha256
import json
from math import asin,atan2,ceil,cos,hypot,sin,sqrt
from pathlib import Path
import numpy as np

from scripts import posture_bounds as bounds

pb,m,V = bounds.pb,bounds.m,bounds.V
ROOT = m.ROOT
PLAN = dict(gaps=[0,11],share=m.jobs.PLAN['minimumShare'],radius=bounds.PLAN['midpointRadiusM'],
            intervals=bounds.PLAN['intervals'],angles=['registered','free'],registeredRad=.02)


def hashes():
    return {**bounds.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/posture_pelvis.py','project/posture-bounds.json')}}


def sweep(row,pair,mode,group):
    f = pb.frame(row)
    mid,diff = V.scale(V.add(*pair),.5),V.sub(pair[1],pair[0])
    radius = PLAN['radius']
    share = PLAN['share']
    lo,hi = f.limits
    K = f.law.wall_stiffness_n_per_m
    cap = bounds.wall_bound(f,mid,radius)
    if cap>=f.law.wall_capacity_n/2:
        raise ValueError('Contact cap could bind')
    if mode=='registered':
        # z separation determines force difference exactly. Every feasible
        # pair rotation lies near the horizontal-depth alignment.
        neutral = -atan2(diff[2],diff[1])
        width = PLAN['registeredRad']+asin(2*cap*(1-2*share)/(K*f.span))
        if max(abs(x-neutral) for x in (lo,hi))+PLAN['registeredRad']>=1.57:
            raise ValueError('Ambiguous angle')
        lo,hi = max(lo,neutral-width),min(hi,neutral+width)
    elif mode!='free':
        raise ValueError('Unknown rotation')
    if lo>=hi:
        raise ValueError('Empty window')
    step = (hi-lo)/PLAN['intervals']
    right = np.linspace(lo+step,hi,PLAN['intervals'])
    left = right-step
    # Upper body contains only the person fraction. Its equilibrium angle
    # increases with lower pitch, and its centre has zero depth offset.
    person = f.kg*.45
    g = row['gravity']
    if abs(f.upper*f.weight-g*(group+person))>1e-7 or f.original[2]!=0:
        raise ValueError('Changed frame')
    baseline = V.sub(V.scale(f.joint,f.upper),f.eye)
    arm = V.sub(mid,f.eye)
    terms = []
    for lower,end in zip(left,right,strict=True):
        upper = pb.zero(lambda a:g*person*pb.z(f.original,a)-bounds.spring(f,a-end),-1.2,1.2)
        if (g*person*f.original[1]>=f.jointLaw[0] or
            bounds.spring(f,1.2-max(abs(lo),abs(hi)))<=g*person*f.original[1]):
            raise ValueError('Upper root no longer unique')
        # h bounds the depth gap before compression. Account for the mean
        # compression N/K when bounding the ratio of horizontal to vertical force.
        eps = hypot(*arm[1:])*step+radius
        h = f.end[2]-f.law.wall_plane_z_m+pb.z(arm,lower)+eps
        H = sqrt(f.rest**2-(f.end[0]-f.eye[0])**2-h*h)
        normal = f.weight*h/(H+f.weight/K)
        lever = -pb.y(arm,lower)+eps+(.5-share)*f.span
        if not 0<normal<=cap:
            raise ValueError('Support bound changed')
        terms.append(f.weight*(pb.z(baseline,lower)+hypot(*baseline[1:])*step)
                     +person*g*pb.z(f.original,upper)+normal*max(0,lever))
    return right,np.asarray(terms)


def report():
    before = hashes()
    ref = m.read('project/posture-bounds.json')
    if ref['sources']!=bounds.hashes():
        raise ValueError('Stale bounds')
    profiles = m.profiles()
    middle, = [p for p in profiles if p['id']=='middle']
    group,offsets,_ = pb.controls.old.sweep.loose_boxes(middle['halfSpacingMm'])
    pair, = [r['summary']['row_audit']['local_tips_m'] for r in
             m.read('work/contact-rows-v1/summary.json')['rows'] if r['kg']==90 and r['dt_s']==.0005]
    out = []
    for row in pb.references():
        for mode in PLAN['angles']:
            angles,base = sweep(row,pair,mode,group)
            sy,cz = np.sin(angles),np.cos(angles)
            def maximum(points):
                return (points[:,1,None]*sy+points[:,2,None]*cz).max(axis=0)
            shifted = maximum(offsets)
            for origin in bounds.PLAN['origins']:
                env = ref['ranges'][origin]
                # The cargo depth projection increases with lower angle over
                # each interval, so use its right endpoint for every placement.
                lo,hi = pb.limits()
                if env['yMin']*cos(max(abs(lo),abs(hi)))-abs(env['zMin'])*abs(sin(lo))<=0:
                    raise ValueError('Projection not monotone')
                projected = maximum(np.array([p[origin] for p in profiles])/1000)+shifted
                for gap in PLAN['gaps']:
                    value = base+group*row['gravity']*(projected-gap/1000*cz)
                    ceiling = ceil((float(value.max())+bounds.PLAN['allowanceNm'])*10000)/10000
                    out.append(dict(kg=row['kg'],mode=mode,origin=origin,gapMm=gap,
                        upperAngleRad=float(angles[-1]),momentCeilingNm=ceiling,excluded=ceiling<0))
    if before!=hashes():
        raise ValueError('Sources changed')
    return dict(sources=before,plan=PLAN,rows=out)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh destination')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,allow_nan=False,indent=2),file=stream)
