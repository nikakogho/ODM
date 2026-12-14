"""Reverse the virtual pitch disturbance, pairing each replay with its own quiet control."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import nullcontext
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import carried_split as split

peak = split.peak
primary = split.primary
SOURCE = peak.ROOT/'project/carried-split.json'
EXPECTED = 'c21e0a160fbc4cab44cdea7a46c2782cca3ba8dcb0cd2abd9dff135f7b01506d'
PLAN = dict(person_kg=120, person_lower=.55, lower=[.4, .45, .5], signs=[0, -1],
            steps_s=[.0005, .00025], min_share=.1, max_cases=12, case_limit_s=600,
            batch_limit_s=1800, stop='One reverse and one quiet replay per allocation and time step.')


ENDPOINT = dict(PLAN, person_kg=60, signs=[0, 1, -1], max_cases=18,
                stop='One quiet, forward and reverse replay per allocation and time step.')


def inputs(person=120):
    jobs, base = split.inputs()
    raw = SOURCE.read_bytes()
    prev = json.loads(raw)
    if (sha256(raw).hexdigest() != EXPECTED or prev['protocol'] != split.PLAN
            or prev['script_sha256'] != sha256(Path(split.__file__).read_bytes()).hexdigest()):
        raise ValueError('Changed split study')
    grid = [(f, (kg, -sign, dt, name, mass, pair, ref))
            for kg, sign, dt, name, mass, pair, ref in jobs for f in PLAN['lower']]
    if len(grid) != PLAN['max_cases']:
        raise ValueError('Changed case grid')
    if person == 120:
        return grid, base
    if person != 60:
        raise ValueError('Unexpected endpoint')
    _, pair, refs, _, ledger = primary.sources()
    ref = refs[60, .0005]
    fine = refs[60, .00025]
    if any(ref[k] != fine[k] for k in ('input_hash', 'initialization_hash', 'name')):
        raise ValueError('Different starting archives')
    trace = json.loads((peak.b.study.span_replay.TRACES/ref['trace_file']).read_bytes())
    peak.b.study.span_replay.verify_trace(trace, ref)
    grid = [(f, (60, sign, dt, 'retained', ledger['retainedKg'], pair, refs[60, dt]))
            for dt in ENDPOINT['steps_s'] for sign in ENDPOINT['signs'] for f in ENDPOINT['lower']]
    if len(grid) != ENDPOINT['max_cases']:
        raise ValueError('Changed endpoint case grid')
    return grid, trace['inputs']


def allocation(f):
    return nullcontext() if f == .45 else split.allocation(f)


def sampled_minima(history):
    # A separate diagnostic at recorded frame times, never used for acceptance.
    active = [(t, a/(a+b), b/(a+b)) for t, a, b in history if a+b > 0]
    out = dict(count=len(history), zero_total=len(history)-len(active))
    for i, side in enumerate(('lower', 'upper'), start=1):
        if active:
            row = min(active, key=lambda r: r[i])
            out[side] = dict(t_s=row[0], share=row[i])
    return out


def integrate(item):
    f, job = item
    observed = {}
    original = peak.b.study.reactions

    def capture(raw, tips):
        result = original(raw, tips)
        observed.update(sampled_minima(result['time_and_forces_s_N_N']))
        return result

    with allocation(f), patch.object(peak.b.study, 'reactions', capture):
        row, compact = peak.run(job)
    return dict(row=row, compact=compact, sampled=observed)


def filename(f, dt, sign):
    return f'{round(f*100)}-{round(dt*1e6)}-{sign}.json'


def collect(folder, person=120):
    grid, _ = inputs(person)
    folder.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=6, mp_context=mp.get_context('spawn')) as pool:
        pending = {pool.submit(integrate, item): item for item in grid}
        for future in as_completed(pending, timeout=PLAN['batch_limit_s']):
            f, job = pending[future]
            try:
                result = future.result()
                output = json.dumps(result, allow_nan=False)
            except Exception as error:
                # Keep a failed case in its own slot without publishing private traceback paths.
                output = json.dumps(dict(error=type(error).__name__))
                print(f, job[1:3], type(error).__name__, flush=True)
            with (folder/filename(f, job[2], job[1])).open('x', encoding='utf-8') as stream:
                print(output, file=stream)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    parser.add_argument('--person', type=int, choices=(60, 120), default=120)
    args = parser.parse_args()
    collect(args.folder, args.person)
