"""Check how signed error in the reported sole coordinate changes predicted balance."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_bias_cases as cases

s,b,f,require = cases.s,cases.b,cases.f,cases.require
GRID = tuple(i/2 for i in range(-24,33))


def sources():
    k = 'scripts/nine_bias_sweep.py'
    return {**cases.sources(),k:sha256((b.ROOT/k).read_bytes()).hexdigest()}


def reference(pair,row):
    record, = [a for a in b.read(cases.recovery.OUTPUT)['pairs']
               if (a['kg'],a['shape'],a['variant'])==(pair['kg'],pair['shape'],pair['name'])]
    run, = [x for x in record['runs'] if x['dt']==row['dt']]
    return run


def abridge(roots):
    return [dict(mode=x['pose']['mode'],rows=x['rowsLoaded'],reasons=x['reasons'],
                 tiltDeg=x['tiltDeg'],paidMm=x['paidMm']) for x in roots]


def assess(coarse,fine):
    same = len(coarse)==len(fine) and all(
        abs(a['tiltDeg']-b['tiltDeg'])<1e-8 and abs(a['paidMm']-b['paidMm'])<1e-7
        and all(a[k]==b[k] for k in ('mode','rows','reasons'))
        for a,b in zip(coarse,fine))
    if not same:
        return dict(state='unresolved',roots=fine,coarse=coarse,selected=None)
    ok = [i for i,x in enumerate(fine) if not x['reasons']]
    state = ('ambiguous' if len(ok)>1 else 'missing') if len(ok)!=1 else fine[ok[0]]['mode']
    return dict(state=state,roots=fine,selected=ok[0] if len(ok)==1 else None)


def sweep(args):
    pair,row = args
    job = s.case(pair,row)
    cfg,m,_,_ = f.geometry(job)
    reading = reference(pair,row)['observation']
    samples = []
    for bias in GRID:
        z = reading['location']+bias/1000
        record = assess(*(abridge(s.solve(m,cfg,z,step)) for step in (.01,.005)))
        if bias==0:
            target = record['roots'][record['selected']]['paidMm']
            require(abs(target-reading['estimateMm'])<1e-7,'Changed reference estimate')
        samples.append(dict(biasMm=bias,**record))
    print(job,[(r['biasMm'],r['state']) for i,r in enumerate(samples)
               if i==0 or samples[i-1]['state']!=r['state']],flush=True)
    return dict(kg=pair['kg'],shape=pair['shape'],variant=pair['name'],dt=row['dt'],
                locationM=reading['location'],samples=samples)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    pin = sources()
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(sweep,s.baselines(),timeout=600))
    require(pin==sources(),'Inputs changed')
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(dict(sources=pin,rows=rows),stream,allow_nan=False)
        stream.write('\n')
