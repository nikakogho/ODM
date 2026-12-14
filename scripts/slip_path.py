"""Compare free, sticking and sliding equilibrium paths over increasing virtual support."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from math import degrees
from pathlib import Path

import numpy as np

from scripts import sole_slip as slip

path,offset = slip.path,slip.offset
read,ROOT,require = path.read,path.ROOT,path.require
OUTPUT = 'project/slip-path.json'
FRICTION = (0.,.05,.1,.3,.6)
STEPS = (200,1000)


def sources():
    require(offset.sources()==read(offset.OUTPUT)['sources'],'Changed earlier comparison')
    return {**offset.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (offset.OUTPUT,'scripts/sole_slip.py','scripts/slip_path.py')}}


def intervals(values):
    result = []
    for i,v in enumerate(values):
        if result and v==result[-1][0]:
            result[-1][2] = i
        else:
            result.append([v,i,i])
    return result


def summary(m,rows):
    steps = len(rows)-1
    ds = np.array([r['delta'] for r in rows])*1000
    change = np.array([r['s']-rows[0]['s'] for r in rows])*1000
    np.testing.assert_allclose(change,ds.cumsum(),rtol=0,atol=1e-8)
    shares = [offset.share(r)>=.10 for r in rows]
    wall = [float(min(r['rows']))>1e-6 for r in rows]
    angles = np.array([[degrees(r['lower']-m.flat),degrees(r['upper'])] for r in rows])
    require(max(abs(rows[0]['horizontal']),sum(rows[0]['rows']),abs(rows[-1]['horizontal']),
                rows[-1]['ground'])<slip.FORCE_TOL,'Unbalanced endpoint')
    require(abs(rows[-1]['s']-slip.location(m,m.balance(1.)))<1e-8,'Different terminal position')
    work = sum(r['delta']*r['horizontal'] for r in rows)
    require(work<=1e-8,'Floor added energy')
    return dict(steps=steps,regimes=intervals([r['direction'] for r in rows]),
                pivots=intervals([r['mode'] for r in rows]),both=intervals(wall),split=intervals(shares),
                firstSlip=next(i for i,r in enumerate(rows) if r['direction'])/steps,
                sustainedSplit=(1+max(i for i,v in enumerate(shares) if not v))/steps if shares[-1] else None,
                netMm=float(change[-1]),backMm=float(-ds[ds<0].sum()),forwardMm=float(ds[ds>0].sum()),
                maxStepMm=float(abs(ds).max()),maxStepDeg=float(abs(np.diff(angles,axis=0)).max()),
                peakHorizontalN=max(abs(r['horizontal']) for r in rows),incrementalWorkJ=work)


def case(args):
    ref,mu = args
    m = path.pitch.Model(**ref['model'])
    coarse,fine = [list(slip.solve(m,mu,n)) for n in STEPS]
    if mu==0:
        for v in ref['samples']:
            r = coarse[v['i']]
            require(abs(r['z']*1000-v['comZmm'])<1e-6 and abs(r['y']*1000-v['comYmm'])<1e-6
                    and abs(degrees(r['upper'])-v['upperDeg'])<1e-6,'Free comparison changed')
    a,b = summary(m,coarse),summary(m,fine)
    differences = [abs(x['s']-y['s'])*1000 for x,y in zip(coarse,fine[::5],strict=True)]
    # Include both endpoints and sample more densely near the final contact switch.
    indices = sorted(set(range(0,1001,25))|set(range(950,1001,5)))
    return dict(kg=m.kg,profile=ref['profile'],mu=mu,coarse=a,fine=b,maxDifferenceMm=max(differences),
                trace=[[i,round(1000*(fine[i]['s']-fine[0]['s']),6)] for i in indices])


def report():
    identity = sources()
    refs = read(path.OUTPUT)['cases']
    require(len(refs)==9 and STEPS==(path.STEPS,offset.FINE),'Different comparison grid')
    with ProcessPoolExecutor(max_workers=5) as pool:
        cases = list(pool.map(case,[(r,mu) for r in refs for mu in FRICTION],timeout=600))
    require(identity==sources(),'Changed sources')
    return dict(sources=identity,friction=FRICTION,steps=STEPS,cases=cases)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
