"""Set the next evidence priority using the 60 kg endpoint on the short drawing."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from scripts import weight_bound as bound

cases,ROOT = bound.cases,bound.cases.ROOT
ORIGINS = ('hip','waist')
OUTPUT = 'project/weight-report.json'


def hashes():
    return {**cases.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/weight_bound.py','scripts/weight_report.py','project/mass-evidence.json')}}


def profile():
    short, = [v for v in cases.pitch.m.profiles() if v['id']=='short']
    return short


def check(short,boxes,steps=960,divisions=16):
    return [bound.evaluate(short,k,boxes,steps,divisions) for k in ORIGINS]


def single(base,designs,short):
    # Bound every intermediate value within each percentage interval.
    data = {}
    for label in cases.LABELS:
        weights = [cases.masses(base,{label:i/100}) for i in range(-25,26)]
        rows = {}
        for name,regions in designs.items():
            boxes = [cases.envelope(base,regions,v) for v in weights]
            gaps = [check(short,pair) for pair in zip(boxes[:-1],boxes[1:],strict=True)]
            minima = [min(v) for v in zip(*gaps,strict=True)]
            values = [min(v) for v in gaps]
            index = values.index(min(values))
            rows[name] = dict(minMm=minima,intervalPct=[index-25,index-24],
                              excluded=sum(v>0 for pair in gaps for v in pair))
            if name=='original':
                rows[name]['samples'] = [dict(changePct=i-25,upperKg=boxes[i]['kg'],
                    zMax=boxes[i]['z'][1],mm=check(short,[boxes[i]])) for i in (0,15,25,35,50)]
        data[label] = rows
    return data


def continuous(base,regions,short):
    # For the original geometry only, cover the full nine-dimensional
    # +/-10% box. Split an inconclusive region along a heavy mass line.
    nominal = cases.masses(base,{})
    order = sorted(range(9),key=lambda k:-sum(nominal[i] for i in cases.IDS[k]))
    stack = [([(-.1,.1)]*9,0)]
    leaves = []
    while stack:
        intervals,d = stack.pop()
        boxes = [cases.envelope(base,regions,cases.masses(base,dict(zip(cases.LABELS,values,strict=True))))
                 for values in product(*intervals)]
        gaps = check(short,boxes)
        if min(gaps)>0 or d>=6:
            leaves.append(dict(intervals=intervals,minMm=gaps))
        else:
            i = order[d]
            l,h = intervals[i]
            for v in [(l,(h+l)/2),((h+l)/2,h)]:
                stack.append((intervals[:i]+[v]+intervals[i+1:],d+1))
    return leaves


def joint(base,designs,short,amplitude,fixed=()):
    # Count each sign pattern once. Only the original-size continuous
    # study above makes an assertion about the entire interior.
    free = tuple(k for k in cases.LABELS if k not in fixed)
    rows = {name:[] for name in designs}
    for signs in product((-1,1),repeat=len(free)):
        changes = {k:amplitude*s for k,s in zip(free,signs,strict=True)}
        weights = cases.masses(base,changes)
        for name,regions in designs.items():
            box = cases.envelope(base,regions,weights)
            gaps = check(short,[box])
            rows[name].append((gaps,signs,box['kg']))
    results = {}
    for key,values in rows.items():
        gaps,signs,kg = min(values,key=lambda v:max(v[0]))
        results[key] = dict(unresolved=[sum(z[i]<=0 for z,_,_ in values) for i in range(2)],
            both=sum(max(z)<=0 for z,_,_ in values),closest=dict(mm=gaps,signs=signs,upperKg=kg))
    return dict(amplitude=amplitude,labels=free,patterns=2**len(free),results=results)


def priorities(base,designs,short):
    # Keep the motor pair at its listed family mass. Compare fixing
    # each of the eight other categories on equal numbers of patterns.
    out = {}
    for name in cases.LABELS[1:]:
        trial = joint(base,designs,short,.25,('motor',name))
        rows = trial['results']
        out[name] = dict(patterns=trial['patterns'],geometries=len(rows),
                         unresolved=[sum(v['unresolved'][i] for v in rows.values()) for i in range(2)],
                         both=sum(v['both'] for v in rows.values()))
    return out


def report():
    before = hashes()
    runs,mesh = cases.sources()
    base,short = runs['wide'],profile()
    designs = dict(cases.designs(runs,mesh))
    original = designs['original']
    baseline = check(short,[cases.envelope(base,original,cases.masses(base,{}))])
    varying = single(base,designs,short)
    coverage = continuous(base,original,short)
    print('Single mass intervals and joint coverage complete',flush=True)
    corners = []
    for level,fixed in ((.1,()),(.25,()),(.25,('motor',))):
        corners.append(joint(base,designs,short,level,fixed))
        print(level,fixed,'complete',flush=True)
    ranked = priorities(base,designs,short)
    if hashes()!=before:
        raise ValueError('Changed inputs')
    return dict(sources=before,profile='short',wearerKg=60,origins=ORIGINS,
                angleCells=960,midpointSlices=16,labels=cases.LABELS,
                baselineMm=baseline,single=varying,coverage=coverage,joint=corners,priorities=ranked)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh destination')
    data = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,indent=2,allow_nan=False),file=stream)
