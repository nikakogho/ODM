"""Verify the selected layout against recorded motion and bound the short example."""
import argparse
from hashlib import sha256
import json
from math import asin,atan2,cos,fsum,hypot,sin
from pathlib import Path
import numpy as np

from scripts import divided_motion as motion, divided_balance as balance, posture_bounds as bounds

trials,search = motion.trials,motion.search
pb,m,V = balance.pb,balance.m,balance.V
ROOT = m.ROOT
STATICS = 'project/divided-balance.json'


def hashes():
    return {**motion.hashes(),**balance.hashes(),**bounds.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (STATICS,'scripts/divided_report.py')}}


def envelope(space,margin):
    choices = search.candidates(space,margin)
    items = search.inventory()
    mass = fsum(v['kg'] for v in items)
    def extreme(axis,fn):
        return fsum(v['kg']*fn(t[axis]+t[axis+2]/2 for t in group)
                    for v,group in zip(items,choices,strict=True))/mass
    return dict(margin=margin,front=[sum(t[1]>0 for t in group) for group in choices],
                kg=mass,y=[extreme(0,min),extreme(0,max)],z=[extreme(1,min),extreme(1,max)])


def exclusion(ref,p,origin,box):
    # Use the entire upper group in the gravity envelope. Translating origin
    # from waist to joint moves the bands, never the person.
    f = pb.frame(ref)
    pair, = [r['summary']['row_audit']['local_tips_m'] for r in
             m.read('work/contact-rows-v1/summary.json')['rows'] if r['kg']==90 and r['dt_s']==.0005]
    mid = V.scale(V.add(*pair),.5)
    radius = bounds.PLAN['midpointRadiusM']
    normal = bounds.wall_bound(f,mid,radius)
    if normal>=f.law.wall_capacity_n/2:
        raise ValueError('Reaction cap could bind')
    neutral = f.neutral+ref['setting']['angle_rad']
    width = .02+asin(2*normal*(1-2*m.jobs.PLAN['minimumShare'])/(f.law.wall_stiffness_n_per_m*f.span))
    if max(abs(t-neutral) for t in f.limits)+.02>=1.57:
        raise ValueError('Pitch ambiguity')
    lo,hi = max(f.limits[0],neutral-width),min(f.limits[1],neutral+width)
    origin_shift = V.sub(p[origin],p['waist'])
    def moments(key,k):
        return [ref['gravity']*(f.kg*.45*f.original[k]+box['kg']*(x+origin_shift[k])/1000)
                for x in box[key]]
    a,b = moments('y',1)
    c,d = moments('z',2)
    if not (0<a<=b and c<=d<0 and hypot(b,d)<f.jointLaw[0]
            and bounds.spring(f,1.2-max(abs(lo),abs(hi)))>hypot(b,c)):
        raise ValueError('Envelope not monotone')
    def gravity(t):
        return (a if t<0 else b)*sin(t)+d*cos(t)
    # Upper pitch at any feasible equilibrium is <= u, by monotonicity
    # of spring response and the favourable gravitational envelope.
    u = pb.zero(lambda t:gravity(t)-bounds.spring(f,t-hi),-1.2,1.2)
    lever = V.sub(f.eye,mid)
    baseline = V.sub(V.scale(f.joint,f.upper),f.eye)
    def ceiling(left,right):
        delta = right-left
        top = pb.zero(lambda t:gravity(t)-bounds.spring(f,t-right),-1.2,1.2)
        arm = pb.y(lever,left)+hypot(*lever[1:])*delta+radius+f.span/2
        return (bounds.spring(f,top-left)+normal*max(arm,0)
                +f.weight*(pb.z(baseline,left)+hypot(*baseline[1:])*delta))
    breaks = np.linspace(lo,hi,401)
    maximum = max(ceiling(l,r) for l,r in zip(breaks[:-1],breaks[1:],strict=True))
    return dict(origin=origin,kg=ref['kg'],lowerWindow=[lo,hi],upperMaxRad=u,
                momentCeilingNm=round(float(maximum)+.0001,6))


def summary(source,mode,expected):
    data = json.loads((source/'summary.json').read_bytes())
    if data['mode']!=mode or data['sources']!=trials.hashes():
        raise ValueError('Stale replay')
    if any(group['drawings']!=expected for row in data['results'].values() for group in row.values()):
        raise ValueError('Incomplete replay')
    return data['results']


def report(selection,sample,folder):
    before = hashes()
    selected = summary(selection,'selection',221)
    sampled = summary(sample,'sample',8606)
    static = m.read(STATICS)
    if static['sources']!=balance.hashes():
        raise ValueError('Stale statics')
    checks = {}
    for margin in selected:
        rows = [r for r in static['rows'] if r['margin']==int(margin)]
        if len(rows)!=182 or any('error' in v for v in rows):
            raise ValueError('Missing balance comparison')
        checks[margin] = dict(balanced=sum(r['balanced'] for r in rows),minimumShare=min(r['share'] for r in rows),
            wallCrossings=sum(r['wallGapMm']<0 for r in rows),minGapMm=min(r['wallGapMm'] for r in rows))
    best, = [k for k,v in checks.items() if v['balanced']==182 and not v['wallCrossings']
             and not selected[k]['both']['overlap']]
    grid = json.loads((folder/'map.json').read_bytes())
    if grid['sources']!=motion.hashes():
        raise ValueError('Changed motion selection')
    # Independent per-profile maps omit all 17 selection poses, allowing
    # each body shape a different layout and more choices than the full search.
    per_shape = {}
    for key in grid['profiles']:
        arrays = []
        for n in (28,56):
            datum = json.loads((folder/f'{n}-{key}.json').read_bytes())
            if datum['poses']!=662 or datum['n']!=n or datum['profiles']!=1:
                raise ValueError('Wrong replay')
            arrays.append(np.asarray(datum['grid']))
        per_shape[key] = envelope((np.minimum.reduce(arrays),grid['y0'],grid['z0']),0)
    shared = [envelope((np.asarray(grid['grid']),grid['y0'],grid['z0']),v) for v in (0,2,6)]
    short, = [p for p in m.profiles() if p['id']=='short']
    ref = pb.references()[0]
    bounds_short = [exclusion(ref,short,k,per_shape['short']) for k in ('hip','waist')]
    _,frames = trials.frame_trials.frames()
    example = next(v for v in sampled[best]['both']['first'] if v['profile']=='middle'
                   and any('hand' in part for _,part in v['hits']))
    pose, = [q for c,i,q in frames if c==example['clip'] and i==example['frame']]
    example = dict(**example,pose=pose)
    for n in (28,56):
        replay = trials.check(dict(id='middle',n=n,frames=[pose],layouts=[trials.layouts()[int(best)]],direct=True))
        if sorted(map(tuple,replay[0][0]))!=sorted(map(tuple,example['hits'])):
            raise ValueError('Witness mismatch')
    if before!=hashes():
        raise ValueError('Changed inputs')
    return dict(sources=before,chosen=int(best),static=checks,selection=selected,sample=sampled,
                counts=grid['counts'],shared=shared,perShape=per_shape,shortBounds=bounds_short,example=example)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('selection','sample','folder','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output')
    result = report(args.selection,args.sample,args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,allow_nan=False,indent=2),file=stream)
