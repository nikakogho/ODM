"""Finite standing check with the compact reserve moving with the torso."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import cos, hypot, isfinite, prod, sin
from pathlib import Path

from scipy.optimize import brentq

from scripts import nine_elevation as elevation, nine_reserve_moment as prior

ROOT, read, require, fit = prior.ROOT, prior.read, prior.require, prior.fit
OUTPUT = 'project/nine-raised-balance.json'


def sources():
    pin = prior.sources()
    require(read(prior.OUTPUT)['sources']==pin,'Changed original moments')
    for k,v in read(elevation.OUTPUT)['sources'].items():
        require(pin.setdefault(k,v)==v,'Conflicting pin '+k)
    for k in (prior.OUTPUT,elevation.OUTPUT,'scripts/nine_raised_balance.py','desk/divided-boxes.js'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    for k,v in pin.items():
        require(sha256((ROOT/k).read_bytes()).hexdigest()==v,'Changed source '+k)
    return pin


def solve(f,kg,h,plane,reserve,y_m,z_m):
    require(60<=kg<=120 and h>0 and plane>0 and 0<=reserve<=4.1 and
            isfinite(y_m) and isfinite(z_m),'Invalid stance or reserve')
    # Keep the independent frame transfer. Only remove reserve from the
    # original 7.01 kg allocation at the signed projected lower centre.
    total = kg+f.gear
    upper = (1-f.fraction)*kg+f.carried_above
    lower = (kg*f.fraction+7.01-reserve)*f.leg+f.frame_moment
    y = f.y+.28*(upper-f.box_mass)+reserve*y_m
    z = f.z-f.box_mass*plane/1000+reserve*z_m
    result = dict(lowerKg=total-upper-reserve,upperKg=upper+reserve,
                  lowerKgM=lower,yKgM=y,zKgM=z,angleRad=None,heelMm=None,frontMm=None)
    def moment(a):
        return y*sin(a)+z*cos(a)
    def residual(a):
        return f.gravity*moment(a)-f.spring*(a-f.angle)
    lo,hi = f.angle-f.limit,f.angle+f.limit
    result.update(residualLo=residual(lo),residualHi=residual(hi))
    if hypot(y,z)*f.gravity>=f.spring:
        return dict(result,status='ambiguous')
    if residual(lo)<0 or residual(hi)>0:
        return dict(result,status='unbracketed')
    angle = brentq(residual,lo,hi,xtol=1e-14)
    require(abs(residual(angle))<1e-8,'Pitch root error')
    support = 1000*(moment(angle)+lower)/total
    heel,front = support+25*h/640,55*h/640-support
    status = 'heel' if heel<=fit.EPS_MM else 'front' if front<=0 else 'ok'
    result.update(status=status,angleRad=angle,heelMm=heel,frontMm=front)
    return result


def report():
    pin = sources()
    control,study = read(prior.OUTPUT),read(elevation.OUTPUT)
    reserve = control['reserveKg']
    require(study['reserveL']==read(prior.PAIR)['reserveL'],'Changed reserve')
    drawings = {r['shape']:r for r in study['rows'] if
                (r['frame'],r['variant'],r['level'],r['litres'])==
                ('torso','front-compact','chest',study['reserveL'])}
    origins = prior.origins()
    layout = fit.rows.geometry('LBD',10)
    source,_ = fit.rows.stance.templates()
    groups = {p:fit.rows.moved(g,fit.rows.shift(layout,p)) for p,g in source.items()}
    rows = []
    for r in control['rows']:
        shape,pack,kg = r['shape'],r['pack'],r['kg']
        h,plane = r['statureMm'],r['planeMm']
        sample = drawings[shape]
        box = sample['standingBox']
        require(box['axes']==[[1,0,0],[0,1,0],[0,0,1]] and
                abs(prod(2*a*h/640 for a in box['half'])/1e6-study['reserveL'])<1e-9,
                'Changed torso box')
        x,y,z = [v*h/640-o for v,o in zip(box['center'],origins[shape],strict=True)]
        require(x==0 and y>0 and z>0,'Unexpected upper position')
        frames = []
        for f,old in zip(groups[pack],r['frames'],strict=True):
            before = solve(f,kg,h,plane,0,0,0)
            require(before['status']=='ok' and abs(before['heelMm']-old['beforeMm'])<1e-9
                    and f.gear==r['gearKg'],'Lost unshifted control')
            after = solve(f,kg,h,plane,reserve,y/1000,z/1000)
            frames.append(dict(frameKg=old['frameKg'],frameShape=old['frameShape'],
                               beforeMm=old['beforeMm'],**after))
        rows.append(dict(shape=shape,pack=pack,kg=kg,gearKg=r['gearKg'],statureMm=h,
                         planeMm=plane,yMm=y,zMm=z,poseHits=sample['byMesh']['either']['poses'],
                         frames=frames))
    statuses = Counter(f['status'] for r in rows for f in r['frames'])
    require(sum(statuses.values())==162 and pin==sources(),'Incomplete or changed comparison')
    return dict(sources=pin,reserveKg=reserve,residualKg=control['residualKg'],
                reserveL=study['reserveL'],rows=rows,statuses=statuses,
                physicalFit=None,loadedMotion=None,
                scope='Chest-height compact torso control, zero line pull. Only 60, 90 and 120 kg. '
                      'Existing pose crossings remain. No continuous interval inference.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
