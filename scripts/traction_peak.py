"""Recover peak heights from exact replays of the fine-step traction cases."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import traction_motion as study

OUTPUT = 'project/traction-peak.json'
ROOT = study.ROOT
SCREEN = 'scripts/contact_assisted_screen.py'


def sources():
    hashes,grid,_ = study.inputs()
    old = study.ledger.read(study.OUTPUT)
    if old['hashes']!=hashes or old['protocol']!=study.PLAN:
        raise ValueError('Motion archive changed')
    dt = min(study.PLAN['dt'])
    planned = [(f,job) for f,job in grid if job[2]==dt]
    previous = [r for r in old['rows'] if r['dt']==dt]
    if len(previous)!=len(planned) or len(planned)!=12:
        raise ValueError('Changed fine-step scope')
    files = (study.OUTPUT,SCREEN,'scripts/traction_peak.py')
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files},planned,previous


def observe(item):
    b = study.primary.b
    original = b.measure
    height = {}
    def capture(raw,old,reference):
        case = original(raw,old,reference)
        summary = raw['summary']
        top = max(raw['samples'],key=lambda row:row['rise_m'])
        height.update(maximum=summary['maximum_rise_m'],target=summary['commanded_rise_m'],
                      sampledPeak=top['rise_m'],sampledTime=top['elapsed_i2_2c_s'])
        return case
    with patch.object(b,'measure',capture):
        row,_ = study.split.run(item)
    case = row['case']
    return dict(kg=row['kg'],sign=row['sign'],lower=item[0],dt=row['dt_s'],setting=row['setting_hash'],
                **height,**{k:case[k] for k in ('input_hash','initialization_hash','trajectory_hash',
                    'frames_hash','mission_checks','achieved_rise_m','support')})


def report():
    hashes,grid,previous = sources()
    with ProcessPoolExecutor(max_workers=12,mp_context=mp.get_context('spawn')) as pool:
        rows = list(pool.map(observe,grid,timeout=study.PLAN['batchSeconds']))
    for result,old in zip(rows,previous,strict=True):
        if any(v!=old[k] for k,v in result.items() if k in old):
            raise ValueError('Unmatched replay')
        if result['mission_checks']['overshoot']!=(result['maximum']<=.575):
            raise ValueError('Changed height check')
    if sources()[0]!=hashes:
        raise ValueError('Data changed')
    return dict(hashes=hashes,limit=.575,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    path = parser.parse_args().output
    if path.exists():
        parser.error('Fresh output required')
    data = report()
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,indent=2,allow_nan=False),file=stream)
