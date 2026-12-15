"""Recheck the lowest worst count without the fixed-length restriction."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_bend_replay as replay

b,screen,require = replay.b,replay.screen,replay.require
OUTPUT = 'project/nine-bend-trade.json'


def sources():
    k = 'scripts/nine_bend_trade.py'
    return {**replay.sources(),k:sha256((b.ROOT/k).read_bytes()).hexdigest()}


def report(folder):
    pin = sources()
    candidates = b.read(screen.OUTPUT)['options']
    best = min(candidates,key=lambda x:(x['peak'],sum(x['combined']),x['maxChangeMm']))
    require(best['minChangeMm']>0,'Same budget as baseline')
    coverage,rows = replay.study.read(folder)
    eyes,ends,groups,radius = replay.prior.inputs()
    require(replay.cases.augment(groups)==coverage,'Changed coverage')
    controls = b.read(replay.prior.OUTPUT)['rows']
    def evaluate(job):
        trial,geometry,row = job
        payload = dict(trial=trial,kg=row['kg'],id=row['shape'],radius=radius,groups=screen.matched(row,groups))
        raw = subprocess.check_output(['node',replay.JS],cwd=b.ROOT,timeout=360,
                     input=json.dumps(payload,allow_nan=False,separators=(',',':')).encode())
        return dict(json.loads(raw),geometry=geometry)
    jobs = []
    for case in replay.prior.d.prepare():
        shape,base = case[:2]
        row, = [r for r in rows if (r['shape'],r['kg'])==(shape,base.kg)]
        ref, = [r['info'][-1] for r in controls if (r['shape'],r['kg'])==(shape,base.kg)]
        info,trial = replay.refit(case,eyes,ends,best['via'])
        change = info['lengthMm']-ref['lengthMm']
        require(best['minChangeMm']-1e-6<=change<=best['maxChangeMm']+1e-6,'Length mismatch')
        jobs.append((trial,info,row))
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(evaluate,jobs))
    totals = replay.summarize(results)
    require(len(results)==9 and pin==sources(),'Incomplete replay')
    return dict(sources=pin,results=results,totals=totals,via=best['via'],gearKg=30,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--grip',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report(args.grip)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
    print(data['totals']['second']['both'])
