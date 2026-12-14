"""Reconcile signed unoccupied replays against retained controls, preserving incomplete cases."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import carried_reverse as replay

peak, primary = replay.peak, replay.primary
KEYS = ('input_hash', 'initialization_hash', 'trajectory_hash', 'frames_hash')
START = ('input_hash', 'initialization_hash', 'setting_hash')


def archive(person):
    if person == 60:
        records = json.loads(peak.step.RECEIPT.read_bytes())['rows']
        return {(.45, row['dt_s'], row['sign']): dict(**row['case'], setting_hash=row['setting_hash'])
                for row in records if row['kg'] == person and row['variant'] == 'retained'}
    base = json.loads(replay.split.BASE.read_bytes())['rows']
    other = json.loads(replay.SOURCE.read_bytes())['rows']
    return {(row.get('lower', .45), row['dt_s'], row['sign']): row for row in base+other}


def check_start(result, prior):
    return all(result[k] == prior[k] for k in START)


def same_as_archive(result, prior):
    share = prior['minimum_share'] if 'minimum_share' in prior else prior['support']['minimum_share']
    return (check_start(result, prior) and all(result[k] == prior[k] for k in KEYS)
            and result['support']['minimum_share'] == share and result['checks'] == prior['checks'])


def signed_exposure(row):
    audit = row['exposure']
    duration = (audit['evaluations']-1)*row['dt_s']/5
    expected = row['sign']*row['kg']*peak.b.study.GRAVITY*peak.b.study.PLAN['equivalent_offset_m']
    return (abs(duration-row['elapsed_time_s']) < 1e-7 and audit['amplitude_Nm'] == expected
            and abs(audit['impulse_Nms']-expected*peak.b.study.integral(duration)) < 1e-7)


def summarize(key, data, base, prior):
    f, dt, sign = key
    payload = data[key]
    row = dict(lower=f, dt_s=dt, sign=sign)
    if 'error' in payload:
        return dict(**row, execution_completed=False, failure=payload['error'])
    item, obs = payload['row'], payload['compact']
    case = item['case']
    if (item['dt_s'], item['sign']) != (dt, sign):
        raise ValueError('Mismatched replay slot')
    row.update(kg=item['kg'], equipment_kg=item['equipment_kg'], setting_hash=item['setting_hash'],
               elapsed_wall_s=item['elapsed_wall_s'], sampled=payload['sampled'],
               numerical=obs.get('passed_numerical_gates'), maximum_tension_n=obs['summary']['maximum_tension_n'])
    for field in (*KEYS, 'execution_completed', 'fault_code', 'terminal_state', 'failure', 'checks', 'support',
                  'masses', 'achieved_rise_m', 'prefix', 'exposure', 'elapsed_time_s', 'label_differences',
                  'frame_count', 'sample_count', 'reconstruction', 'numerical_gates'):
        row[field] = case.get(field)
    row['recording'] = case.get('frame_audit', {}).get('kind')
    if not row['execution_completed']:
        return row
    quiet = data[f, dt, 0].get('row')
    if quiet and quiet['case']['execution_completed']:
        with replay.allocation(f):
            audit = primary.checks(item, quiet, base, None)
        del audit['prior_reproduction']
    else:
        audit = dict(matched_control=False)
    audit['signed_exposure'] = signed_exposure(row)
    if key in prior:
        audit['archived_result'] = same_as_archive(row, prior[key])
    if (f, dt, 1) in prior:
        audit['forward_start'] = check_start(row, prior[f, dt, 1])
    row['audit'] = audit
    return row


def pair(cases, observations):
    if not all(c['execution_completed'] for c in cases):
        return dict(agreement=False, reason='incomplete execution', meets_share_at_both=False)
    result = peak.baseline.pair(*observations)
    shares = [c['support']['minimum_share'] for c in cases]
    return dict(**result, same_start=check_start(*cases), share_difference=abs(shares[0]-shares[1]),
                meets_share_at_both=all(s >= replay.PLAN['min_share'] for s in shares))


def report(folder, person):
    grid, base = replay.inputs(person)
    plan = replay.PLAN if person == 120 else replay.ENDPOINT
    prior, data = archive(person), {}
    for f, job in grid:
        key = (f, job[2], job[1])
        path = folder/replay.filename(*key)
        payload = json.loads(path.read_bytes()) if path.is_file() else dict(error='Missing result')
        if 'row' in payload and payload['row']['kg'] != person:
            raise ValueError('Wrong person mass')
        data[key] = payload
    if len(data) != plan['max_cases']:
        raise ValueError('Repeated case')
    table = {key: summarize(key, data, base, prior) for key in data}
    pairs = []
    for f in plan['lower']:
        for sign in plan['signs']:
            keys = [(f, dt, sign) for dt in plan['steps_s']]
            comparison = pair([table[key] for key in keys], [data[key].get('compact') for key in keys])
            pairs.append(dict(lower=f, sign=sign, **comparison))
    return dict(scope=__doc__, protocol=plan, split_sha256=replay.EXPECTED,
                reference_sha256=replay.split.EXPECTED, balance_sha256=peak.step.EXPECTED,
                collector_sha256=sha256(Path(replay.__file__).read_bytes()).hexdigest(),
                reducer_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                rows=list(table.values()), pairs=pairs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    parser.add_argument('--person', required=True, type=int, choices=(60, 120))
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    payload = json.dumps(report(args.folder, args.person), allow_nan=False, indent=2)
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        print(payload, file=stream)
