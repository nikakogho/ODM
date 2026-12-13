"""Fixed contact-centre sensitivity for an unoccupied virtual fixture."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from scripts import contact_mass as mass


PLAN = mass.ROOT / 'work/contact-centre-v1/protocol.json'


def optimum(low_shares):
    # Raising both rows by d spans increases the low share by d.
    # At the optimum the least shares of low and high rows are equal.
    left, right = min(low_shares), max(low_shares)
    return (1 - left - right) / 2, (1 - right + left) / 2


def evaluate(rows):
    delta, predicted = optimum([s for _, _, s in rows])
    shares, failures = [], []
    max_error = 0.
    for e, (index, (_, p, rise, cfg)), low in rows:
        c = deepcopy(cfg)
        a, b = c['roller_rows_y_m']
        c['roller_rows_y_m'] = [v + delta * (b - a) for v in (a, b)]
        check = mass.checked(c, p, e, rise)
        actual = check['loads']['roller_low_N'] / check['wall_total_N']
        max_error = max(max_error, abs(actual - (low + delta)))
        shares.append(check['minimum_roller_row_share'])
        if not check['admitted']:
            failures.append([e, index])
    if max_error > 1e-9 or abs(min(shares) - predicted) > 1e-9:
        raise ValueError('Replayed and predicted shares disagree')
    return dict(cases=len(rows), passed=len(rows) - len(failures),
                shift_in_row_spans=delta, minimum_share=min(shares),
                max_abs_share_error=max_error, failures=failures)


def report():
    frozen = json.loads(PLAN.read_bytes())
    source = mass.ROOT / frozen['input']
    baseline = json.loads(source.read_bytes())
    for name, digest in baseline['hashes'].items():
        if hashlib.sha256((mass.ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f'Input changed: {name}')
    plan = json.loads(mass.PROTOCOL.read_bytes())
    config = json.loads((mass.ROOT / plan['config']).read_bytes())
    cases = list(enumerate(mass.poses(config, plan)))
    runs = {}
    for trial in baseline['trials']:
        e = trial['equipment_kg']
        runs[e] = []
        for i, case in cases:
            _, p, rise, c = case
            r = mass.checked(c, p, e, rise)
            if (abs(r['minimum_roller_row_share'] - trial['shares'][i]) > 1e-9
                    or r['admitted'] != (not trial['failed_checks'][i])):
                raise ValueError('Original replay mismatch')
            low = r['loads']['roller_low_N'] / r['wall_total_N']
            runs[e].append((e, (i, case), low))
    whole = [row for rows in runs.values() for row in rows]
    return dict(scope=frozen['scope'],
                by_mass=[dict(equipment_kg=e, **evaluate(rows)) for e, rows in runs.items()],
                common=evaluate(whole), from_twenty=evaluate([r for r in whole if r[0]>=20]),
                hashes={p.relative_to(mass.ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in (PLAN, source, Path(__file__).resolve())})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(data, indent=2, allow_nan=False) + '\n')
    for d in [*data['by_mass'], data['common'], data['from_twenty']]:
        print({k:v for k,v in d.items() if k != 'failures'})
