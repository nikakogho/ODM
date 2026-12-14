"""Test how the existing 120 kg virtual result depends on the assumed segment allocation."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import carried_peak as peak

primary = peak.primary
BASE = peak.ROOT/'project/carried-peak.json'
EXPECTED = '2278d68de95e45468be813f6fa5d074afcd4c8e0eec8968181f8085ede397130'
PLAN = dict(person_kg=120, person_lower=.55, archived_lower=.45, alternatives=[.40, .50],
            step_s=list(peak.STEPS), signs=list(peak.SIGNS), minimum_share=.10,
            case_limit_s=600, batch_limit_s=1800, max_cases=8,
            stop='Two symmetric probes, each compared at both time steps. Keep failures. No tuning.')


def inputs():
    jobs, prior, base = peak.sources()
    raw = BASE.read_bytes()
    if sha256(raw).hexdigest() != EXPECTED:
        raise ValueError('Changed retained reference')
    receipt = json.loads(raw)
    if (not receipt['verified'] or receipt['script_sha256'] != sha256(Path(peak.__file__).read_bytes()).hexdigest()
            or receipt['limits']['minimum_row_share'] != PLAN['minimum_share']
            or primary.PLAN['person_lower'] != PLAN['person_lower']):
        raise ValueError('Changed protocol')
    for row, old in zip(receipt['rows'], prior, strict=True):
        if peak.fingerprint(old) != row['reduced_sha256']:
            raise ValueError('Unmatched retained result')
    return jobs, base


@contextmanager
def allocation(fraction):
    if fraction not in PLAN['alternatives']:
        raise ValueError('Unplanned equipment split')
    original = primary.configuration

    def configure(base, mass):
        if base['equipment']['lower_fraction'] != PLAN['archived_lower']:
            raise ValueError('Reference allocation changed')
        adjusted = deepcopy(base)
        adjusted['equipment']['lower_fraction'] = fraction
        return original(adjusted, mass)

    with patch.dict(primary.PLAN, equipment_lower=fraction), patch.object(primary, 'configuration', configure):
        yield


def run(item):
    fraction, job = item
    with allocation(fraction):
        return peak.run(job)


def report():
    jobs, base = inputs()
    grid = [(f, job) for f in PLAN['alternatives'] for job in jobs]
    if len(grid) != PLAN['max_cases']:
        raise ValueError('Changed case grid')
    with ProcessPoolExecutor(max_workers=6, mp_context=mp.get_context('spawn')) as pool:
        results = list(pool.map(run, grid, timeout=PLAN['batch_limit_s']))
    by_case = {(f, job[2], job[1]): result for (f, job), result in zip(grid, results, strict=True)}
    rows, pairs = [], []
    for (f, dt, sign), (item, obs) in by_case.items():
        control = by_case[f, dt, 0][0]
        with allocation(f):
            checks = primary.checks(item, control, base, None)
        case = item['case']
        expected = primary.configuration(base, item['equipment_kg'])
        expected['equipment']['lower_fraction'] = f
        checks['only_split_changed'] = case['input_hash'] == peak.b.digest(expected)
        rows.append(dict(lower=f, dt_s=dt, sign=sign, kg=item['kg'], equipment_kg=item['equipment_kg'],
                         elapsed_wall_s=item['elapsed_wall_s'], setting_hash=item['setting_hash'],
                         numerical=obs['passed_numerical_gates'], audit=checks,
                         maximum_tension_n=obs['summary']['maximum_tension_n'],
                         **{k: case[k] for k in ('input_hash', 'initialization_hash', 'trajectory_hash',
                             'frames_hash', 'masses', 'support', 'fault_code', 'execution_completed',
                             'terminal_state', 'failure', 'checks', 'achieved_rise_m', 'label_differences')}))
    for f in PLAN['alternatives']:
        for sign in PLAN['signs']:
            cases = [by_case[f, dt, sign] for dt in peak.STEPS]
            pair = peak.baseline.pair(*(obs for row, obs in cases))
            shares = [row['case']['support']['minimum_share'] for row, obs in cases]
            pairs.append(dict(lower=f, sign=sign, **pair, share_difference=abs(shares[0]-shares[1]),
                              meets_share_at_both=all(s >= PLAN['minimum_share'] for s in shares)))
    inputs()
    return dict(scope=__doc__, protocol=PLAN, reference_sha256=EXPECTED,
                script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), rows=rows, pairs=pairs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    path = parser.parse_args().output
    if path.exists():
        parser.error('Fresh output required')
    payload = json.dumps(report(), allow_nan=False, indent=2)
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        print(payload, file=stream)
