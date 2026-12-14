"""Keep the failed edge examples. Recheck positions further inside the surviving sets."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scripts import front_examples as ex

OUTPUT = 'project/front-recheck.json'


def sources():
    return {**ex.sources(),**{k:sha256((ex.ROOT/k).read_bytes()).hexdigest()
            for k in (ex.OUTPUT,'scripts/front_recheck.py')}}


def choose(motors,electronics):
    m,ms = ex.erosion(motors,[63,100,63])
    e,es = ex.erosion(electronics,[60,100,100])
    single = e[es>=3]
    low = single[single[:,1]<=single[:,1].max()-102]
    a = low[np.argmax(low[:,2])]
    high = single[single[:,1]>=a[1]+102]
    b = high[np.argmax(high[:,2])]
    cases = []
    for x in (62,63,64,65):
        pool = m[(m[:,0]==x)&(ms==max(ms[m[:,0]==x]))]
        for which in ('deepest','middle'):
            central = np.median(pool,axis=0)
            if which=='deepest':
                central[2] = pool[:,2].max()
            motor = min(pool,key=lambda v:abs(v[2]-central[2])*100+abs(v[1]-central[1]))
            items = deepcopy(ex.layout.read(ex.OUTPUT)['cases'][0]['items'])
            for i,v in ((0,motor*[-1,1,1]),(1,motor),(9,b),(10,a)):
                items[i]['centre'] = v.tolist()
            if not any(c['items']==items for c in cases):
                cases.append(dict(x=x,method=which,items=items))
    return cases


def report():
    before = sources()
    cases = choose(*ex.surviving())
    for case in cases:
        case['gap'] = case['x']-61.5
        case['margin'] = case.pop('method')
    ex.replay(cases)
    limits = ex.layout.read(ex.BASE)['limits']
    for case in cases:
        case['properties'] = [ex.cargo.properties(case['items'],j) for j in (0,1)]
        for p in case['properties']:
            p['excluded'] = sum(p['bestMm']<v['minDepthMm'] for v in limits)
    if sources()!=before:
        raise ValueError('Changed inputs')
    return dict(sources=before,cases=cases)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,indent=2,allow_nan=False),file=stream)
