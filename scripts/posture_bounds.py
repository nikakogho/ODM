"""Bound pitch balance continuously, including motion of both segments and the pair."""
import argparse
from hashlib import sha256
import json
from math import hypot,cos,sin,sqrt,ceil
from pathlib import Path
import numpy as np

from scripts import posture_balance as pb

m,V,b = pb.m,pb.V,pb.b
ROOT = m.ROOT
PLAN = dict(midpointRadiusM=.016,intervals=400,origins=['hip','waist'],gapMm=[0,28],
            followers=['trunk','pelvis'],position='raised',upperWindowRad=1.2,
            allowanceNm=.0001,scope='Symmetric sagittal statics only. No timed runs.')


def hashes():
    return {**pb.hashes(),'scripts/posture_bounds.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def cargo_limits():
    profiles = m.profiles()
    middle, = [p for p in profiles if p['id']=='middle']
    weight,centres,_ = pb.controls.old.sweep.loose_boxes(middle['halfSpacingMm'])
    ranges = {}
    for origin in PLAN['origins']:
        # Differences in half-spacing are lateral. They cannot enter pitch gravity.
        mid = np.array([p[origin] for p in profiles])/1000
        lowest,highest = mid.min(axis=0)+centres.min(axis=0),mid.max(axis=0)+centres.max(axis=0)
        low,high = PLAN['gapMm']
        ranges[origin] = dict(yMin=float(lowest[1]),yMax=float(highest[1]),
                              zMin=float(lowest[2]-high/1000),zMax=float(highest[2]-low/1000))
    return weight,ranges


def wall_bound(f,mid,radius):
    # Both tips touch, so the world midpoint is at least at the wall.
    # A line supplying weight is extended, so its chord exceeds its rest length.
    arm = V.sub(mid,f.eye)
    depth = f.end[2]-f.law.wall_plane_z_m+hypot(*arm[1:])+radius
    vertical = sqrt(f.rest**2-(f.end[0]-f.eye[0])**2-depth**2)
    if min(depth,vertical)<=0:
        raise ValueError('Outside support assumptions')
    return f.weight*depth/vertical


def spring(f,angle):
    k,t,e = f.jointLaw
    return k*angle+e*(angle-max(-t,min(t,angle)))


def ceiling(f,mid,group,cargo,follow,radius,intervals):
    """Upper bound on residual pitch moment. A strictly negative result rules out a root."""
    if follow not in PLAN['followers']:
        raise ValueError('Unknown follower')
    rear = follow=='trunk'
    person = f.kg*.45
    gravity = f.weight/(f.kg+m.read('project/segment-inventory.json')['equipmentKg'])
    if abs(f.upper*f.weight-(person+group)*gravity)>1e-7:
        raise ValueError('Wrong mass split')
    lo,hi = f.limits
    bound = PLAN['upperWindowRad']
    # Most favourable gravity moment for positive and negative pitch separately.
    # The largest z is the least negative coordinate.
    def cargo_moment(angle):
        cy = cargo['yMax'] if angle>=0 else cargo['yMin']
        return gravity*group*(cy*sin(angle)+cargo['zMax']*cos(angle))
    def upper(angle):
        return person*gravity*pb.z(f.original,angle)+(cargo_moment(angle) if rear else 0.)
    height = person*f.original[1]+(group*cargo['yMax'] if rear else 0.)
    depth = group*cargo['zMax'] if rear else 0.
    slope = gravity*hypot(height,depth)
    absolute = gravity*hypot(height,group*cargo['zMin'] if rear else 0.)
    if (not 0<bound<1.57 or abs(f.original[2])>1e-12 or slope>=f.jointLaw[0]
        or spring(f,bound-max(abs(lo),abs(hi)))<=absolute
        or not (0<cargo['yMin']<=cargo['yMax'] and cargo['zMin']<=cargo['zMax']<0)):
        raise ValueError('Upper-envelope assumptions changed')
    # Beyond this window the spring dominates gravity on the principal pitch branch.
    # Inside, the envelope minus the joint torque is strictly decreasing.
    baseline = V.sub(V.scale(f.joint,f.upper),f.eye)
    lever = V.sub(f.eye,mid)
    normal = wall_bound(f,mid,radius)
    span = hi-lo
    step = span/intervals
    largest = -float('inf')
    for index in range(intervals):
        left = lo+index*step
        right = left+step
        u = pb.zero(lambda a:upper(a)-spring(f,a-right),-bound,bound)
        # At a possible root the actual upper gravity moment equals spring(u-l).
        # Bound that term using the upper endpoint for u and lower endpoint for l.
        moment = spring(f,u-left)
        moment += f.weight*(pb.z(baseline,left)+hypot(*baseline[1:])*step)
        if not rear:
            moment += cargo_moment(left)+gravity*group*hypot(cargo['yMax'],cargo['zMin'])*step
        # Relax the share and capacity checks. Give the entire wall force to the
        # lowest conceivable contact, with any pair orientation and both tips active.
        moment += normal*max(0,pb.y(lever,left)+hypot(*lever[1:])*step+radius+f.span/2)
        largest = max(largest,moment)
    return dict(momentCeilingNm=ceil((largest+PLAN['allowanceNm'])*10000)/10000,
                upperSlopeNmRad=round(slope,6),normalCeilingN=round(normal,6))


def report():
    before = hashes()
    rows = pb.references()
    mass,ranges = cargo_limits()
    pair, = [r['summary']['row_audit']['local_tips_m'] for r in
             m.read('work/contact-rows-v1/summary.json')['rows'] if r['kg']==90 and r['dt_s']==.0005]
    mid = V.scale(V.add(*pair),.5)
    controls,cases = [],[]
    middle, = [p for p in m.profiles() if p['id']=='middle']
    for row in rows:
        f = pb.frame(row)
        control = pb.control(row)
        if (control['positionErrorM']>5e-6 or control['shareError']>.0002 or control['pitchErrorRad']>.0002
            or V.norm(V.sub(mid,f.mid))>PLAN['midpointRadiusM'] or abs(f.span-V.norm(V.sub(*pair)))>1e-9):
            raise ValueError('Control or pair mismatch')
        controls.append(control)
        for origin in PLAN['origins']:
            cy,cz = middle[origin][1]/1000,(middle[origin][2]-m.GAP_MM)/1000
            uniform = dict(yMin=cy,yMax=cy,zMin=cz,zMax=cz)
            for follow in PLAN['followers']:
                def evaluate(bounds):
                    return ceiling(f,mid,mass,bounds,follow,PLAN['midpointRadiusM'],PLAN['intervals'])
                cases.append(dict(kg=f.kg,origin=origin,follow=follow,
                                  envelope=evaluate(ranges[origin]),middle=evaluate(uniform)))
    if before!=hashes():
        raise ValueError('Sources changed')
    return dict(sources=before,plan=PLAN,limits=pb.limits(),ranges=ranges,controls=controls,cases=cases)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,allow_nan=False,indent=2),file=stream)
