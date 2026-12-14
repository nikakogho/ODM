"""Collect a fixed unoccupied comparison at two mass-accounting boundaries."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import segment_inventory as inventory, reverse_report as study

ROOT = inventory.ROOT
replay = study.replay
primary = replay.primary
PLAN = dict(peopleKg=[120,60,110], personLower=.55, assignments=['boxes','linked'],
            signs=[0,1,-1], steps=[.0005,.00025], minimumShare=.1, cases=36,
            caseSeconds=600, batchSeconds=1800,
            stop='One quiet and two signed cases at each ceiling and step. Keep failures. No tuning.')


def hashes():
    files = ('scripts/segment_cases.py','project/segment-inventory.json','scripts/carried_reverse.py',
             'scripts/reverse_report.py','scripts/carried_peak.py','scripts/carried_balance.py')
    return {**inventory.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def fractions():
    info = inventory.ledger.climb_scope.read('project/segment-inventory.json')
    return {k:info['scenarios'][k]['maximumLowerFraction'] for k in PLAN['assignments']}


def inputs():
    info = inventory.report()
    if (info!=inventory.ledger.climb_scope.read('project/segment-inventory.json')
        or primary.PLAN['person_lower']!=PLAN['personLower']
        or replay.PLAN['min_share']!=PLAN['minimumShare']):
        raise ValueError('Changed inventory or protocol')
    replay.inputs()
    original,pair,refs,_,ledger = primary.sources()
    if ledger['retainedKg']!=info['equipmentKg']:
        raise ValueError('Mass mismatch')
    base,grid = {},[]
    for person in PLAN['peopleKg']:
        for dt in PLAN['steps']:
            ref = refs[person,dt]
            trace = json.loads((replay.peak.b.study.span_replay.TRACES/ref['trace_file']).read_bytes())
            replay.peak.b.study.span_replay.verify_trace(trace,ref)
            if base.setdefault(person,trace['inputs'])!=trace['inputs'] or any(
                    ref[k]!=refs[person,.0005][k] for k in ('initialization_hash','input_hash','name')):
                raise ValueError('Different starting archives')
    for dt in reversed(PLAN['steps']):
        for person in PLAN['peopleKg']:
            for label,f in fractions().items():
                for sign in PLAN['signs']:
                    grid.append((label,f,(person,sign,dt,'retained',info['equipmentKg'],pair,refs[person,dt])))
    if len(grid)!=PLAN['cases'] or len(set(filename(v) for v in grid))!=len(grid):
        raise ValueError('Unexpected jobs')
    return grid,base,dict(original=original,study=hashes(),protocol=PLAN)


@contextmanager
def allocation(f):
    if f not in fractions().values():
        raise ValueError('Not a ledger boundary')
    configure = primary.configuration

    def make(base,mass):
        # Verify the archived 45% input first. Change only the new case's fraction.
        with patch.dict(primary.PLAN,equipment_lower=.45):
            result = configure(base,mass)
        result['equipment']['lower_fraction'] = f
        return result

    with patch.dict(primary.PLAN,equipment_lower=f),patch.object(primary,'configuration',make):
        yield


def filename(item):
    label,_,(person,sign,dt,*_) = item
    return f'{label}-{person}-{round(dt*1e6)}-{sign}.json'


def integrate(item):
    label,f,job = item
    if fractions()[label]!=f:
        raise ValueError('Wrong fraction')
    with patch.object(replay,'allocation',allocation):
        return replay.integrate((f,job))


def collect(folder):
    grid,_,metadata = inputs()
    folder.mkdir(parents=True,exist_ok=False)
    (folder/'inputs.json').write_text(json.dumps(metadata),encoding='utf-8')
    with ProcessPoolExecutor(max_workers=12,mp_context=mp.get_context('spawn')) as pool:
        tasks = {pool.submit(integrate,item):item for item in grid}
        for future in as_completed(tasks,timeout=PLAN['batchSeconds']):
            name = filename(tasks[future])
            try:
                result = json.dumps(future.result(),allow_nan=False)
            except Exception as exc:
                print(name,type(exc).__name__,flush=True)
                result = json.dumps(dict(error=type(exc).__name__))
            with (folder/name).open('x',encoding='utf-8') as stream:
                print(result,file=stream)
    if inputs()[2]!=metadata:
        raise ValueError('Changed sources')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    collect(parser.parse_args().folder)
