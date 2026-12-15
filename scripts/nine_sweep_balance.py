"""Continuous unloaded support check over the torso map's bounding rectangle."""
import argparse
from hashlib import sha256
from itertools import product
import json
from math import cos, hypot, isfinite, sin
from pathlib import Path

from scripts import nine_raised_balance as chest

ROOT, read, require, fit = chest.ROOT, chest.read, chest.require, chest.fit
OUTPUT = 'project/nine-sweep-balance.json'
MAP = 'project/nine-sweep-map.json'


def sources():
    pin = chest.sources()
    require(pin == read(chest.OUTPUT)['sources'],'Changed chest control')
    for k,v in read(MAP)['sources'].items():
        require(pin.setdefault(k,v)==v,'Conflicting source '+k)
    for k in (chest.OUTPUT,MAP,'scripts/nine_sweep_balance.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    for k,v in pin.items():
        require(sha256((ROOT/k).read_bytes()).hexdigest()==v,'Stale source '+k)
    return pin


def certify(f,h,plane,reserve,y_range,z_range):
    """Return the eight witnesses for this fixed frame and drawing.

    Positions are torso-local mm. The two lateral faces project onto
    each other in this sagittal model. No lateral result follows.
    """
    for pair in (y_range,z_range):
        require(len(pair)==2 and all(map(isfinite,pair)) and pair[0]<pair[1],'Invalid range')
    require(h>0 and plane>0 and f.gravity>0 and f.gear>0 and f.limit>0,'Invalid frame')
    K = f.spring/f.gravity
    heel = .025*h/640-fit.EPS_MM/1000
    b = .28*(1-f.fraction)
    require(0<K<=31 and b>=.12 and 0<(f.fraction*f.leg+heel)/K<.005,'Check curvature')
    corners = []
    for kg,y,z in product((60,120),y_range,z_range):
        r = chest.solve(f,kg,h,plane,reserve,y/1000,z/1000)
        total = kg+f.gear
        H = r['lowerKgM']+total*heel
        a = f.angle-H/K
        require(abs(a)<=.5,'Heel boundary outside curvature proof')
        residual = r['yKgM']*sin(a)+r['zKgM']*cos(a)+H
        front_bound = 55*h/640-1000*(r['lowerKgM']+K*f.limit)/total
        norm_slack = K-hypot(r['yKgM'],r['zKgM'])
        passed = (r['status']=='ok' and norm_slack>0 and r['residualLo']>0
                  and r['residualHi']<0 and residual>0 and front_bound>0)
        corners.append(dict(kg=kg,yMm=y,zMm=z,frontBoundMm=front_bound,
                            heelResidualKgM=residual,normSlackKgM=norm_slack,
                            certified=passed,**r))
    return corners


def controls(f,h,plane,reserve,side,raised,i):
    for s,r in zip(side,raised,strict=True):
        kg = r['kg']
        require(kg==s['kg'] and f.gear==r['gearKg']==s['gearKg'],'Changed mass control')
        t = chest.prior.change(f,reserve,s['zMm']/1000)
        require(abs(t.margin(kg,h,plane)-s['frames'][i]['afterMm'])<1e-9,'Lost side control')
        new = chest.solve(f,kg,h,plane,reserve,r['yMm']/1000,r['zMm']/1000)
        require(new['status']=='ok' and all(abs(new[k]-r['frames'][i][k])<1e-9
                for k in ('heelMm','frontMm','angleRad','lowerKg','upperKg')),'Lost chest control')


def compare(raised,side,shape,pack,frames,y_range,z_range):
    def select(data):
        return [r for r in data['rows'] if (r['shape'],r['pack'])==(shape,pack)]
    refs,old = select(raised),select(side)
    require([r['kg'] for r in refs]==[60,90,120] and len(frames)==9,'Missing controls')
    h,plane = refs[0]['statureMm'],refs[0]['planeMm']
    rows = []
    for i,f in enumerate(frames):
        reserve = raised['reserveKg']
        controls(f,h,plane,reserve,old,refs,i)
        label = refs[0]['frames'][i]
        corners = certify(f,h,plane,reserve,y_range,z_range)
        passed = all(c['certified'] for c in corners)
        # The pitch residual's absolute derivative is below 2K.
        # A positive minimum boundary residual therefore lower-bounds
        # the distance from the heel over the entire checked region.
        bound = min(c['heelResidualKgM'] for c in corners)*500/(120+f.gear)
        rows.append(dict(shape=shape,pack=pack,gearKg=f.gear,statureMm=h,planeMm=plane,
                         frameShape=label['frameShape'],frameKg=label['frameKg'],
                         yRangeMm=y_range,zRangeMm=z_range,allClear=passed,
                         heelBoundMm=bound if passed else None,corners=corners))
    return rows


def report():
    pin = sources()
    raised,side,field = read(chest.OUTPUT),read(chest.prior.OUTPUT),read(MAP)
    layout = fit.rows.geometry('LBD',10)
    source,_ = fit.rows.stance.templates()
    groups = {p:fit.rows.moved(g,fit.rows.shift(layout,p)) for p,g in source.items()}
    step = field['stepMm']
    require(abs((6*step)**3/1e6-raised['reserveL'])<1e-9 and field['dims']==[16,12,8]
            and field['offsets']==[-8,-6,0],'Changed field')
    rows = []
    for d in field['rows']:
        shape = d['shape']
        x,y,z = d['originMm']
        refs = [r for r in raised['rows'] if r['shape']==shape]
        require(x==0 and len(refs)==6 and all(abs(y-r['yMm'])<1e-8 and
                abs(z+3*step-r['zMm'])<1e-8 for r in refs),'Changed chest coordinates')
        for pack,frames in groups.items():
            rows.extend(compare(raised,side,shape,pack,frames,[y-6*step,y+6*step],[z,z+8*step]))
    require(len(rows)==54 and len({r['shape'] for r in rows})==3 and pin==sources(),'Changed inputs')
    return dict(sources=pin,reserveKg=raised['reserveKg'],residualKg=raised['residualKg'],
                allClear=all(r['allClear'] for r in rows),wearerKg=[60,120],rows=rows,
                loadedMotion=None,physicalFit=None,
                scope='Sagittal static bounds on a constant mass following the torso. '
                      'The full map includes occupied regions. No lateral or pose clearance claim.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
