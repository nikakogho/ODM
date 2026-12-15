"""Audit the shared coarse and fine whole-cell results without replaying a pose."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from math import prod
from pathlib import Path

from scripts.nine_sweep_map_solver import solve


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/nine-map-consistency.json'
TRANSFER = 'project/nine-map-transfer.json'
BOUND = 'project/nine-map-bound.json'
ADJUST = 'project/nine-map-adjust.json'


def read(path):
    return json.loads((ROOT/path).read_bytes())


def require(check,message):
    if not check:
        raise ValueError(message)


def sources():
    pins = dict(read(ADJUST)['sources'])
    for name in (TRANSFER,BOUND,ADJUST,'scripts/nine_map_consistency.py',
                 'scripts/nine_sweep_map_solver.py','scripts/nine_sweep_map.js'):
        pins.setdefault(name,sha256((ROOT/name).read_bytes()).hexdigest())
    for name,digest in pins.items():
        require(sha256((ROOT/name).read_bytes()).hexdigest()==digest,'Changed input '+name)
    return pins


def parent(i,dims):
    nx,ny,_ = dims
    x,y,z = i%(2*nx),i//(2*nx)%(2*ny),i//(4*nx*ny)
    return x//2+nx*(y//2+ny*(z//2))


def footprint(box,dims):
    axes = [range(a,b) for a,b in zip(box['lo'],box['hi'],strict=True)]
    nx,ny,_ = dims
    return {x+nx*(y+ny*z) for x,y,z in product(*axes)}


def report():
    pin = sources()
    coarse,bounds,fine = map(read,(TRANSFER,BOUND,ADJUST))
    dims,sub = coarse['dims'],fine['dims']
    require(sub==[2*n for n in dims] and fine['stepMm']*2==coarse['stepMm'],
            'Not a twofold subdivision')
    require(bounds['additional']==coarse['totalAdditional'] and bounds['original']==122,
            'Different sample selection')
    original, = [r['pooled'] for r in coarse['rows'] if r['shape']=='common']
    reference, = [r for r in fine['rows'] if (r['shape'],r['mask'])==('common','guarded')]
    size = prod(sub)
    parents = [parent(i,dims) for i in range(size)]
    masks = {}
    for shape,field in [('coarse',dims),('fine',sub)]:
        for kind in ('surface','guarded'):
            row, = [r for r in bounds['rows'] if r['dims']==field and r['cohort']=='combined'
                    and r['mask']==kind]
            value = int(row['blockedHex'],16)
            require(0<=value<1<<prod(field),'Invalid mask')
            masks[shape,kind] = {i for i in range(prod(field)) if value>>i&1}
    old,new = masks['coarse','guarded'],masks['fine','guarded']
    before,after = masks['coarse','surface'],masks['fine','surface']
    require(old==set(original['blocked']) and before==set(coarse['surfaceOnly']['blocked'])
            and sum(1<<i for i in new)==int(reference['blockedHex'],16),'Unmatched fields')
    require(before<=old and after<=new and {parents[i] for i in after}==before,
            'Surface exclusions changed on subdivision')
    inherited = {i for i,p in enumerate(parents) if p in old}
    removed,recovered = new-inherited,inherited-new
    require(not removed&after and all(parents[i] in before for i in recovered),
            'Unexpected exclusion change')
    lost = Counter(parents[i] for i in removed)
    box = original['box']
    cells = footprint(box,dims)
    require(box['ties']==1 and not cells&old and len(cells)==box['cells'],'Invalid earlier optimum')
    fine_box = solve(sub,new,fine['stepMm'])['box']
    require(fine_box['cells']==reference['wholeCells'] and fine_box['litres']==reference['wholeL'],
            'Different fine result')
    # Keep every refined exclusion inside previously blocked parents. Only
    # restore children of open parents. This ablation is diagnostic only.
    restored = solve(sub,new-removed,fine['stepMm'])['box']
    require(restored['cells']==8*box['cells'] and
            all(restored[k]==[2*n for n in box[k]] for k in ('lo','hi')),
            'Reinstating the old opening does not reproduce its maximum')
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,poses=bounds['original']+bounds['additional'],
                coarse=dict(dims=dims,stepMm=coarse['stepMm'],surfaceBlocked=len(before),
                            guardedBlocked=len(old),guardedOpen=prod(dims)-len(old),best=box),
                fine=dict(dims=sub,stepMm=fine['stepMm'],surfaceBlocked=len(after),
                          guardedBlocked=len(new),guardedOpen=size-len(new),best=fine_box),
                change=dict(parentsWithNewExclusions=len(lost),newExclusions=len(removed),
                            newSurfaceHits=len(removed&after),recovered=len(recovered),
                            parentsByLostChildren={str(k):v for k,v in sorted(Counter(lost.values()).items())},
                            previousBestParentsAffected=len(cells&lost.keys()),
                            previousBestChildrenLost=sum(lost[i] for i in cells)),
                restoredDiagnostic=restored,
                scope='Shared whole-cell boxes only. The diagnostic restores newly guarded cells '
                      'to isolate the cause of the change. It gives no usable capacity.',
                physicalFit=None,installedVolume=None,continuousClearance=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
