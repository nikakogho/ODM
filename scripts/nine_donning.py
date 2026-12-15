"""Can one standing choice pass the sampled poses and the entire static mass interval?"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import cos, hypot, isfinite, sin
from pathlib import Path
from unittest.mock import patch

from scripts import nine_row_choice as prior, nine_depth_edge as edge

read, require, ROOT, rows = prior.read, prior.require, prior.ROOT, prior.rows
OUTPUT = 'project/nine-donning.json'
PACKS = rows.stance.PACKS
EPS_MM = 1e-8


def sources():
    pin = {}
    for path in (prior.OUTPUT,edge.OUTPUT):
        for k,v in read(path)['sources'].items():
            require(pin.setdefault(k,v)==v, 'Inconsistent archived inputs')
    for k,v in pin.items():
        require(sha256((ROOT/k).read_bytes()).hexdigest()==v, 'Changed input '+k)
    return {**pin, **{k:sha256((ROOT/k).read_bytes()).hexdigest()
                      for k in (prior.OUTPUT,edge.OUTPUT,'scripts/nine_donning.py')}}


def bounds(f, stature, plane, forward_mm=0.):
    """First 0.1 kg tick clearing this frame through 120 kg, or None.

    The margin can fall again. Its sign equals that of the residual at
    the minimum admissible pitch. Check concavity of that residual in mass.
    The front edge is unchanged by the heel contrast.
    """
    require(stature>0 and plane>0 and f.gravity>0 and f.gear>0 and f.angle>0, 'Invalid frame')
    K = f.spring/f.gravity
    b = .28*(1-f.fraction)
    heel = .025*stature/640 - (forward_mm+EPS_MM)/1000
    slope = (f.fraction*f.leg+heel)/K if K>0 else 0
    require(0<K<=31 and b>=.12 and 0<slope<.005, 'Check concavity')
    z = f.z-f.box_mass*plane/1000
    for m in (60,120):
        y = f.y+.28*((1-f.fraction)*m+f.carried_above-f.box_mass)
        bottom = (f.fraction*m+7.01)*f.leg+f.frame_moment
        boundary = f.angle-(bottom+(m+f.gear)*heel)/K
        # Norm is convex. At each fixed angle the residual is affine in mass.
        require(hypot(y,z)<K and abs(boundary)<=.5, 'Check pitch interval')
        require(z+K*f.angle<0 and bottom<0, 'Check front edge')
        for sign in (-1,1):
            angle = f.angle+sign*f.limit
            require(sign*(y*sin(angle)+z*cos(angle))-K*f.limit<0, 'No pitch bracket')

    def passes(tick):
        value = f.margin(tick/10,stature,plane)-forward_mm
        require(isfinite(value), 'Missing heel margin')
        return value>EPS_MM

    lo,hi = 600,1200
    if not passes(hi):
        return None
    if passes(lo):
        return lo/10
    while hi-lo>1:
        mid = (hi+lo)//2
        if passes(mid):
            hi = mid
        else:
            lo = mid
    return hi/10


def joint(values):
    return None if None in values else max(values)


def evaluate(gear,harness,limits):
    """Combine drawing masks before counting. A different choice for each pack is forbidden."""
    require(set(limits)==set(PACKS) and set(gear)==set(prior.STEPS), 'Missing setting')
    for candidates in limits.values():
        require(set(candidates)=={10,20} and all(len(v)==64 for v in candidates.values()),
                'Missing drawing')
    conflict = {i for i,j in harness}
    result, passing = {},{}
    for mode in prior.MODES:
        choice = [prior.choose({s for s,v in gear.items() if (i,0) in v},mode) for i in range(64)]
        blocked = {i for s,v in gear.items() for i,j in v if choice[i]==s}
        clear = set(range(64))-blocked-conflict
        selected = {p:{i:limits[p][choice[i]][i] for i in clear} for p in PACKS}
        selected['both'] = {i:joint([selected[p][i] for p in PACKS]) for i in clear}
        cases = {}
        for k,table in selected.items():
            require(all(v is None or 60<=v<=120 for v in table.values()), 'Invalid threshold')
            passing[mode,k] = {i for i,v in table.items() if v==60}
            counts = {str(m):sum(v is not None and v<=m for v in table.values())
                      for m in range(60,121,5)}
            cases[k] = dict(allClear=counts['60'],lostAt60=len(clear)-counts['60'],
                            minimumKg=joint(list(table.values())) if clear else None,passAtKg=counts)
        result[mode] = dict(chosen20=choice.count(20),gear=len(blocked),harness=len(conflict),
                            geometryClear=len(clear),cases=cases)
    for mode,v in result.items():
        for k,item in v['cases'].items():
            passed = passing[mode,k]
            # An oracle sees every pose before it chooses between 10 and 20.
            best = passing['fixed10',k] | passing['fixed20',k]
            require(passed <= best, 'Setting changed during a trial')
            item['oracleClear'] = len(best)
            for other in ('fixed10','standing'):
                name = other.capitalize()
                item['gainedVs'+name] = len(passed-passing[other,k])
                item['lostVs'+name] = len(passing[other,k]-passed)
    return result


def replay(sample,layouts):
    def pool(max_workers):
        return ThreadPoolExecutor(max_workers=min(3,max_workers))
    with patch.object(prior.step,'WORKER',prior.WORKER),patch.object(prior.step,'ThreadPoolExecutor',pool):
        return prior.step.evaluate(sample,layouts)


def group(raw,subset,models,archive,gap):
    gear,harness = prior.masks(raw,'combined')
    controls = {(pack,mass):{s:rows.margins(subset,frames,mass,10) for s,frames in settings.items()}
                for pack,settings in models.items() for mass in rows.stance.MASSES}
    for mode in prior.MODES:
        require(prior.evaluate(gear,harness,controls,mode)==archive[mode], 'Lost endpoint control')
    def solve(offset):
        def limit(r,frames):
            return joint([bounds(f,r['profile']['stature'],r['planeMm'],offset) for f in frames])
        limits = {p:{s:[limit(r,frames) for r in subset] for s,frames in settings.items()}
                  for p,settings in models.items()}
        return evaluate(gear,harness,limits)
    base = solve(0.)
    for name,offset in [('forward',gap),('rearward',-gap)]:
        for mode,comparison in solve(offset).items():
            for pack,v in comparison['cases'].items():
                base[mode]['cases'][pack][name] = dict(allClear=v['allClear'],minimumKg=v['minimumKg'])
    return base


def report():
    pin = sources()
    archive = read(prior.OUTPUT)
    sample = prior.sample()
    layouts = {s:rows.geometry('LBD',s) for s in prior.STEPS}
    raw = replay(sample,list(layouts.values()))
    require(len(raw)==len(sample)==128, 'Missing drawing')
    for r,item in zip(sample,raw,strict=True):
        r['planeMm'] = item['plane']
    frames,_ = rows.stance.templates()
    require(set(frames)==set(PACKS) and all(len(v)==9 for v in frames.values()), 'Missing frames')
    models = {p:{s:rows.moved(frames[p],rows.shift(layouts[s],p)) for s in (10,20)} for p in PACKS}
    gap = edge.contrast()[1]
    data = {key:group(raw[i:i+64],sample[i:i+64],models,archive[key]['combined'],gap)
            for i,key in [(0,'original'),(64,'next')]}
    require(pin==sources(),'Inputs changed during run')
    return dict(sources=pin,seed=archive['seed'],gearKg=read(rows.OUTPUT)['gearKg'],
                drawingsPerGroup=64,posesPerDrawing=27,framesPerPack=9,edgeShiftMm=gap,
                wearerKg=[60,120],thresholdStepKg=.1,marginEpsilonMm=EPS_MM,**data,
                scope='Hold each drawing and its standing choice fixed across wearer masses. '
                      'The heel sign test covers the continuous static interval on each synthetic frame. '
                      'Two discrete packs and two pose meshes. Geometry is sampled only.',
                loadedMotion=None,physicalFit=None,frameClearance=None,addedMass=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write('\n')
