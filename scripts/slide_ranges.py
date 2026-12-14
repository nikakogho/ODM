"""Independent depth translations in the existing 30 kg virtual comparison."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

from scripts import shift_study as previous

light = previous.light
a,m,ROOT = previous.a,previous.m,previous.ROOT
FRONT = ('motor','controller','other')
REAR = ('gear','limiter','brake','power')
KEYS = FRONT+REAR
JS = 'scripts/slide_ranges.js'
OUTPUT = 'project/slide-ranges.json'


def hashes():
    files = [JS,'scripts/slide_ranges.py',previous.OUTPUT,'scripts/divided_space.js']
    return {**previous.hashes(),**{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files}}


def items():
    selected, = [c['items'] for c in m.read(light.packed.layout.OUTPUT)['cases'] if c['name']=='refined']
    # The fixed horizontal and vertical footprints already separate every
    # pair of boxes. Depth translation cannot create box-to-box collisions.
    for b,c in combinations(selected,2):
        if max(abs(b['centre'][i]-c['centre'][i])-(b['mm'][i]+c['mm'][i])/2 for i in (0,1))<1.49:
            raise ValueError('Overlapping footprints')
    return selected


def available(boxes,meshes,kind):
    # Work only outward. Retain all connected components, including the
    # possibility that moving beyond a clear region would hit a hand.
    groups = {}
    for key in KEYS:
        subset = [b for b in boxes if b['key']==key]
        if key in FRONT:
            limits = [0,min(350-b['centre'][2]-b['mm'][2]/2 for b in subset)]
        else:
            limits = [max(-420-b['centre'][2]+b['mm'][2]/2 for b in subset),0]
        intervals = [limits]
        for b in subset:
            for mesh in meshes:
                entry = mesh['boxes'][b['index']]
                if b['index']!=entry['index']:
                    raise ValueError('Wrong box')
                for block in entry[kind]:
                    # Endpoints are kept for the optimistic comparison only.
                    intervals = [r for lo,hi in intervals
                                 for r in ([lo,min(hi,block['lo'])],[max(lo,block['hi']),hi])
                                 if r[0]<=r[1]]
        if len(intervals)!=1:
            raise ValueError(f'Review disconnected range {key}: {intervals}')
        groups[key]=intervals[0]
    return groups


def move(boxes,offsets):
    moved = deepcopy(boxes)
    for b in moved:
        b['centre'][2]+=offsets[b['key']]
    return moved


def centres(boxes):
    front = [b for b in boxes if b['key'] in FRONT]
    weight = sum(b['kg'][0] for b in front)
    if any(b['kg'][0]!=b['kg'][1] for b in front) or abs(weight-4.8)>1e-8:
        raise ValueError('Check front group')
    location = [sum(b['kg'][0]*b['centre'][i] for b in front)/weight for i in (1,2)]
    return [a.reg.comparison.centre(boxes,j,location) for j in (0,1)]


def extract(spec):
    p,n,boxes=spec
    data=json.loads(subprocess.check_output(['node',str(ROOT/JS)],input=json.dumps(
        dict(id=p,n=n,items=boxes)).encode(),timeout=300))
    if (data['id'],data['n'])!=(p,n):
        raise ValueError('Stale geometry')
    return data


PRESETS = {
    'A':dict(motor=118,controller=85,other=85,gear=-23,limiter=-51,brake=-15,power=-28),
    'B':dict(motor=144,controller=85,other=85,gear=-39,limiter=-67,brake=-15,power=-28),
}


def fits(domain,offsets):
    return all(domain[k][0]<=offsets[k]<=domain[k][1] for k in KEYS)


def equilibrium(record,profile,layout,walls):
    row = record['reference']
    cfg = light.ref.config(row['kg'],30)
    with patch.object(m,'configuration',return_value=cfg), \
            patch.dict(previous.cargo.pitch.bounds.PLAN,midpointRadiusM=previous.cargo.RADIUS_M):
        params = previous.cargo.pitch.contact(row)
        shift = light.V.sub(profile['hip'],profile['waist'])
        answers=[]
        for pos in centres(layout):
            local = light.V.scale(light.V.add(shift,(0.,pos['heightMm'],pos['forwardMm'])),.001)
            person = row['upperKg']-24
            centre = light.V.scale(light.V.add(light.V.scale(params[0].original,person),
                                               light.V.scale(local,24)),1/row['upperKg'])
            outcome = light.trial(params,row,shift,centre,walls,layout,20)
            answers.append(dict(kg=row['kg'],placed=pos['placedKg'],**outcome))
        return answers


def pair():
    wall, = [v['summary']['row_audit']['local_tips_m'] for v in
        m.read('work/contact-rows-v1/summary.json')['rows'] if v['kg']==90 and v['dt_s']==.0005]
    return wall


def motion(rows,boxes):
    _,frames=light.divided_trials.frame_trials.frames()
    chosen=[(c,i,q) for c,i,q in frames if i%48==0]
    def one(task):
        row,n=task
        layout=move(boxes,row['offsets'])
        def run(poses):
            return light.divided_trials.check(dict(id=row['profile'],n=n,layouts=[layout],
                                                   frames=poses,direct=True))
        baseline=run(None)
        hits=run([q for _,_,q in chosen])
        bad=[(c,i,v[0]) for (c,i,_),v in zip(chosen,hits,strict=True) if v[0]]
        if any(v[0] for v in baseline):
            raise ValueError('Unexpected intersection in selection poses')
        return dict(profile=row['profile'],setting=row['setting'],mesh=n,poses=len(baseline),samples=len(chosen),count=len(bad),
                    frames=[[c,i] for c,i,_ in bad],boxes=sorted({b for _,_,h in bad for b,_ in h}),
                    first=bad[0] if bad else None,
                    example=next(q for c,i,q in chosen if (c,i)==bad[0][:2]) if bad else None)
    with ThreadPoolExecutor(max_workers=6) as pool:
        return list(pool.map(one,[(r,n) for r in rows for n in (28,56)]))

def report():
    before=hashes()
    boxes=items()
    profiles=m.profiles()
    with ThreadPoolExecutor(max_workers=5) as pool:
        meshes=list(pool.map(extract,[(p['id'],n,boxes) for p in profiles for n in (28,56)]))
    refs=[r for r in m.read(light.ref.OUTPUT)['rows'] if r['gear']==30]
    floors=[previous.bounds(r['reference']) for r in refs]
    wall=pair()
    rows=[]
    assignments=[]
    for p in profiles:
        matched=[v for v in meshes if v['id']==p['id']]
        raw,optimistic=[available(boxes,matched,k) for k in ('raw','inner')]
        def two(domain):
            spans=[]
            for keys in (FRONT,REAR):
                lo,hi=max(domain[k][0] for k in keys),min(domain[k][1] for k in keys)
                if hi<=lo:
                    raise ValueError('No common range')
                spans.append([lo,hi])
            return spans
        ranges=two(raw)
        front,back=two(optimistic)
        peak=move(boxes,{k:front[1] if k in FRONT else back[1] for k in KEYS})
        limits=[dict(wearer=r['reference']['kg'],placed=c['placedKg'],
                     marginMm=c['forwardMm']-fn(p,c['heightMm']))
                for r,fn in zip(refs,floors,strict=True) for c in centres(peak)]
        trials=[]
        if all(v['marginMm']>=0 for v in limits):
            # 5 micrometres inside the bare rear limit is a numerical witness only.
            offsets={k:ranges[0][1] if k in FRONT else ranges[1][1]-.005 for k in KEYS}
            if not fits(raw,offsets):
                raise ValueError('Check displacement')
            trials=[t for r in refs for t in equilibrium(r,p,move(boxes,offsets),wall)]
            assignments.append(dict(profile=p['id'],setting='two',offsets=offsets))
        possible=[k for k,displacements in PRESETS.items() if fits(raw,displacements)]
        for option in possible:
            assignments.append(dict(profile=p['id'],setting=option,offsets=PRESETS[option]))
        key=possible[0]
        layout=move(boxes,PRESETS[key])
        tests=[t for r in refs for t in equilibrium(r,p,layout,wall)]
        if any(not t['solution'] or t['solution']['wallGapMm']<=0 for t in tests+trials):
            raise ValueError('Failed equilibrium or wall clearance')
        rows.append(dict(profile=p['id'],ranges=raw,twoRanges=ranges,limits=limits,twoTrials=trials,
                         setting=key,possible=possible,tests=tests))
    replay=motion(assignments,boxes)
    if before!=hashes():
        raise ValueError('Inputs changed')
    return dict(sources=before,presets=PRESETS,rows=rows,meshes=meshes,replay=replay)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    data=report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,indent=2,allow_nan=False),file=stream)
