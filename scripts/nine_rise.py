"""Check the earlier half-metre virtual command on two contrasting cases and both paths."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_hold as h

slow = h.p.h.line.slower
run,base,b,require = slow.run,slow.trial.base,h.b,h.require
OUTPUT = 'project/nine-rise.json'


def sources():
    pin = h.sources()
    holds = b.read(h.OUTPUT)
    require(pin==holds['sources'] and holds['passed'],'Check starting balances first')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (h.OUTPUT,'scripts/nine_rise.py')}}


def selection():
    return [r for r in b.read(h.OUTPUT)['rows']
            if r['dt']==h.STEP and (r['shape'],r['kg']) in h.CORNERS]


def mode(row):
    return row['shape']+('-direct' if row['branch']==0 else '-near')


def with_tips(row):
    # Both the kernel hook and the independent reconstruction read the old tips.
    # Substitute the same physical points expressed in the new lower body frame.
    original = run.READ
    def read(path):
        data = original(path)
        if path==run.entry.mid.source.OUTPUT:
            return dict(data,meanTips=row['tips'])
        return data
    return read


def execute(job):
    folder,row,dt = job
    saved = []
    original = h.entry.batch
    def capture(*args):
        result = original(*args)
        saved.append(result['samples'][-1])
        return result
    with patch.object(h.entry,'batch',capture):
        (dyn,state,eyes,init),check = h.prepare((row['shape'],row['kg'],row['branch'],row['dt']))
    require(json.loads(json.dumps(check))==row and dyn.commanded_rise_m==.5,'Changed hold')
    sample, = saved
    prepared = (replace(dyn,cruise_speed_m_per_s=slow.trial.SPEED),state,eyes,init)
    with patch.object(run,'prepare',return_value=(prepared,dict(row,samples=[sample]))), \
         patch.object(run,'READ',with_tips(row)):
        result = run.run((folder,mode(row),row['kg'],dt))
    return result['passed']


def report(folder):
    pin = sources()
    require(b.read(folder/'identity.json')==pin,'Changed ascent source')
    pairs = []
    for row in selection():
        name,kg = mode(row), row['kg']
        # Also compare instantaneous wall forces with the original static solution.
        ready = dict(row,mode=name,variant='both',samples=[[0,*row['staticRowsN']]])
        with patch.object(base,'READ',with_tips(row)):
            pair = base.pair(folder,name,kg,[ready])
        del pair['previous']
        for r in pair['runs']:
            path = folder/f"{name}-{kg}-{round(r['dt']*1e6)}.json"
            raw = b.read(path)['raw']
            require(raw['inputs']['adjustedHash']==row['adjustedHash'],'Changed ascent configuration')
            r['speed'] = slow.check_trace(raw,r,slow.trial.SPEED)
        pairs.append(dict(pair,shape=row['shape'],branch=row['branch']))
    require(len(pairs)==4 and pin==sources(),'Changed inputs or missing corner')
    return dict(sources=pin,pairs=pairs,passed=all(r['passed'] for r in pairs),
                armClearance=None,returnMotion=None,fullRange=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--audit-only',action='store_true')
    args = parser.parse_args()
    if not args.audit_only:
        pin = sources()
        args.folder.mkdir()
        (args.folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')
        jobs = [(args.folder,row,dt) for row in selection() for dt in run.PLAN['steps']]
        with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
            print('Individual passes:',sum(pool.map(execute,jobs,timeout=600)))
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(data,indent=2,allow_nan=False)+'\n')
    print('Paired ascent checks:',data['passed'])
