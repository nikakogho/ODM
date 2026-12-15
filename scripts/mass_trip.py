"""Use one middle drawing for each virtual wearer mass, without the other drawings' endpoints."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import shared_trip as prior

climb,read,ROOT,require = prior.climb,prior.read,prior.ROOT,prior.require
landing = prior.landing
MIDDLE = prior.pickup.shapes.prior.OUTPUT
OUTPUT = 'project/mass-trip.json'


def sources():
    require(prior.sources()==read(prior.OUTPUT)['sources'],'Changed shared trip')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            ('scripts/mass_trip.py',prior.OUTPUT,MIDDLE,landing.OUTPUT,'project/shape-return-light.json')}


def reference(kg):
    rows = [r for r in read(MIDDLE)['runs'] if r['kg']==kg and r['profile']=='middle']
    require(len(rows)==2 and {r['dt'] for r in rows}==set(climb.timed.STEPS),'Missing reference')
    values = {r['trace'][60]['requestMm'] for r in rows}
    require(len(values)==1 and all(r['trace'][60]['s']==1.5 for r in rows),'Different references')
    return values.pop()


def run(job):
    kg,profile,dt = job
    mm = reference(kg)

    def initial(k,p):
        require((k,p)==(kg,profile),'Changed case')
        return prior.balanced(k,p,mm)

    with patch.object(climb,'initial',initial):
        ascent = climb.run(job)
        result = None
        if not ascent['stop'] and ascent['end']==12:
            def lookup(name):
                require(name==landing.shapes.OUTPUT,'Unexpected reference')
                return dict(runs=[ascent])

            with patch.object(landing.study.replay,'read',lookup):
                result = landing.run((kg,profile,dt,'second'))
    return dict(referenceMm=mm,ascent=ascent,trip=result)


def report(cache):
    pin = sources()
    earlier = read(prior.OUTPUT)['cases']
    jobs = [(r['kg'],r['profile'],r['dt']) for r in (x['ascent'] for x in earlier)]
    if cache:
        cache.mkdir(parents=True,exist_ok=False)
    saved = {}
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        futures = {pool.submit(run,job):i for i,job in enumerate(jobs)}
        for fut in as_completed(futures,timeout=600):
            i = futures[fut]
            case = saved[i] = fut.result()
            if cache:
                with (cache/f'case-{i}.json').open('x',encoding='utf8') as f:
                    json.dump(dict(sources=pin,case=case),f,allow_nan=False)
            require(case['ascent']['trace'][0]==earlier[i]['ascent']['trace'][0],'Changed start')
            last = case['trip'] or case['ascent']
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
