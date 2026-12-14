"""Test a single lower cruise request with the frozen frame and unchanged deadline."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

from scripts import fixed_ascent_report as base

run,ROOT,READ,require = base.run,base.ROOT,base.READ,base.require
SPEED = .120
OUTPUT = 'project/slower-climb.json'


def sources():
    tracked = base.sources()
    old = READ(run.OUTPUT)
    require(old['sources']==tracked and old['plan']==run.PLAN,'Changed reference')
    return {**tracked,run.OUTPUT:sha256((ROOT/run.OUTPUT).read_bytes()).hexdigest(),
            'scripts/slower_climb.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def execute(job):
    original = run.prepare
    used = []
    def prepare(mode,kg):
        (dyn,state,eyes,init),hold = original(mode,kg)
        require(abs(dyn.cruise_speed_m_per_s-.135)<1e-12,'Unexpected reference speed')
        slow = replace(dyn,cruise_speed_m_per_s=SPEED)
        used.append(slow)
        return (slow,state,eyes,init),hold
    prior = run.screen.run_case
    def check(dyn,*args,**kwargs):
        require(len(used)==1 and dyn is used[0] and dyn.cruise_speed_m_per_s==SPEED,'Wrong speed')
        return prior(dyn,*args,**kwargs)
    with patch.object(run,'prepare',prepare),patch.object(run.screen,'run_case',check):
        result = run.run(job)
    return result['passed']


def compare(folder,mode,kg):
    old, = [p for p in READ(run.OUTPUT)['pairs'] if p['mode']==mode and p['kg']==kg]
    new = base.pair(folder,mode,kg,READ(run.fixed.OUTPUT)['rows'])
    changes = []
    for a,b in zip(old['runs'],new['runs'],strict=True):
        require(a['dt']==b['dt'] and a['startHash']==b['startHash'] and a['preparedHash']==b['preparedHash']
                and a['contact']['startN']==b['contact']['startN'],'Different initial conditions')
        changes.append(dict(dt=b['dt'],peakReductionMm=1000*(a['peakRiseM']-b['peakRiseM']),
                            extraS=b['endS']-a['endS'],finalShiftMm=1000*(b['riseM']-a['riseM'])))
    improved = old['passed'] and new['passed'] and all(x['peakReductionMm']>0 for x in changes)
    return dict(**new,changes=changes,improved=improved)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--remaining',action='store_true')
    args = parser.parse_args()
    identity = sources()
    folder = args.folder
    if args.remaining:
        require(READ(folder/'identity.json')==identity,'Changed pilot sources')
        require(compare(folder,'allocated',60)['improved'],'Pilot did not improve at both steps')
    else:
        folder.mkdir()
        (folder/'identity.json').write_text(json.dumps(identity),encoding='utf8')
    jobs = [(folder,m,k,t) for m,k,t in product(run.PLAN['modes'],run.PLAN['kg'],run.PLAN['steps'])
            if ((m,k)!=('allocated',60))==args.remaining]
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        passed = list(pool.map(execute,jobs,timeout=600))
    require(sources()==identity,'Changed inputs')
    print('Passed',sum(passed),'of',len(jobs))
