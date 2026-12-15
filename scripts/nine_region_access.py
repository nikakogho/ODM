"""Can larger axis-aligned cubes translate within the shared lower region?"""
from hashlib import sha256
from math import ceil
import json

from scripts import nine_region as region, nine_region_scope as scope

ROOT,read = region.ROOT,region.read
OUTPUT = 'project/nine-region-access.json'


from itertools import product
from math import fsum

STEPS = [(i,j,k) for i,j,k in product((-1,0,1),repeat=3) if abs(i)+abs(j)+abs(k)==1]


def components(cells,k):
    """Face-connected cube origins and the distinct cells swept in each component."""
    if type(k) is not int or k<1:
        raise ValueError('Expected a positive integer edge')
    voxels = set(map(tuple,cells))
    shifts = list(product(range(k),repeat=3))
    pending = {(x,y,z) for x,y,z in voxels
               if all((x+i,y+j,z+h) in voxels for i,j,h in shifts)}
    groups = []
    while pending:
        queue = [min(pending)]
        pending.remove(queue[0])
        for x,y,z in queue:
            for i,j,h in STEPS:
                p = x+i,y+j,z+h
                if p in pending:
                    pending.remove(p)
                    queue.append(p)
        covered = {(x+i,y+j,z+h) for x,y,z in queue for i,j,h in shifts}
        groups.append((queue,covered))
    return sorted(groups,key=lambda g:(-len(g[1]),g[0][0]))


def center(data,cells):
    if not cells:
        return None
    return [origin+data['stepMm']*(offset+.5+fsum(p[i] for p in cells)/len(cells))
            for i,(origin,offset) in enumerate(zip(data['originMm'],data['offsets'],strict=True))]


def sources():
    names = (region.OUTPUT,scope.OUTPUT,'scripts/nine_region_access.py')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in names}


def project(data,reference):
    nx,ny,nz = data['dims']
    step = data['stepMm']
    unit = step**3/1e3
    cells = set(map(tuple,data['cells']))
    if (nx%2 or not cells or len(cells)!=len(data['cells']) or data['offsets'][0]!=-nx//2
            or data['originMm'][0]!=0 or any(not (0<=x<nx//2 and 0<=y<ny and 0<=z<nz)
                                          for x,y,z in cells)):
        raise ValueError('Expected a unique left-half region')
    basis = {}
    for r in reference['rows']:
        for label in r['labels']:
            name = label['basis']
            need = label['perSideMl']['maximum']
            if need>basis.get(name,{}).get('peakMl',0):
                basis[name] = dict(peakMl=need,cells=ceil(need/unit),mlPerM=label['mlPerM'])
    if sorted(v['cells'] for v in basis.values())!=[265,338]:
        raise ValueError('Changed mass comparison')
    first = center(data,cells)
    rows = []
    for k in range(1,6):
        groups = components(cells,k)
        all_cells = set().union(*(v for _,v in groups))
        path,covered = groups[0] if groups else ([],set())
        if k==1 and cells!=covered:
            raise ValueError('Disconnected baseline')
        current = center(data,covered)
        shift = [x-y for x,y in zip(current,first,strict=True)] if current else None
        volume = len(covered)*unit
        rows.append(dict(edgeCells=k,edgeMm=k*step,origins=sum(len(o) for o,_ in groups),
                         components=len(groups),allCovered=len(all_cells),bestOrigins=len(path),
                         bestCovered=len(covered),otherOnly=len(all_cells-covered),
                         notCovered=len(cells-all_cells),bestMl=volume,
                         sharedFaces=sum(x==nx//2-1 for x,y,z in covered),
                         centerMm=current,shiftMm=shift,pairedShiftMm=[0.,*shift[1:]] if shift else None,
                         comparisons={name:dict(roomCells=len(covered)-v['cells'],
                             equivalentGrams=volume/v['mlPerM']*reference['kgPerM']*1000)
                                      for name,v in basis.items()}))
    return dict(basis=basis,rows=rows,perSide=True,stepMm=step,actualPacking=None,
                installedVolume=None,loadedMotion=None,physicalFit=None)


def report():
    pin = sources()
    d,ref = read(region.OUTPUT),read(scope.OUTPUT)
    for item in (d,ref):
        if any(sha256((ROOT/k).read_bytes()).hexdigest()!=v for k,v in item['sources'].items()):
            raise ValueError('Changed source')
    if d['neighbors']!=6 or not d['unknown'] or d['gridPoses']!=7912 or ref['inventoryM']!=10:
        raise ValueError('Changed controls')
    return dict(sources=pin,**project(d,ref))


if __name__=='__main__':
    (ROOT/OUTPUT).write_text(json.dumps(report(),indent=2,allow_nan=False)+'\n',encoding='utf8',newline='\n')
