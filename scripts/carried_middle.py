"""110 kg unoccupied comparison using the same signed conditions as the endpoint studies."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path

from scripts import reverse_report as study

replay = study.replay
PLAN = dict(replay.ENDPOINT, person_kg=110)
PROJECT = replay.SOURCE.parent


def files():
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in
            (Path(__file__), Path(study.__file__), Path(replay.__file__),
             PROJECT/'carried-light.json', PROJECT/'carried-reverse.json', PROJECT/'body-balance.json')}


def inputs():
    hashes = files()
    for name in ('carried-light.json', 'carried-reverse.json'):
        previous = json.loads((PROJECT/name).read_bytes())
        if (previous['collector_sha256'] != hashes['carried_reverse.py']
                or previous['reducer_sha256'] != hashes['reverse_report.py']
                or previous['split_sha256'] != replay.EXPECTED):
            raise ValueError('Changed endpoint pipeline')
    replay.split.inputs()
    _, pair, refs, _, ledger = replay.primary.sources()
    kg = PLAN['person_kg']
    base = None
    for dt in PLAN['steps_s']:
        ref = refs[kg, dt]
        trace = json.loads((replay.peak.b.study.span_replay.TRACES/ref['trace_file']).read_bytes())
        replay.peak.b.study.span_replay.verify_trace(trace, ref)
        if base is None:
            base = trace['inputs']
        if base != trace['inputs'] or any(ref[k] != refs[kg, .0005][k] for k in
                                          ('initialization_hash', 'input_hash', 'name')):
            raise ValueError('Different starting archives')
    # Run the longer integrations first. Comparisons always use coarse then fine.
    grid = [(f, (kg, sign, dt, 'retained', ledger['retainedKg'], pair, refs[kg, dt]))
            for dt in reversed(PLAN['steps_s']) for sign in PLAN['signs'] for f in PLAN['lower']]
    if len(grid) != PLAN['max_cases']:
        raise ValueError('Unexpected case count')
    return grid, base


def key(item):
    f, job = item
    return f, job[2], job[1]


def collect(folder):
    grid, _ = inputs()
    folder.mkdir(parents=True, exist_ok=False)
    (folder/'sources.json').write_text(json.dumps(files()), encoding='utf-8')
    with ProcessPoolExecutor(max_workers=6, mp_context=mp.get_context('spawn')) as pool:
        pending = {pool.submit(replay.integrate, item): key(item) for item in grid}
        for future in as_completed(pending, timeout=PLAN['batch_limit_s']):
            slot = pending[future]
            try:
                result = json.dumps(future.result(), allow_nan=False)
            except Exception as exc:
                result = json.dumps(dict(error=type(exc).__name__))
                print(slot, type(exc).__name__, flush=True)
            with (folder/replay.filename(*slot)).open('x', encoding='utf-8') as dst:
                print(result, file=dst)


def report(folder):
    if json.loads((folder/'sources.json').read_bytes()) != files():
        raise ValueError('Changed inputs during collection')
    grid, base = inputs()
    data = {}
    for item in grid:
        slot = key(item)
        path = folder/replay.filename(*slot)
        case = json.loads(path.read_bytes()) if path.exists() else dict(error='Missing result')
        if 'row' in case and case['row']['kg'] != PLAN['person_kg']:
            raise ValueError('Wrong simulated person')
        data[slot] = case
    if len(data) != PLAN['max_cases']:
        raise ValueError('Repeated slot')
    # Older 110 kg runs used different loads. They are not matched controls.
    rows = {slot: study.summarize(slot, data, base, {}) for slot in data}
    pairs = []
    for f in PLAN['lower']:
        for sign in PLAN['signs']:
            keys = [(f, t, sign) for t in PLAN['steps_s']]
            pair = study.pair([rows[k] for k in keys], [data[k].get('compact') for k in keys])
            pairs.append(dict(lower=f, sign=sign, **pair))
    return dict(scope=__doc__, protocol=PLAN, sources=files(), rows=list(rows.values()), pairs=pairs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reduce-only', action='store_true')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    if not args.reduce_only:
        collect(args.folder)
    payload = json.dumps(report(args.folder), allow_nan=False, indent=2)
    with args.output.open('x', encoding='utf-8', newline='\n') as dst:
        print(payload, file=dst)
