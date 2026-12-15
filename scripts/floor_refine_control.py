"""Independent half-step ascent and uninterrupted return through the first touchdown."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from scripts import floor_interrupt as previous

cases,require,read,ROOT = previous.cases,previous.require,previous.read,previous.ROOT
replay = cases.replay
PLAN = dict(cases.PLAN,step=cases.PLAN['step']/2)
JOB = PLAN['kg'],PLAN['profile'],PLAN['step']


def sources():
    record = read(previous.OUTPUT)
    require(record['sources']==previous.sources() and record['plan']==cases.PLAN,
            'Check first grid')
    return {**previous.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            [previous.OUTPUT,'scripts/floor_refine_control.py','scripts/continuous_climb.py',
             'scripts/floor_return.py','scripts/timed_floor.py','scripts/floor_drive.py']}}


def archive(path,row):
    with path.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(row,stream,allow_nan=False)


def watchdog(fn):
    started = perf_counter()
    def step(*args):
        if perf_counter()-started>PLAN['caseSeconds']:
            raise TimeoutError('10 minute case budget')
        return fn(*args)
    return step


def replace_ascent(row):
    def load(path):
        if path==replay.previous.OUTPUT:
            return dict(runs=[row])
        return read(path)
    return patch.object(replay,'read',load)


def generate(folder):
    pin = sources()
    folder.mkdir()
    with patch.object(replay.floor,'advance',watchdog(replay.floor.advance)):
        up = replay.climb.run(JOB)
    archive(folder/'ascent.json',up)
    require(up['end']==12 and not up['stop'] and up['stats']['maxResidualJ']<.003,'Failed fine ascent')
    print('Ascent checked',flush=True)
    # Active return targets diverge only after 22 s. Both interruptions start earlier.
    with replace_ascent(up),patch.object(replay,'DURATION',22.), \
            patch.object(replay.floor,'advance',watchdog(replay.floor.advance)):
        down = cases.study.checks.run(JOB)
    archive(folder/'active.json',down)
    require(down['prefixChecked']==481 and not down['stop'] and down['end']==22 and
            down['stats']['maxResidualJ']<.003 and 20<down['firstTouch']['s']<22,
            'Failed fine approach')
    require(sources()==pin,'Changed simulation inputs')
    archive(folder/'control.json',dict(sources=pin,plan=PLAN,hashes={k:sha256((folder/k).read_bytes()).hexdigest()
            for k in ('ascent.json','active.json')}))
    print('Return checked',flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    generate(parser.parse_args().folder)
