"""Search a finite set of symmetric loose volume assignments, without inferring hardware fit."""
import argparse
from hashlib import sha256
from itertools import permutations
import json
from math import ceil,fsum,prod
from pathlib import Path
import subprocess

import numpy as np
from scripts import block_volume as volume

ROOT = volume.ROOT
GROUPS = [[i,i+7] for i in range(7)]+[[i] for i in (14,15,16)]
MAP = 'scripts/divided_space.js'
PLAN = dict(maxWidth=420,front=350,back=420,minDepth=140,minY=-150,maxY=420,
            step=10,grids=[28,56],version='9.15.6755',seconds=90,workers=4,
            target='Centred bands on the upper segment. No placement outside the tested cells.')


def hashes():
    names = ('scripts/divided_search.py',MAP,'scripts/belt_front.js','project/rig-poses.json',
             'desk/rig-bands.js','desk/rig-panels.js','desk/chest-rim.js','desk/belt-curve.js',
             'desk/belt-front.js','project/belt-joint.json')
    return {**volume.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in names}}


def inventory():
    rows = volume.entries()
    dims = volume.sizes(rows)
    if sorted(i for group in GROUPS for i in group)!=list(range(17)):
        raise ValueError('Coverage changed')
    result = []
    for i,group in enumerate(GROUPS):
        if len({(dims[j],rows[j]['mass_kg']) for j in group})!=1:
            raise ValueError('Pair mismatch')
        result.append(dict(id=i,indices=group,dims=dims[group[0]],
                           kg=fsum(rows[j]['mass_kg'] for j in group)))
    return result


def grids():
    result = []
    for n in PLAN['grids']:
        script = f"process.stdout.write(JSON.stringify(require('./scripts/divided_space').build(undefined,{n})))"
        data = json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT))
        if (data['step'],data['n'],data['profiles'],data['poses'])!=(10,n,13,17):
            raise ValueError('Map changed')
        result.append(np.asarray(data['grid']))
    return np.minimum.reduce(result),data['y0'],data['z0']


def available(item,space,margin):
    grid,y0,z0 = space
    step = PLAN['step']
    multiple = len(item['indices'])
    # Bounding bands rounded outward. Each item gets half of the total added
    # margin on every face, including the seam between mirrored volumes.
    for dx,dy,dz in sorted(set(permutations(item['dims']))):
        width = multiple*ceil(dx+margin)
        if width>PLAN['maxWidth']:
            continue
        h,d = (ceil((q+margin)/step) for q in (dy,dz))
        # Prefix sums identify all collision-free windows of this width.
        busy = (grid<=width/2).astype(np.int32)
        sums = np.pad(busy.cumsum(axis=0).cumsum(axis=1),((1,0),(1,0)))
        count = sums[h:,d:]-sums[:-h,d:]-sums[h:,:-d]+sums[:-h,:-d]
        for i,j in zip(*np.nonzero(count==0),strict=True):
            y,z = int(i)*step+y0,int(j)*step+z0
            end = z+step*d
            if y<PLAN['minY'] or y+step*h>PLAN['maxY']:
                continue
            if -PLAN['back']<=z and end<=-PLAN['minDepth'] or PLAN['minDepth']<=z and end<=PLAN['front']:
                yield (y,z,step*h,step*d,width)


def candidates(space,margin):
    return [sorted(set(available(item,space,margin))) for item in inventory()]


def search(choices,margin,target,vertical,seconds=None):
    import ortools
    from ortools.sat.python import cp_model as cp
    if ortools.__version__!=PLAN['version']:
        raise ValueError('Changed solver')
    data = inventory()
    model = cp.CpModel()
    columns = []
    Y,Z = [],[]
    def var(name):
        return model.new_int_var(-500,500,name)
    for item,options in zip(data,choices,strict=True):
        ix = str(item['id'])
        if not options:
            raise ValueError('Empty candidate list')
        y,z,h,d,w = [model.new_int_var_from_domain(cp.Domain.from_values(sorted(set(values))),key+ix)
                     for key,values in zip('yzhdw',zip(*options),strict=True)]
        model.add_allowed_assignments([y,z,h,d,w],options)
        Y.append(model.new_interval_var(y,h,var('endY'+ix),'Y'+ix))
        Z.append(model.new_interval_var(z,d,var('endZ'+ix),'Z'+ix))
        columns.append((y,z,h,d,w))
    model.add_no_overlap_2d(Y,Z)
    # Break the symmetry of identical paired rows.
    model.add(columns[5][0]*1000+columns[5][1]<columns[6][0]*1000+columns[6][1])
    weights = [round(v['kg']*1000) for v in data]
    for idx,(lo,hi) in enumerate([vertical,target]):
        centre = sum(v*(2*col[idx]+col[idx+2]) for v,col in zip(weights,columns,strict=True))
        model.add(centre>=2*lo*sum(weights))
        model.add(centre<=2*hi*sum(weights))
    if reason:=model.validate():
        raise ValueError(reason)
    solver = cp.CpSolver()
    solver.parameters.max_time_in_seconds = seconds or PLAN['seconds']
    solver.parameters.num_search_workers = PLAN['workers']
    solver.parameters.random_seed = 0
    status = solver.solve(model)
    out = dict(margin=margin,target=target,vertical=vertical,counts=list(map(len,choices)),
               status=solver.status_name(status),branches=solver.num_branches)
    if status in (cp.FEASIBLE,cp.OPTIMAL):
        out['bands'] = [[solver.value(x) for x in row] for row in columns]
    return out


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--margin',type=int,default=0)
    parser.add_argument('--target',type=int,nargs=2,default=[-8,5])
    parser.add_argument('--vertical',type=int,nargs=2,default=[0,150])
    args = parser.parse_args()
    args.folder.mkdir(parents=True,exist_ok=False)
    before = hashes()
    maps = grids()
    options = candidates(maps,args.margin)
    print('Candidate counts',list(map(len,options)),flush=True)
    result = search(options,args.margin,args.target,args.vertical)
    if before!=hashes():
        raise ValueError('Inputs changed')
    (args.folder/'search.json').write_text(json.dumps(dict(sources=before,result=result)),encoding='utf-8')
    print(result)
