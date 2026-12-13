"""Static transfer check for a lighter virtual surrogate fixture. No ratings."""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import itertools
import json
from pathlib import Path

from scripts.contact_fixture_design import ROOT, solve

HERE = ROOT / 'work/contact-mass-v1'
PROTOCOL = HERE / 'protocol.json'


def poses(config, plan):
    for p, rise in itertools.product(plan['surrogate_kg'], plan['rise_m']):
        yield 'nominal', p, rise, config
        for height, zp, ze in itertools.product(plan['heights_m'], plan['surrogate_z_m'],
                                                plan['equipment_z_m']):
            c = deepcopy(config)
            c['anchor_y_m'] = height
            c['person_com_m'][2], c['equipment_com_m'][2] = zp, ze
            yield 'corner', p, rise, c


def external(c, p, e, rise):
    """Independent whole-body moment balance about the eye centre."""
    slope = (c['anchor_z_m'] - c['eye_z_m']) / (c['anchor_y_m'] - c['eye_y_m'] - rise)
    g = c['gravity_m_s2']
    normal = (p + e) * g * slope
    moment = g * (p * (c['person_com_m'][2] - c['eye_z_m']) +
                  e * (c['equipment_com_m'][2] - c['eye_z_m']))
    low, high = c['roller_rows_y_m']
    top = (moment + (c['eye_y_m'] - low) * normal) / (high - low)
    return normal - top, top


def checked(c, p, e, rise):
    r = solve(c, p, e, rise_m=rise)
    if not r['equilibrium'] or r['matrix_rank'] != 6:
        raise ValueError('Invalid separate-body solution')
    expected = external(c, p, e, rise)
    observed = [r['loads'][key] for key in ('roller_low_N', 'roller_high_N')]
    err = max(abs(x-y) for x, y in zip(observed, expected))
    if err >= c['residual_tolerance']:
        raise ValueError('Whole-body cross-check failed')
    r['external_error_N'] = err
    return r


def margins(c, row):
    loads = row['loads']
    margin = row['wall_total_N'] * c['minimum_row_share']
    return {k: n - (margin if k.startswith('roller_') else 0.)
            for k, n in loads.items()}


def bounds(cases):
    # Each force and share margin is affine in equipment mass at a fixed pose.
    lower, upper = 0., float('inf')
    active = {}
    for i, (_, p, rise, c) in enumerate(cases):
        a, b = [margins(c, checked(c, p, e, rise)) for e in (10., 60.)]
        for k, v in a.items():
            slope = (b[k] - v) / 50.
            if abs(slope) < 1e-10:
                if v < 0:
                    raise ValueError('Mass-independent failure')
                continue
            boundary = 10. - v / slope
            if slope > 0 and boundary > lower:
                lower, active['lower'] = boundary, [i, k]
            elif slope < 0 and boundary < upper:
                upper, active['upper'] = boundary, [i, k]
    return dict(min_kg=lower, max_kg=upper, nonempty=lower <= upper, limiting=active)


def report():
    plan = json.loads(PROTOCOL.read_bytes())
    cfg, base = [json.loads((ROOT / plan[k]).read_bytes()) for k in ('config', 'baseline')]
    if cfg != base['config']:
        raise ValueError('Original fixture inputs changed')
    cases = list(poses(cfg, plan))
    interval = bounds(cases)
    trials = []
    for e in plan['equipment_trials_kg'] + [base['equipment_kg']]:
        rows = [checked(c, p, e, rise) for _, p, rise, c in cases]
        all_pass = all(r['admitted'] for r in rows)
        if all_pass != (interval['min_kg'] <= e <= interval['max_kg']):
            raise ValueError('Direct screen disagrees with affine prediction')
        trials.append(dict(equipment_kg=e, all_pass=all_pass,
                           passed=sum(r['admitted'] for r in rows),
                           nominal_passed=sum(r['admitted'] for r, t in zip(rows, cases)
                                              if t[0] == 'nominal'),
                           negative_reaction=sum(not r['unilateral'] for r in rows),
                           max_external_error_N=max(r['external_error_N'] for r in rows),
                           shares=[r['minimum_roller_row_share'] for r in rows],
                           failed_checks=[[k for k, m in margins(c, r).items() if m < 0]
                                          for r, (_, _, _, c) in zip(rows, cases)]))
    sources = [PROTOCOL, Path(__file__).resolve(), ROOT / 'scripts/contact_fixture_design.py',
               ROOT / plan['config'], ROOT / plan['baseline']]
    return dict(scope=plan['scope'], interval=interval, trials=trials,
                poses=[dict(kind=kind, surrogate_kg=p, rise_m=rise, height_m=c['anchor_y_m'],
                            surrogate_z_m=c['person_com_m'][2], equipment_z_m=c['equipment_com_m'][2])
                       for kind, p, rise, c in cases],
                hashes={f.relative_to(ROOT).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
                        for f in sources})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    text = json.dumps(result, indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf-8', newline='\n') as fp:
        fp.write(text + '\n')
    print(result['interval'])
    for trial in result['trials']:
        print(trial['equipment_kg'], trial['passed'], trial['nominal_passed'],
              trial['negative_reaction'], min(trial['shares']), trial['max_external_error_N'])
