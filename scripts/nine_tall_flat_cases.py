"""Diagnostic replay only: inspect the flat equilibrium rejected by the wall gate."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from math import degrees
from pathlib import Path
from unittest.mock import patch

from scripts import nine_tall_motion as prior

cases, read, ROOT, require = prior.cases, prior.read, prior.ROOT, prior.require
study = cases.study
STOP = 'No unique final equilibrium'


def sources():
    pin = prior.sources()
    require(pin==read(prior.OUTPUT)['sources'],'Changed tall runs')
    return {**pin,**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                     for k in (prior.OUTPUT,'scripts/nine_tall_flat_cases.py')}}


def choose(reading):
    roots = study.inv.feasible(reading['roots'])
    require(reading['mode']=='stick' and reading['loadN']>0 and len(roots)==1
            and roots[0]['wallN']>0,'Missing strict reading')
    targets = reading['targets']
    require(sorted(t['pose']['mode'] for t in targets)==['flat','rear']
            and all(t['reasons']==['off wall'] and t['rowsLoaded']==0
                    and t['pose']['ground']>0 and not any(t['pose']['rows']) for t in targets),
            'Different equilibrium rejection')
    return next(t for t in targets if t['pose']['mode']=='flat')


def run(args):
    folder,dt,ref,baseline = args
    strict = cases.filename(baseline/'120','revised',dt).read_bytes()
    old, = [r for r in read(prior.OUTPUT)['rows'] if r['kg']==120 and r['dt']==dt]
    require(sha256(strict).hexdigest()==old['rawHash'] and old['summary']['stop']==STOP,
            'Different control')
    before = json.loads(strict)
    original, advance = study.target, study.r.floor.advance
    observed = []
    tick = -round(12/dt)-1
    def target(method,m,cfg,obs):
        try:
            original(method,m,cfg,obs)
        except study.NoEstimate as exc:
            require(str(exc)==STOP and method=='pitch' and tick==round(22/dt)+1
                    and json.loads(json.dumps(obs))==old['reading'],'Changed strict reading')
            obs['estimateMm'] = choose(obs)['paidMm']
            return
        raise ValueError('Unexpected strict acceptance')
    def capture(ctx,m,q,v,paid,speed,step,mu):
        nonlocal tick
        out,r = advance(ctx,m,q,v,paid,speed,step,mu)
        if tick>=round(22/dt):
            observed.append(dict(s=tick*dt,mode=r['mode'],floorN=r['floor'],wallN=r['wall'],
                                 tiltDeg=degrees(q[2]-m.flat),rearN=r['rear'],frontN=r['front'],
                                 rateRadS=float(v[2])))
        tick += 1
        return out,r
    with patch.object(study,'target',target),patch.object(study.r.floor,'advance',capture):
        cases.run((folder/'120',120,dt,ref))
    after = read(cases.filename(folder/'120','revised',dt))
    require(all(before[k]==after[k] for k in ('ascent','body','target','order','planeMm','stepMm'))
            and len(before['rotationRad'])==round(22/dt)+1
            and after['rotationRad'][:len(before['rotationRad'])]==before['rotationRad']
            and [e for e in after['result']['events'] if e['s']<=22]==old['events'],
            'Unmatched prefix')
    with (folder/f'post-{round(dt*1e6)}.json').open('x',encoding='utf8') as stream:
        json.dump(observed,stream,allow_nan=False,separators=(',',':'))


def generate(folder,baseline):
    pin = sources()
    ref, = [r for r in read(cases.static.OUTPUT)['rows'] if r['kg']==120 and r['case']=='revised']
    folder.mkdir()
    (folder/'120').mkdir()
    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(run,[(folder,dt,ref,baseline) for dt in cases.STEPS],timeout=900))
    require(pin==sources(),'Changed solver')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--baseline',type=Path,required=True)
    args = parser.parse_args()
    generate(args.folder,args.baseline)
