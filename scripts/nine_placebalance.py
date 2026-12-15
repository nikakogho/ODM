"""Pair each inert placement with continuous static balance and sampled overlaps."""
import argparse
from hashlib import sha256
import json
from math import cos, hypot, isfinite, sin
from pathlib import Path

import numpy as np

from scripts import nine_reserve_moment as prior

ROOT, read, require, fit = prior.ROOT, prior.read, prior.require, prior.fit
OUTPUT = 'project/nine-placebalance.json'
PLACEMENT = 'project/nine-place.json'
SHAPES = ('short','middle','tall')
VARIANTS = ('sides','front-compact','front-wide','rear-compact','rear-wide')
SAMPLES = (60,90,120)


def sources():
    pins = prior.sources()
    require(pins == read(prior.OUTPUT)['sources'],'Changed side control')
    for k,v in read(PLACEMENT)['sources'].items():
        require(pins.setdefault(k,v)==v,'Conflicting input '+k)
    for k in (PLACEMENT,prior.OUTPUT,'scripts/nine_placebalance.py'):
        pins[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    for k,v in pins.items():
        require(sha256((ROOT/k).read_bytes()).hexdigest()==v,'Stale input '+k)
    return pins


def bounds(f,stature,plane):
    """First passing tenth-kg tick through 120, including positive lower moments.

    Same heel concavity test as nine_donning.bounds. The pitch root lies
    below zero. The upper moment is negative, so it suffices to show the
    affine lower moment alone stays behind the front support limit.
    """
    require(stature>0 and plane>0 and f.gravity>0 and f.gear>0 and 0<f.angle<f.limit,
            'Invalid stance')
    K = f.spring/f.gravity
    heel = .025*stature/640 - fit.EPS_MM/1000
    front = .055*stature/640
    b = .28*(1-f.fraction)
    require(0<K<=31 and b>=.12 and 0<(f.fraction*f.leg+heel)/K<.005,
            'Check heel concavity')
    z = f.z-f.box_mass*plane/1000
    require(z+K*f.angle<0,'Check pitch sign')
    for m in (60,120):
        y = f.y+.28*((1-f.fraction)*m+f.carried_above-f.box_mass)
        bottom = (f.fraction*m+7.01)*f.leg+f.frame_moment
        require(bottom<(m+f.gear)*front,'Check front support')
        boundary = f.angle-(bottom+(m+f.gear)*heel)/K
        require(hypot(y,z)<K and abs(boundary)<=.5,'Check pitch interval')
        for sign in (-1,1):
            a = f.angle+sign*f.limit
            require(sign*(y*sin(a)+z*cos(a))-K*f.limit<0,'No pitch bracket')

    def passes(tick):
        margin = f.margin(tick/10,stature,plane)
        require(isfinite(margin),'Missing heel margin')
        return margin>fit.EPS_MM

    lo,hi = 600,1200
    if not passes(hi):
        return None
    if passes(lo):
        return lo/10
    while hi-lo>1:
        mid = (lo+hi)//2
        if passes(mid):
            hi = mid
        else:
            lo = mid
    return hi/10


def compare(d,group,old,origins,rotations,reserve):
    variant,shape,plane = d['variant'],d['shape'],d['planeMm']
    h = old[shape,'nominal',60]['statureMm']
    require(len(d['centresMm'])==(2 if variant=='sides' else 1),'Changed box count')
    arm = np.mean(d['centresMm'],axis=0)-origins[shape]
    np.testing.assert_allclose(arm[:2],[0,5*h/640],atol=1e-9,rtol=0)
    cases = {}
    for p,frames in group.items():
        matched = [old[shape,p,w] for w in SAMPLES]
        require(all(o['planeMm']==plane and o['statureMm']==h for o in matched),'Changed stance')
        values = []
        for i,f in enumerate(frames):
            ref = [o['frames'][i] for o in matched]
            k,s = ref[0]['frameKg'],ref[0]['frameShape']
            _,y,z = rotations[k] @ arm
            z_mm = float(y*sin(f.angle)+z*cos(f.angle))
            require(abs(z_mm-arm[2])<1e-9,'Changed fore-aft coordinates')
            moved = prior.change(f,reserve,z_mm/1000)
            margins = [moved.margin(w,h,plane) for w in SAMPLES]
            for a,w,m,o in zip(ref,SAMPLES,margins,matched,strict=True):
                require(f.gear==o['gearKg'] and abs(a['beforeMm']-f.margin(w,h,plane))<1e-9,
                        'Lost original comparison')
                if variant=='sides':
                    require(abs(m-a['afterMm'])<1e-9,'Lost side comparison')
            tick = bounds(moved,h,plane)
            if variant=='sides':
                require(tick==fit.bounds(moved,h,plane),'Changed threshold')
            values.append(dict(frameKg=k,frameShape=s,deltaKgM=moved.frame_moment-f.frame_moment,
                               minimumKg=tick,marginMm=margins))
        require(len(values)==9,'Missing frame')
        cases[p] = dict(gearKg=matched[0]['gearKg'],frames=values,
                        minimumKg=fit.joint([v['minimumKg'] for v in values]))
    minimum = fit.joint([v['minimumKg'] for v in cases.values()])
    hits = d['byMesh']['either']
    require(hits['old']+hits['right']==hits['poses'],'Changed pose groups')
    clear = hits['poses']==0
    return dict(variant=variant,shape=shape,planeMm=plane,zMm=float(arm[2]),cases=cases,
                oldHits=hits['old'],rightHits=hits['right'],poseClear=clear,minimumKg=minimum,
                standingClear=minimum==60,combinedClear=clear and minimum==60)


def report():
    pin = sources()
    base,placements = read(prior.OUTPUT),read(PLACEMENT)
    require(placements['reserveL']==read(prior.PAIR)['reserveL'] and placements['poses']==51,
            'Changed volume or poses')
    old = {(r['shape'],r['pack'],r['kg']):r for r in base['rows']}
    sample = {(r['shape'],r['variant']):r for r in placements['rows']}
    require(len(sample)==len(placements['rows'])==len(SHAPES)*len(VARIANTS),'Incomplete grid')
    layout = fit.rows.geometry('LBD',10)
    source,_ = fit.rows.stance.templates()
    group = {p:fit.rows.moved(frames,fit.rows.shift(layout,p)) for p,frames in source.items()}
    origins = prior.origins()
    rotations = {k:prior.frame_fit.registration(k)[0] for k in SAMPLES}
    rows,summary = [],{}
    for v in VARIANTS:
        records = [compare(sample[s,v],group,old,origins,rotations,base['reserveKg']) for s in SHAPES]
        rows.extend(records)
        counts = {k:sum(r[k] for r in records) for k in ('poseClear','standingClear','combinedClear')}
        summary[v] = dict(minimumKg=fit.joint([r['minimumKg'] for r in records]),**counts)
    require(pin==sources(),'Input changed during comparison')
    return dict(sources=pin,reserveKg=base['reserveKg'],residualKg=base['residualKg'],
                sampleKg=SAMPLES,rows=rows,summary=summary,
                winningVariants=[v for v,r in summary.items() if r['combinedClear']==len(SHAPES)],
                physicalFit=None,loadedMotion=None,
                scope='One placement across three drawings. Only reserve overlaps and unloaded '
                      'standing are combined. minimumKg is a static threshold through 120 kg.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
