"""Carry a common relative transfer through an unoccupied virtual round trip."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import shape_return as landing, shared_pickup as pickup

climb,read,ROOT,require = pickup.climb,pickup.read,pickup.ROOT,pickup.require
OUTPUT = 'project/shared-trip.json'


def sources():
    require(pickup.sources()==read(pickup.OUTPUT)['sources'],'Changed pickup')
    require(landing.sources()==read(landing.OUTPUT)['sources']==
            read('project/shape-return-light.json')['sources'],'Changed comparison')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            ('scripts/shared_trip.py',pickup.OUTPUT,landing.OUTPUT,'project/shape-return-light.json')}


def balanced(kg,profile,mm):
    # Same balancing solve as the prior climb, with no per-case endpoint lookup.
    timed = climb.timed
    original = timed.path.prior.hold.reference()[:3]
    shape = timed.path.pitch.floor.shapes()[profile]
    model = next(r['model'] for r in read(timed.path.OUTPUT)['cases']
                 if r['kg']==kg and r['profile']==profile)
    m = timed.path.pitch.Model(**model)
    with timed.h.run.replay.inputs() as dirs:
        cfg = timed.h.config(dirs['reference'],kg,.001)
    ctx = climb.floor.kernel.experiment(original,cfg,kg,shape)
    _,start = climb.drive.standing(m,cfg,ctx[0].i21.a5b.drive.tail_tension_n)
    return ctx,m,cfg,start-mm/1000


def run(job):
    kg,profile,dt = job
    controls = read(pickup.OUTPUT)
    ref, = [r for r in controls['runs'] if (r['kg'],r['profile'],r['dt'])==job]

    def initial(k,p):
        return balanced(k,p,controls['referenceMm'])

    with patch.object(climb,'initial',initial):
        ascent = climb.run(job)
        require(ascent['trace'][:121]==ref['trace'],'Initial transfer changed')
        if ascent['stop'] or ascent['end']!=12:
            return dict(ascent=ascent,trip=None)

        def lookup(name):
            # Replace only the independent ascent used to check the climb.
            require(name==landing.shapes.OUTPUT,'Unexpected reference')
            return dict(runs=[ascent])

        with patch.object(landing.study.replay,'read',lookup):
            result = landing.run((kg,profile,dt,'second'))
    return dict(ascent=ascent,trip=result)


def report(cache):
    pin = sources()
    jobs = [(kg,p,dt) for dt in reversed(climb.timed.STEPS)
            for kg in (60,120) for p in ('short','tall')]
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
                    json.dump(dict(sources=pin,case=saved[i]),f,allow_nan=False)
            last = saved[i]['trip'] or saved[i]['ascent']
            print(jobs[i],last['end'],last['stop'],flush=True)
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,cases=[saved[i] for i in range(len(jobs))])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--cache',type=Path)
    args = parser.parse_args()
    result = report(args.cache)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
