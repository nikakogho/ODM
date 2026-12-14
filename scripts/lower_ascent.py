"""Repeat the slower virtual ascents using the audited 7.01 kg lower allocation."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

from scripts import lower_hold as hold

run,READ,require = hold.run,hold.READ,hold.require
slow = hold.line.slower
OUTPUT = 'project/lower-ascent.json'


def sources():
    data = READ(hold.OUTPUT)
    require(data['passed'] and data['sources']==hold.sources() and len(data['rows'])==9,
            'Check all preparations first')
    return {**data['sources'],hold.OUTPUT:sha256((run.ROOT/hold.OUTPUT).read_bytes()).hexdigest(),
            'scripts/lower_ascent.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def prepare(mode,kg):
    require(mode=='lower','Unexpected allocation')
    step = run.PLAN['settleStep']
    previous, = [r for r in READ(hold.OUTPUT)['rows'] if (r['kg'],r['dt'])==(kg,step)]
    (dyn,state,eyes,init),row = hold.prepare((kg,step))
    require(row==previous and row['continuous'] and dyn.commanded_rise_m==.5,'Changed hold')
    return (replace(dyn,cruise_speed_m_per_s=slow.trial.SPEED),state,eyes,init),row


def execute(job):
    with patch.object(run,'prepare',prepare):
        return run.run(job)['passed']


def report(folder):
    identity = sources()
    require(READ(folder/'identity.json')==identity,'Changed simulation inputs')
    ready = [dict(r,variant='both') for r in READ(hold.OUTPUT)['rows']]
    pairs = []
    for kg in hold.ORDER:
        p = slow.trial.base.pair(folder,'lower',kg,ready)
        del p['previous']  # The control is the 6 kg lower split at the same slower request.
        old, = [q for q in READ(slow.trial.OUTPUT)['pairs'] if (q['mode'],q['kg'])==('reference',kg)]
        for a,b in zip(old['runs'],p['runs'],strict=True):
            require(a['dt']==b['dt'] and a['preparedHash']!=b['preparedHash'],'Unmatched steps or old state')
            path = folder/f"lower-{kg}-{round(b['dt']*1e6)}.json"
            raw = READ(path)['raw']
            b['speed'] = slow.check_trace(raw,b,slow.trial.SPEED)
            require(raw['inputs']['adjustedHash']==b['adjustedHash'],'Wrong allocation')
        pairs.append(p)
    require(identity==sources(),'Changed evidence')
    return dict(sources=identity,requestMps=slow.trial.SPEED,pairs=pairs,passed=all(p['passed'] for p in pairs))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--audit-only',action='store_true')
    args = parser.parse_args()
    if not args.audit_only:
        identity = sources()
        args.folder.mkdir()
        (args.folder/'identity.json').write_text(json.dumps(identity),encoding='utf8')
        jobs = [(args.folder,'lower',kg,dt) for kg,dt in product(hold.ORDER,run.PLAN['steps'])]
        with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
            results = list(pool.map(execute,jobs,timeout=600))
        print('Passed',sum(results),'of',len(jobs))
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
