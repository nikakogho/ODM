"""Approach zero floor load with and without the fitted sole position."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import fixed_foot as fixed

path,ROOT,read,require = fixed.path,fixed.ROOT,fixed.read,fixed.require
OUTPUT = 'project/foot-offset.json'
FINE = 1000
NEAR = (0.99,0.999,0.9999,0.99999,1.)


def sources():
    require(fixed.sources()==read(fixed.OUTPUT)['sources'],'Changed fixed comparison')
    return {**fixed.sources(),fixed.OUTPUT:sha256((ROOT/fixed.OUTPUT).read_bytes()).hexdigest(),
            'scripts/foot_offset.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def share(q):
    total = sum(q['rows'])
    return min(q['rows'])/total if total>1e-8 else 0.


def check(m,targets,offset):
    positions = [z+offset/1000 for z in targets]
    def solve(f):
        q = fixed.balance(m,f,positions)
        require(abs(q['pitch'])<1e-7 and abs(q['horizontal']+q['normal']-sum(q['rows']))<1e-7,
                'Changed solution')
        return q
    near = []
    for f in NEAR:
        q = solve(f)
        near.append(dict(fraction=f,edge=q['mode'],horizontalN=q['horizontal'],verticalN=q['ground'],
                         ratio=abs(q['horizontal'])/q['ground'] if f<1 else None))
    endpoint = abs(near[-1]['horizontalN'])<1e-7
    # Offset cases are diagnostic reaction requirements, not admissible contacts.
    return dict(offsetMm=offset,near=near,zeroAtRelease=endpoint)


def case(r,old):
    m = path.pitch.Model(**r['model'])
    targets = fixed.positions(m)
    normal = [m.balance(i/FINE) for i in range(FINE+1)]
    pinned = [fixed.balance(m,i/FINE,targets) for i in range(FINE+1)]
    def changes(group):
        return [i for i in range(1,len(group)) if group[i]['mode']!=group[i-1]['mode']]
    def step(group):
        return max(abs(v[k]-u[k]) for k in ('lower','upper') for u,v in zip(group,group[1:]))*180/path.pitch.radians(180)
    switch = changes(pinned)
    first = next(i for i,q in enumerate(normal) if share(q)>=.10)
    require(all(share(q)>=.10 for q in normal[first:]),'Later loss of row share')
    require(len(switch)==len(old['switches']),'Different contact changes')
    for i,j in zip(switch,old['switches'],strict=True):
        require(0<=j/path.STEPS-i/FINE<.00500001,'Unmatched switch')
    for saved in old['samples']:
        q = pinned[saved['i']*FINE//path.STEPS]
        require(abs(q['horizontal']-saved['horizontalN'])<1e-7 and q['mode']==saved['edge'],
                'Unmatched sample')
    return dict(kg=m.kg,profile=r['profile'],freeFirstShare=first/FINE,
                freeSwitch=changes(normal),fixedSwitch=switch,minimumShare=min(map(share,pinned)),
                freeStepDeg=step(normal),fixedStepDeg=step(pinned),
                offsets=[check(m,targets,k) for k in (-1,0,1)])


def report():
    identity = sources()
    cases = []
    for r,old in zip(read(path.OUTPUT)['cases'],read(fixed.OUTPUT)['cases'],strict=True):
        require((r['kg'],r['profile'])==(old['kg'],old['profile']),'Mismatched pair')
        cases.append(case(r,old))
    require(sources()==identity,'Changed inputs')
    return dict(sources=identity,steps=FINE,cases=cases)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
