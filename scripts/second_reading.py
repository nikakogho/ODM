"""Give the virtual return one more observation before the last pause."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import heavy_return as prior

study = prior.study
ROOT,read,require = prior.ROOT,prior.read,prior.require
OUTPUT = 'project/second-reading.json'
SECOND = 22.8


def sources():
    require(prior.sources()==read(prior.OUTPUT)['sources'],'Changed control')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            ('scripts/second_reading.py',study.OUTPUT,prior.OUTPUT)}


def corrected(finish,t,match,target,updated):
    length,speed = finish(t,match,target)
    if t<=SECOND:
        return length,speed
    require(updated is not None,'Missing second reading')
    # Superpose a smooth endpoint change. Both derivatives vanish at the join.
    width = 23-SECOND
    offset,rate = finish(22+(t-SECOND)/width,0.,updated-target)
    return length+offset,speed+rate/width


def run(job):
    kg,dt = job
    tick = 0
    updated = None
    sample = {}
    advance,finish = study.floor.advance,study.finish

    def observe(ctx,m,q,v,paid,speed,step,mu):
        nonlocal tick,updated
        out,r = advance(ctx,m,q,v,paid,speed,step,mu)
        if tick==round(SECOND/dt):
            require(tick*step==SECOND,'Reading outside time grid')
            a = ctx[0].i21.a5b
            updated = float(study.estimate(paid,r['pull'],a.drive.tail_tension_n,a.cable))
            sample.update(s=tick*step,paidMm=paid*1000,pullN=r['pull'],speed=speed)
        tick += 1
        return out,r

    def command(t,match,target):
        return corrected(finish,t,match,target,updated)

    with patch.object(study.floor,'advance',observe),patch.object(study,'finish',command):
        result = study.run((kg,dt,'sample'))
    base, = [r for r in read(study.OUTPUT)['runs'] if (r['kg'],r['dt'],r['method'])==(kg,dt,'sample')]
    prefix = [row for row in base['trace'] if row['s']<=SECOND]
    require(len(prefix)==229 and result['trace'][:len(prefix)]==prefix
            and result['sample']==base['sample'] and result['targetMm']==base['targetMm'],
            'Changed single-reading approach')
    result.update(method='second',second=sample,firstTargetMm=result['targetMm'],
                  targetMm=None if updated is None else updated*1000)
    return result


def report():
    pin = sources()
    jobs = [(kg,dt) for dt in study.replay.timed.STEPS for kg in (120,90,60)]
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        runs = list(pool.map(run,jobs,timeout=600))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,runs=runs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
