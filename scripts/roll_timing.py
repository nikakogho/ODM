"""Align disturbed-climb controller events and incoming work with the archived traces."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import roll_probe as probe


ROOT = probe.ROOT
OUTPUT = 'project/roll-timing.json'
LIMITS = dict(zip(probe.LEDGER, (.02, 1e-8, .001), strict=True))
DIGEST = probe.runs.a.b.digest


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def trace_columns(path):
    with np.load(path, allow_pickle=False) as record:
        require(json.loads(str(record['identity'])) == probe.hashes(), 'Different probe')
        require(tuple(record['columns']) == probe.COLUMNS, 'Column mismatch')
        values = record['trace']
        require(np.isfinite(values).all(), 'Nonfinite trace')
        return dict(zip(probe.COLUMNS, values.T, strict=True))


def inspect(row, raw, c):
    dt = row['dt']
    for name, key in [('frames', 'frames_hash'), ('samples', 'trajectory_hash'),
                      ('inputs', 'input_hash'), ('initialization', 'initialization_hash')]:
        require(DIGEST(raw[name]) == row[key], 'Changed '+name)
    require(raw['execution_completed'] and raw['failure'] is None and raw['dt_s'] == dt
            and raw['numerical_gates'] == row['energyChecks']
            and raw['summary']['moment_audit'] == row['exposure'], 'Different outcome')
    t, peak = c['time_s'], c['max_tension_n']
    require(len(t) == round(14/dt)+1 and np.array_equal(t, np.arange(len(t))*dt), 'Time grid')
    for key in LIMITS:
        require(np.all(np.diff(c[key]) >= 0) and c[key][-1] == raw['energy'][key], 'Ledger mismatch')
    mismatch = c[probe.LEDGER[0]]
    require(np.array_equal(mismatch, np.maximum.accumulate(abs(c['signed_j'])))
            and mismatch[-1] == row['mismatchJ'], 'Interface history')
    line_peak = np.maximum(c['left_n'], c['right_n'])
    require(np.array_equal(peak, np.maximum.accumulate(line_peak))
            and peak[-1] == row['maximum_tension_n'], 'Line peak mismatch')
    first = int(np.argmax(c['fault']))
    ctrl = np.flatnonzero(c['controller'])
    require(len(ctrl) > 1 and np.all(np.isin(c['controller'], [0, 1])), 'Controller markers')
    require(np.array_equal(c['fault'], np.arange(len(t)) >= first)
            and first in ctrl and first > 0 and np.all(np.diff(ctrl) == ctrl[1]) and ctrl[0] == 0,
            'Controller timeline')
    before = int(ctrl[np.searchsorted(ctrl, first)-1])
    require(np.all(c['tilt_rad'][ctrl[ctrl < first]] <= c['limit_rad'][first])
            and c['tilt_rad'][first] > c['limit_rad'][first]
            and np.all(c['limit_rad'] == c['limit_rad'][first]), 'Tilt transition')
    frames, samples = raw['frames'], raw['samples'][1:]
    require(len(frames) == len(samples)+1 and frames[-1] == frames[-2], 'Terminal frame')
    pre = []
    for f, s in zip(frames[:-1], samples, strict=True):
        i = f['tick']
        require(t[i] == f['elapsed_s'] == s['elapsed_i2_2c_s']
                and f['fault'] == s['fault_code'] == ('BODY_TILT_LIMIT' if i >= first else 'NONE')
                and all(c[k+'_n'][i] == s[k+'_tension_n'] == f['lines'][k]['tension_n']
                        for k in ('left', 'right')), 'Failed independent alignment')
        if i < first:
            pre.append(s)
    require(len(pre) == row['motion']['n'] and 0 <= row['firstFrameFault']-t[first] < .02000001,
            'Mismatched prefix')
    crossed = np.flatnonzero(mismatch > LIMITS[probe.LEDGER[0]])
    require(len(crossed) and crossed[0] > 0, 'Missing full-run transition')
    bad = int(crossed[0])
    at_peak = int(np.argmax(peak))
    prev = {k: float(c[k][first]) for k in LIMITS}
    return dict(kg=row['kg'], sign=row['sign'], dt=dt,
                framesHash=row['frames_hash'], sensorsHash=row['trajectory_hash'],
                states=len(t), previousS=float(t[before]), faultS=float(t[first]),
                sampledFaultS=row['firstFrameFault'], priorTiltRad=float(c['tilt_rad'][before]),
                tiltRad=float(c['tilt_rad'][first]), limitRad=float(c['limit_rad'][first]),
                throughFaultJ=prev, energyPass=all(0 <= prev[k] <= v for k, v in LIMITS.items()),
                firstMismatchS=float(t[bad]), priorMismatchJ=float(mismatch[bad-1]),
                firstMismatchJ=float(mismatch[bad]), fullMismatchJ=float(mismatch[-1]),
                throughFaultPeakN=float(peak[first]), fullPeakN=float(peak[-1]), fullPeakS=float(t[at_peak]),
                maxTargetGapN=max(abs(s['left_target_tension_n']-s['right_target_tension_n']) for s in pre),
                oppositeSamples=sum(s['left_retrieval_speed_m_per_s']*s['right_retrieval_speed_m_per_s'] < 0
                                    for s in pre),
                maxSpeedGapMps=max(abs(s['left_retrieval_speed_m_per_s']-s['right_retrieval_speed_m_per_s'])
                                   for s in pre))


def compare(a, b, fault):
    end = int(round(fault/a['time_s'][1]))+1
    x, y = slice(end), slice(0, 2*end, 2)
    require(np.array_equal(a['time_s'][x], b['time_s'][y])
            and np.array_equal(a['controller'][x], b['controller'][y]), 'Paired grid')
    def gap(key):
        return abs(a[key][x]-b[key][y])
    return dict(comparedStates=end, throughS=float(a['time_s'][end-1]),
                tiltDifferenceRad=float(max(gap('tilt_rad')[a['controller'][x] > 0])),
                lineDifferenceN=float(max(gap('left_n').max(), gap('right_n').max())),
                peakDifferenceN=float(gap('max_tension_n')[-1]),
                fullPeakDifferenceN=float(abs(a['max_tension_n'][-1]-b['max_tension_n'][-1])))


def report(folder):
    prior = json.loads((ROOT/probe.BASE).read_bytes())
    for path, digest in prior['sources'].items():
        require(sha256((ROOT/path).read_bytes()).hexdigest() == digest, 'Changed source '+path)
    histories, rows, pairs = {}, [], []
    for ref in prior['rows']:
        kg, sign, dt = ref['kg'], ref['sign'], ref['dt']
        if not sign:
            continue
        path = folder/f'{kg}-{sign}-{round(dt*1e6)}.json'
        c = trace_columns(path.with_suffix('.json.npz'))
        case = json.loads(path.read_bytes())
        require(case['protocol'] == prior['plan'] and case['hashes'] and
                all(prior['sources'].get(k) == v for k, v in case['hashes'].items()), 'Wrong run')
        raw = case['raw']
        row = inspect(ref, raw, c)
        histories[kg, sign, dt] = c, row
        rows.append(row)
    require(len(histories) == len(rows) == 8, 'Missing replay')
    for kg in (60, 120):
        for sign in (1, -1):
            (a, ar), (b, br) = [histories[kg, sign, dt] for dt in (.0005, .00025)]
            common = min(ar['faultS'], br['faultS'])
            pairs.append(dict(kg=kg, sign=sign, sameFault=ar['faultS'] == br['faultS'],
                              **compare(a, b, common)))
    return dict(sources={**probe.hashes(), 'scripts/roll_timing.py': sha256(Path(__file__).read_bytes()).hexdigest()},
                limitsJ=LIMITS, rows=rows, pairs=pairs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
