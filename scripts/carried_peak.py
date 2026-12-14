"""Replay the four retained 120 kg E04 cases to recover the omitted peak tension comparison."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import carried_step as step

primary = step.primary
b = primary.b
baseline = b.nominal.baseline
ROOT = step.ROOT
COARSE_RECEIPT = ROOT/'project/carried-step.json'
EXPECTED = '78e1816db2d500c686ef779f4c9734079359ba7df823a0d0773048a20c13afdc'
STEPS = (step.COARSE, step.FINE)
SIGNS = (0, 1)


def sources():
    pair, _, inputs, fine = step.source()
    _, _, refs, _, ledger = primary.sources()
    raw = COARSE_RECEIPT.read_bytes()
    coarse = json.loads(raw)
    if (sha256(raw).hexdigest() != EXPECTED or coarse['primary_sha256'] != step.EXPECTED
            or sha256(Path(step.__file__).read_bytes()).hexdigest() != coarse['script_sha256']
            or coarse['limits'] != step.LIMITS):
        raise ValueError('Changed coarse receipt or script')
    prior = coarse['rows'] + fine
    jobs = [(120, sign, dt, 'retained', ledger['retainedKg'], pair, refs[120, dt])
            for dt in STEPS for sign in SIGNS]
    if [tuple(row[k] for k in ('kg','sign','dt_s','variant','equipment_kg'))
            for row in prior] != [job[:5] for job in jobs]:
        raise ValueError('Incompatible cases')
    return jobs, prior, inputs


def run(job):
    observed = {}
    measure = b.measure

    def capture(raw, old, reference):
        case = measure(raw, old, reference)
        compact = baseline.compact(raw)
        observed.update({k: compact[k] for k in ('execution_completed', 'kg', 'input_hash',
                                                   'passed_numerical_gates', 'decision') if k in compact})
        observed['summary'] = {k: raw.get('summary', {}).get(k)
                               for k in ('maximum_tension_n','achieved_rise_m','terminal_state','fault_code')}
        return case

    # Observe the existing summary only after the solver and original reduction have finished.
    with patch.object(b, 'measure', capture):
        result = primary.run(job)
    return result, observed


def fingerprint(row):
    return b.digest({k:v for k,v in row.items() if k not in ('elapsed_wall_s','fine_minus_coarse')})


def report():
    jobs, prior, inputs = sources()
    print('Verified both archives. Replaying only the four 120 kg cases.', flush=True)
    with ProcessPoolExecutor(max_workers=4, mp_context=mp.get_context('spawn')) as pool:
        outputs = list(pool.map(run, jobs, timeout=750))
    rows = []
    compact = {}
    controls = {r['dt_s']:r for r,_ in outputs if r['sign']==0}
    for (row, obs), archived in zip(outputs, prior, strict=True):
        dt, sign = row['dt_s'], row['sign']
        compact[dt,sign] = obs
        row['audit'] = primary.checks(row, controls[dt], inputs, None)
        case = row['case']
        hashes = {k: case[k] for k in ('input_hash','initialization_hash','trajectory_hash','frames_hash')}
        actual, expected = fingerprint(row), fingerprint(archived)
        rows.append(dict(kg=row['kg'], equipment_kg=row['equipment_kg'], sign=sign, dt_s=dt,
                         elapsed_wall_s=row['elapsed_wall_s'], setting_hash=row['setting_hash'], **hashes,
                         reduced_sha256=actual, archived_reduced_sha256=expected, reproduced=actual==expected,
                         failure=case['failure'], execution_completed=case['execution_completed'],
                         minimum_share=case['support']['minimum_share'], checks=case['checks'],
                         numerical=obs.get('passed_numerical_gates'), audit=row['audit'], **obs['summary']))
    comparisons = []
    for sign in SIGNS:
        subset = [r for r in rows if r['sign']==sign]
        comparison = baseline.pair(*(compact[dt,sign] for dt in STEPS))
        comparisons.append(dict(sign=sign, reproduced=all(r['reproduced'] for r in subset), **comparison))
    sources()
    return dict(scope=__doc__, primary_sha256=step.EXPECTED, coarse_sha256=EXPECTED,
                script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), case_limit_s=600,
                limits=step.LIMITS, rows=rows, comparisons=comparisons,
                verified=all(c['reproduced'] and c['agreement'] for c in comparisons))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    path = parser.parse_args().output
    if path.exists():
        parser.error('Fresh output required')
    payload = json.dumps(report(), indent=2, allow_nan=False)
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        print(payload, file=stream)
