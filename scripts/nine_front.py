"""Freeze a second position from the rear mass sensitivity. Check both in full scenes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_groups as groups

b,path = groups.b,groups.b.path
ROOT,read,require = b.ROOT,b.read,b.require
OUTPUT = 'project/nine-front.json'
JS = 'scripts/nine_front.js'


def sources():
    d = read(groups.OUTPUT)
    require(d['sources']==groups.sources(),'Recheck group screen')
    files = (groups.OUTPUT,JS,'scripts/nine_front.py')
    return {**d['sources'],**{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files}}


def choice(info,candidate):
    require((candidate['mode'],candidate['code'])==('flat','FBBBF'),'Reconsider alternatives')
    mass = groups.WEIGHTS['power']+2*groups.WEIGHTS['brake']
    rear = info['remainingUpperKg']
    allowances = [(r['highMm']-r['rearMm'])*info['boxKg']/rear for r in candidate['cases']]
    gaps = [info['planesMm'][r['shape']]-v for r,v in zip(candidate['cases'],allowances)]
    need = max(gaps)*rear/mass
    require(need>0,'No second position needed')
    return dict(frontKg=mass,maxRearMm=min(allowances),shiftRequiredMm=need,extraMm=ceil(need/5)*5)


def geometry(extra):
    def worker(p):
        payload = json.dumps(dict(id=p,extra=extra))
        row = json.loads(subprocess.check_output(['node',JS],input=payload,text=True,cwd=ROOT,timeout=90))
        require(len(row['rows'])==len({(r['pose'],r['n']) for r in row['rows']})==34 and
                all(len(r['checks'])==2 for r in row['rows']),'Missing poses')
        return p,row
    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(pool.map(worker,groups.around.IDS,timeout=180))


def verify(data,info,tests,candidate,settings):
    shapes = path.pitch.floor.shapes()
    original = path.prior.hold.reference()[:3]
    changes = []
    for i,mm in enumerate([0,settings['extraMm']]):
        hits = {(p,r['pose']) for p,row in data.items() for r in row['rows'] if any(r['checks'][i].values())}
        witnesses = [dict(shape=p,pose=r['pose'],mesh=r['n'],**r['checks'][i])
                     for p,row in data.items() for r in row['rows'] if any(r['checks'][i].values())]
        if not i:
            require(not hits,'Lost reference clearance')
        changes.append(dict(extraMm=mm,affected=len(hits),witnesses=witnesses,byShape={p:sum(name==p for name,q in hits)
                            for p in data if any(name==p for name,q in hits)},cases=[]))
    with path.h.run.replay.inputs() as dirs:
        for kg in (60,90,120):
            cfg = path.h.config(dirs['reference'],kg,.001)
            dyn,state,eyes,_ = path.h.run.inputs.adapt(*original,cfg)
            scene = replace(dyn.i22b,wall_stiffness_n_per_m=dyn.i22b.wall_stiffness_n_per_m*path.base.PLAN['ratio'])
            R = path.pitch.floor.frame.registration(kg)[0]
            for mode,p,base,height,lo,hi,low,high in tests:
                if mode!='flat' or base.kg!=kg:
                    continue
                ref, = [r for r in candidate['cases'] if (r['shape'],r['kg'])==(p,kg)]
                feet = np.array(shapes[p]['dense'])/1000
                for i,change in enumerate(changes):
                    items = data[p]['groups'][i]
                    x,y,z = groups.centre(items)
                    expected = ref['rearMm']-change['extraMm']*settings['frontKg']/info['boxKg']
                    require(abs(z+expected)<1e-7 and abs(y-info['layouts']['flat']['heightMm'])<1e-7,
                            'Mass shift mismatch')
                    solutions = {}
                    delta = ref['sensitivityMm']
                    for label,off in zip(groups.SCENARIOS,(0,delta,-delta),strict=True):
                        effective = -z+off
                        if effective<low or effective>high:
                            continue
                        sol = groups.equilibrium(base,height,lo,hi,effective,items)
                        model = b.placed(base,height,effective,info['boxKg'])
                        q = model.solve(sol['lower'],1.,b.edge(sol['lower'],model))
                        err = path.validate(b.kernel(scene,model),state,eyes,feet,R,q,1.)
                        solutions[label] = dict(**sol,linear=err[0],angular=err[1])
                    if not i:
                        require(ref['solutions']=={k:{field:v[field] for field in ('weakPct','wallMm','lower','upper')}
                                                   for k,v in solutions.items()},'Changed group controls')
                    change['cases'].append(dict(kg=kg,shape=p,rearMm=-z,solutions=solutions))
    for change in changes:
        rows = change['cases']
        require(len(rows)==9,'Missing cases')
        change['balanced'] = {k:sum(k in r['solutions'] for r in rows) for k in groups.SCENARIOS}
        change['minWallMm'] = min(v['wallMm'] for r in rows for v in r['solutions'].values())
        change['minSharePct'] = min(v['weakPct'] for r in rows for v in r['solutions'].values())
    return changes


def report():
    pin = sources()
    info,tests = groups.prepare()
    candidate, = read(groups.OUTPUT)['selected']
    settings = choice(info,candidate)
    data = geometry(settings['extraMm'])
    results = verify(data,info,tests,candidate,settings)
    require(pin==sources(),'Changed sources')
    return dict(sources=pin,settings=settings,results=results,recordedClearance=None,
                fitVerified=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(result+'\n')
