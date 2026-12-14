"""Same upper layout at 40 and 30 kg. Static contact search and independent shape checks."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from hashlib import sha256
import json
from math import dist
from pathlib import Path
from unittest.mock import patch

from scripts import light_reference as ref, divided_trials

ROOT, packed, cargo, m = ref.ROOT, ref.packed, ref.cargo, ref.model
a, pb, V = ref.balance, ref.pb, ref.pb.V
OUTPUT = 'project/light-balance.json'
PROFILES = ('short','light','heavy')


def hashes():
    paths = [ref.OUTPUT,'scripts/light_balance.py','project/rig-profiles.json',
             'scripts/divided_trials.py', divided_trials.JS, 'project/rig-poses.json']
    return {**ref.hashes(),**{s:sha256((ROOT/s).read_bytes()).hexdigest() for s in paths}}


def geometry(items):
    profiles = m.read('project/rig-profiles.json')['profiles']
    def check(job):
        p,n = job
        drawings = divided_trials.check(dict(id=p['id'],n=n,frames=None,layouts=[items],direct=True))
        hits = [v[0] for v in drawings]
        return dict(profile=p['id'],mesh=n,count=sum(bool(h) for h in hits),
                    standing=hits[0],boxes=sorted({i for h in hits for i,_ in h}))
    with ThreadPoolExecutor(max_workers=5) as pool:
        return list(pool.map(check, [(p,n) for p in profiles for n in (28,56)]))


def trial(params, row, shift, centre, pair, items, mm):
    base,mid,radius,_,_,neutral,lo,hi = params
    f = copy(base)
    f.neutral = neutral-a.ANGLE
    dz = mm/1000
    if abs(dz)>radius or not lo<f.neutral<hi:
        raise ValueError('Out of window')

    def state(x):
        q = V.quat_from_axis_angle((1.,0.,0.),x)
        f.mid = V.add(mid,V.rotate(V.quat_conjugate(q),(0.,0.,dz)))
        return pb.state(f,centre,x)

    def edge(x):
        return state(x)['share']-.100001

    left = pb.zero(edge,lo,f.neutral)
    right = pb.zero(edge,f.neutral,hi)
    values = [state(x)['moment'] for x in (left,f.neutral,right)]
    result = dict(mm=mm, moments=values, solution=None)
    # As in the control, search the first half first. Also try the opposite load ordering.
    if values[0]*values[1]<=0:
        bounds = (left,f.neutral)
    elif values[1]*values[2]<=0:
        bounds = (f.neutral,right)
    else:
        return result
    lower = pb.zero(lambda x:state(x)['moment'],*bounds)
    pose = state(lower)
    kin,required = a.target(f,centre,pose)
    settings = {}
    tips,_ = pb.b.rebalance(f.law,kin,required,None,pair=pair,setting=settings)
    expected = a.span.posed(kin,pair,a.ANGLE,dz)
    error = max(dist(v,w) for v,w in zip(tips,expected,strict=True))
    movement = V.rotate(kin['ql'],V.sub(V.scale(V.add(*tips),.5),mid))
    if (error>1e-8 or abs(movement[1])>1e-10 or abs(movement[2]-dz)>1e-10 or
            abs(settings['angle_rad'])>.02 or abs(settings['share']-pose['share'])>1e-7):
        raise ValueError('Registration mismatch')
    errors = pb.validate(dict(row,tips=tips),centre,pose)
    result['solution'] = dict(share=settings['share'],lowerPitch=lower,upperPitch=pose['upper'],
                              wallGapMm=a.gap(f,pose,shift,items), residuals=errors,
                              tipErrorM=error, verticalMm=movement[1]*1000,
                              wrenchError=settings['max_wrench_error_si'])
    return result


def solve(record, profiles, pair, items, location):
    row,gear = record['reference'],record['gear']
    kg = row['kg']
    with patch.object(m,'configuration',return_value=ref.config(kg,gear)), \
            patch.dict(cargo.pitch.bounds.PLAN,midpointRadiusM=cargo.RADIUS_M):
        params = cargo.pitch.contact(row)
        for name in PROFILES:
            shift = V.sub(profiles[name]['hip'],profiles[name]['waist'])
            for j in (0,1):
                pos = a.reg.comparison.centre(items,j,location)
                local = V.scale(V.add(shift,(0.,pos['heightMm'],pos['forwardMm'])),.001)
                person = row['upperKg']-24
                centre = V.scale(V.add(V.scale(params[0].original,person),V.scale(local,24)),1/row['upperKg'])
                trials = [trial(params,row,shift,centre,pair,items,mm) for mm in a.SHIFTS]
                solved = [t['solution'] for t in trials if t['solution']]
                yield dict(wearer=kg,gear=gear,profile=name,placedKg=pos['placedKg'],
                           centreM=centre,passed=len(solved),
                           best=max((t['share'] for t in solved),default=None),trials=trials)


def control(rows, prior):
    original = [x for x in prior['rows'] if x['name']=='refined' and x['location']=='front']
    current = [x for x in rows if (x['profile'],x['wearer'],x['gear'])==('short',60,40)]
    if len(current)!=2:
        raise ValueError('Incomplete baseline')
    for old,new in zip(original,current,strict=True):
        if new['placedKg']!=old['placedKg']:
            raise ValueError('Mismatched gear')
        for archived,t in zip(old['attempts']['hip'],new['trials'],strict=True):
            fresh = t['solution']
            if bool(archived)!=bool(fresh) or (fresh and any(abs(archived[k]-fresh[k])>1e-8
                for k in ('share','upperPitch','lowerPitch','wallGapMm'))):
                raise ValueError('Static control diverged')


def report():
    before = hashes()
    refs,prior = m.read(ref.OUTPUT),m.read(packed.OUTPUT)
    if refs['sources']!=ref.hashes() or prior['sources']!=packed.hashes():
        raise ValueError('Stale source')
    pair, = [r['summary']['row_audit']['local_tips_m'] for r in
        m.read('work/contact-rows-v1/summary.json')['rows'] if r['kg']==90 and r['dt_s']==.0005]
    items, = [c['items'] for c in m.read(packed.layout.OUTPUT)['cases'] if c['name']=='refined']
    profiles = {p['id']:p for p in m.profiles()}
    rows = []
    for record in refs['rows']:
        block = list(solve(record, profiles, pair, items, prior['locations']['front']))
        rows.extend(block)
        print(block[0]['wearer'], block[0]['gear'], [v['passed'] for v in block],flush=True)
    control(rows,prior)
    draws = geometry(items)
    if before!=hashes():
        raise ValueError('Inputs changed')
    return dict(sources=before,angleRad=a.ANGLE,shiftsMm=a.SHIFTS,rows=rows,geometry=draws)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,indent=2,allow_nan=False),file=stream)
