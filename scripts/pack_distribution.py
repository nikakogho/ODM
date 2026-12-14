"""Compare virtual mass splits at identical outer dimensions, keeping boxes separate."""
import argparse
from hashlib import sha256
from itertools import product
import json
from math import ceil, fsum, prod
from pathlib import Path
import numpy as np
from scripts import block_fit as fit, block_volume as volume

ROOT = fit.ROOT
# Four proper rotations of a rectangular bin that keep its outer axes fixed.
FLIPS = np.array([v for v in product((-1,1),repeat=3) if prod(v)==1])


def hashes():
    files = ('scripts/pack_distribution.py','project/block-fit.json')
    return {**fit.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def partitions(items,masses,capacity):
    # Two copies that cannot sit side by side on any axis must be separated.
    groups = {}
    for i,(d,w) in enumerate(zip(items,masses,strict=True)):
        groups.setdefault((d,w),[]).append(i)
    options = []
    for (d,_),indices in groups.items():
        if len(indices)==2 and max(d)>sorted(capacity)[1] and 2*min(d)>sorted(capacity)[1] and 2*max(d)>max(capacity):
            options.append([1])
        else:
            options.append(range(len(indices)+1))
    full = set(range(len(items)))
    for counts in product(*options):
        a = sorted(i for g,n in zip(groups.values(),counts,strict=True) for i in g[:n])
        b = sorted(full-set(a))
        # Keep one representative when the bins exchange roles.
        if tuple(counts)>tuple(len(g)-n for g,n in zip(groups.values(),counts,strict=True)):
            continue
        if any(sum(prod(items[i]) for i in v)>prod(capacity) for v in (a,b)):
            continue
        yield a,b


def one_bin(items,capacity,indices):
    # Reserve the solver's first bin with one full-sized dummy box.
    for order in (0,1):
        attempt = fit.pack([capacity]+[items[i] for i in indices],capacity,order)
        if attempt:
            result = [(indices[i-1],box) for i,s,box in attempt if i and s==1]
            if len(result)!=len(indices):
                raise ValueError('Reservation failed')
            return result
    return None


def variants(placed,capacity,weights,separation):
    # Turn the packed wide bins to the deep view. Reflecting a whole pair across the
    # midline changes only the sign of its lateral coordinate, so test both assignments.
    masses,centres = [],[]
    for side in (0,1):
        group = [(i,box) for i,s,box in placed if s==side]
        w = [weights[i] for i,_ in group]
        positions = [(np.add(box[:3],box[3:])-capacity)/2 for _,box in group]
        x,y,z = np.average(positions,axis=0,weights=w)
        masses.append(fsum(w))
        centres.append(np.array([z,y,-x]))
    offsets = []
    for sign in (-1,1):
        a = FLIPS*centres[0]+[sign*separation,0,0]
        b = FLIPS*centres[1]-[sign*separation,0,0]
        offsets.extend((a[:,None,:]*masses[0]+b[None,:,:]*masses[1]).reshape(-1,3)/sum(masses))
    return masses,np.asarray(offsets)


def describe(masses,offsets):
    norm = np.linalg.norm(offsets,axis=1)
    return dict(kg=sorted([round(v,6) for v in masses]),gapKg=round(abs(masses[0]-masses[1]),6),
                nearestMm=round(float(min(norm)),6),farthestMm=round(float(max(norm)),6),
                minAbsLateralMm=round(float(min(abs(offsets[:,0]))),6),
                maxAbsLateralMm=round(float(max(abs(offsets[:,0]))),6),
                maxAbsVerticalMm=round(float(max(abs(offsets[:,1]))),6),
                maxAbsDepthMm=round(float(max(abs(offsets[:,2]))),6))


def report():
    before = hashes()
    control = json.loads((ROOT/'project/block-fit.json').read_bytes())
    if control['sources']!=fit.hashes():
        raise ValueError('Packing reference changed')
    case = control['smallest']
    capacity = tuple(case['mm'])
    rows = volume.entries()
    weights = [r['mass_kg'] for r in rows]
    items = [tuple(ceil(d) for d in v) for v in volume.sizes(rows)]
    if abs(fsum(weights)-volume.mass.report()['driveAndPowerKg'])>1e-7:
        raise ValueError('Different inventory')
    p = next(p for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles'] if p['id']=='middle')
    # Derive the central gap from actual viewer centres independently in the test suite.
    separation = capacity[2]/2+2*p['stature']/640
    def score(arrangement):
        fit.verify(items,capacity,arrangement)
        return describe(*variants(arrangement,capacity,weights,separation))
    original = score(fit.pack(items,capacity,case['order']))
    feasible,lower = [],[]
    for a,b in partitions(items,weights,capacity):
        lower.append(abs(fsum(weights[i] for i in a)-fsum(weights[i] for i in b)))
        left = one_bin(items,capacity,a)
        if not left:
            continue
        right = one_bin(items,capacity,b)
        if not right:
            continue
        placement = [(i,s,v) for s,part in enumerate((left,right)) for i,v in part]
        feasible.append(score(placement))
    if before!=hashes() or not feasible:
        raise ValueError('Check sources or packing')
    return dict(sources=before,halfSpacingMm=separation,original=original,partitions=len(lower),verified=len(feasible),
                orientations=2*len(FLIPS)**2,relaxedGapKg=round(min(lower),6),
                closestMass=min(feasible,key=lambda r:(r['gapKg'],r['nearestMm'])),
                closestCentre=min(feasible,key=lambda r:(r['nearestMm'],r['gapKg'])),
                measuredCentre=None)

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
