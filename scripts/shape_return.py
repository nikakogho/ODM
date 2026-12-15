"""Compare the two virtual returns using the outer sole geometries."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import second_reading as second, shape_climb as shapes

study = second.study
ROOT,read,require = second.ROOT,second.read,second.require
OUTPUT = 'project/shape-return.json'


def sources():
    require(second.sources()==read(second.OUTPUT)['sources'],'Changed middle return')
    require(shapes.sources()==read(shapes.OUTPUT)['sources'],'Changed ascent')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            ('scripts/shape_return.py',shapes.OUTPUT,second.OUTPUT,study.OUTPUT)}


def run(job):
    kg,profile,dt,method = job
    require(method in ('sample','second') and kg in (60,120) and profile in ('short','tall'),
            'Missing control')
    schedule,advance = study.replay.schedule,study.floor.advance
    targets,samples,pause = [],[],[]
    tick = 0

    def observe(ctx,m,q,v,paid,speed,step,mu):
        nonlocal tick
        out,r = advance(ctx,m,q,v,paid,speed,step,mu)
        t = tick*step
        require(step==dt,'Step changed')
        if t==22 or (method=='second' and t==second.SECOND):
            a = ctx[0].i21.a5b
            target = float(study.estimate(paid,r['pull'],a.drive.tail_tension_n,a.cable))
            targets.append(target)
            samples.append(dict(s=t,paidMm=paid*1000,pullN=r['pull'],speed=speed,
                                targetMm=target*1000,loadN=r['floor']))
        if t>=23:
            pause.append((r['pull'],r['floor'],r['wall'],speed))
        tick += 1
        return out,r

    def command(t,start,match):
        if t<=22:
            return schedule(t,start,match)
        if method=='sample':
            return study.finish(t,match,targets[0])
        return second.corrected(study.finish,t,match,targets[0],
                                targets[1] if len(targets)==2 else None)

    # Use this drawing's own saved ascent for all 481 checks in floor_return.
    # Only the reference file and last two seconds of the request differ.
    with patch.object(study.replay.previous,'OUTPUT',shapes.OUTPUT), \
         patch.object(study.replay,'schedule',command),patch.object(study.floor,'advance',observe):
        result = study.checks.run((kg,profile,dt))
    start = result['trace'][0]['loadN']
    result.update(method=method,samples=samples,initialLoadN=start,pause=None)
    if pause:
        result['pause'] = dict(count=len(pause),minPullN=min(x[0] for x in pause),
            maxPullN=max(x[0] for x in pause),maxLoadErrorN=max(abs(x[1]-start) for x in pause),
            maxSpeed=max(abs(x[3]) for x in pause),minWallN=min(x[2] for x in pause))
    return result


def report(kg,cache=None):
    pin = sources()
    jobs = [(kg,p,dt,method) for dt in reversed(study.replay.timed.STEPS)
            for p in ('short','tall') for method in ('sample','second')]
    if cache:
        cache.mkdir(parents=True,exist_ok=False)
    saved = {}
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        futures = {pool.submit(run,job):i for i,job in enumerate(jobs)}
        for fut in as_completed(futures,timeout=600):
            i = futures[fut]
            saved[i] = fut.result()
            if cache:
                with (cache/f'case-{i}.json').open('x',encoding='utf8') as f:
                    json.dump(dict(sources=pin,run=saved[i]),f,allow_nan=False)
            print(jobs[i],saved[i]['end'],saved[i]['stop'],flush=True)
    runs = [saved[i] for i in range(len(jobs))]
    for a,b in zip(runs[::2],runs[1::2],strict=True):
        require([x for x in a['trace'] if x['s']<=second.SECOND]==
                [x for x in b['trace'] if x['s']<=second.SECOND]
                and a['samples'][:1]==b['samples'][:1],'Different approach')
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,runs=runs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--kg',type=int,choices=[60,120],default=120)
    parser.add_argument('--cache',type=Path,help='Keep each completed case in a fresh folder')
    args = parser.parse_args()
    result = report(args.kg,args.cache)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
