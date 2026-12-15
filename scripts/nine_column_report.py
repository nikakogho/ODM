"""Recalculate full-support equilibrium after changing the front stack height."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import nine_column as column, nine_groups as groups, nine_front as front

b,path = groups.b,groups.b.path
ROOT,read,require = b.ROOT,b.read,b.require
OUTPUT = 'project/nine-column.json'


def sources():
    return {**column.sources(),'scripts/nine_column_report.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def balance(layouts):
    info,tests = groups.prepare()
    prior = read(front.OUTPUT)['results'][0]
    shapes = path.pitch.floor.shapes()
    original = path.prior.hold.reference()[:3]
    cases = {key:[] for key in column.KEYS}
    with path.h.run.replay.inputs() as dirs:
        for kg in (60,90,120):
            cfg = path.h.config(dirs['reference'],kg,.001)
            dyn,state,eyes,_ = path.h.run.inputs.adapt(*original,cfg)
            scene = replace(dyn.i22b,wall_stiffness_n_per_m=dyn.i22b.wall_stiffness_n_per_m*path.base.PLAN['ratio'])
            R = path.pitch.floor.frame.registration(kg)[0]
            for mode,p,base,_,lo,hi,_,_ in tests:
                if mode!='flat' or base.kg!=kg:
                    continue
                ref, = [r for r in prior['cases'] if (r['shape'],r['kg'])==(p,kg)]
                feet = np.array(shapes[p]['dense'])/1000
                for key,items in layouts[p].items():
                    x,y,z = groups.centre(items)
                    require(not groups.around.overlaps(items) and abs(z+ref['rearMm'])<1e-7,
                            'Changed rear depth or box overlaps')
                    mass = info['boxKg']
                    height = (base.upper[0]*(base.upperMass-mass)+mass*y*.001)/base.upperMass
                    low,high = [b.boundary(base,a,height,mass) for a in (hi,lo)]
                    delta = info['remainingUpperKg']*info['planesMm'][p]/mass
                    solutions = {}
                    for label,off in zip(groups.SCENARIOS,(0,delta,-delta),strict=True):
                        effective = -z+off
                        if not low<=effective<=high:
                            continue
                        sol = groups.equilibrium(base,height,lo,hi,effective,items)
                        model = b.placed(base,height,effective,mass)
                        q = model.solve(sol['lower'],1.,b.edge(sol['lower'],model))
                        err = path.validate(b.kernel(scene,model),state,eyes,feet,R,q,1.)
                        solutions[label] = dict(**sol,linear=err[0],angular=err[1])
                    if key=='base':
                        require(solutions==ref['solutions'],'Changed split control')
                    cases[key].append(dict(kg=kg,shape=p,boxHeightMm=y,solutions=solutions))
    result = {}
    for key,rows in cases.items():
        require(len(rows)==9,'Missing balance cases')
        checks = [s for r in rows for s in r['solutions'].values()]
        result[key] = dict(balanced={k:sum(k in r['solutions'] for r in rows) for k in groups.SCENARIOS},
                           minWallMm=min((s['wallMm'] for s in checks),default=None),
                           minSharePct=min((s['weakPct'] for s in checks),default=None),
                           maxError=max((max(s['linear'],s['angular']) for s in checks),default=None),
                           heightMm=rows[0]['boxHeightMm'],cases=rows)
    return result


def report():
    pin = sources()
    layouts,counts,spans = column.collect()
    tests = balance(layouts)
    for key,r in tests.items():
        r['reference'] = counts['reference'][key]['affected']
        r['oldHits'] = sum(v[key]['affected'] for k,v in counts.items() if k!='reference')
    limits = {k:{p:{str(n):a[p,n] for n in column.GRIDS} for p in column.IDS} for k,a in spans.items()}
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,poses=counts,summary=tests,spans=limits,newCrossings=None,
                loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(result+'\n')
