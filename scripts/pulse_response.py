"""Check torque removal, contact and rotation in the two endpoint pulse experiments."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from scripts import pulse_cases as pc
from scripts.common_command import DIGEST, LIMITS, first, require, timing


ROOT = pc.ROOT
OUTPUT = 'project/pulse-response.json'


def load(folder, mode, task, hashes, sources):
    path = folder/mode/pc.runs.name(task)
    d = json.loads(path.read_bytes())
    require(d['study'] == pc.PLAN and d['mode'] == mode and d['identities'] == sources
            and d['hashes'] == hashes, 'Changed run')
    with np.load(path.with_suffix('.json.npz'), allow_pickle=False) as f:
        stamp = json.loads(str(f['identity']))
        require(all(stamp[k] == d[k] for k in ('mode','identities','study'))
                and json.loads(str(f['experiment'])) == pc.PLAN
                and tuple(f['columns']) == pc.cases.COLUMNS, 'Different probe')
        trace = f['trace']
        require(np.isfinite(trace).all(), 'Nonfinite state')
        return d, dict(zip(pc.cases.COLUMNS, trace.T, strict=True))


def check(d, c, quiet, ref):
    raw, h = d['raw'], d['history']
    kg, sign, dt = ref['kg'], ref['sign'], ref['dt']
    t = c['time_s']
    require(raw['dt_s'] == dt and d['speed'] == .15*.9 and
            DIGEST(raw['inputs']) == ref['input_hash'] and
            DIGEST(raw['initialization']) == ref['initialization_hash'], 'Different start')
    require(pc.runs.a.b.prefix(raw) == quiet['prefix'] and quiet['prefix']['count'] == 76,
            'Different quiet prefix')
    require(np.array_equal(t, np.arange(len(t))*dt) and len(t) > round(2.5/dt)
            and np.all(c['limit_rad'] == .2), 'Grid or tilt threshold')
    ctrl = np.arange(0, len(t), round(.005/dt))
    require(np.array_equal(ctrl, np.flatnonzero(c['controller']))
            and np.array_equal(t[ctrl], [z['t'] for z in h]), 'Wrong controller clock')
    require(d['calls'] == d['derivatives'] and d['maxClockError'] < 1e-8, 'Bad integrator clock')
    a = kg*sign*9.80665*.025
    require(d['amplitude'] == a and d['peak'] == abs(a)
            and abs(d['impulse']-.5*a) < 1e-7, 'Different pulse exposure')
    for i, z in zip(ctrl, h, strict=True):
        u = min(1., max(0., t[i]-1.5))
        wave = .5*(1-math.cos(2*math.pi*u))
        require(z['calls'] == i*5+1 and z['contactCalls'] == z['calls']
                and abs(math.hypot(*z['rotation'])-c['tilt_rad'][i]) < 1e-10
                and abs(z['turn']-a*wave) < 1e-10
                and abs(z['impulse']-a*pc.integral(t[i])) < 1e-7, 'Pulse history')
    require(all(z['turn'] == 0 for z in h if z['t'] >= 2.5), 'Residual disturbance')
    for side in ('left','right'):
        request = c['request_'+side][:-1]
        avg = (c['request_left'][:-1]+c['request_right'][:-1])/2
        expected = np.where(c['eligible'][:-1].astype(bool), avg, request) if d['mode']=='shared' else request
        require(np.array_equal(expected, c['sent_'+side][:-1]), 'Wrong control')
    require(np.any(c['eligible']) and np.all(np.diff(c['fault']) >= 0), 'Control unavailable')
    for k in LIMITS:
        require(np.all(np.diff(c[k]) >= 0), 'Nonmonotone ledger')
    require(np.array_equal(c['maximum_interface_mismatch_j'], np.maximum.accumulate(abs(c['signed_j']))),
            'Wrong mismatch')
    samples = raw['samples'] if raw['execution_completed'] else d['samples']
    for s in samples[1:]:
        i = round(s['elapsed_i2_2c_s']/dt)
        require(t[i] == s['elapsed_i2_2c_s'] and bool(c['fault'][i]) == (s['fault_code'] != 'NONE')
                and all(c[k+'_n'][i] == s[k+'_tension_n'] for k in ('left','right')), 'Sensor mismatch')
    trip = first(c['fault'])
    bad = first(np.logical_or.reduce([c[k] > v for k,v in LIMITS.items()]))
    if trip is not None:
        require(trip == len(t)-1 and raw['failure'] == 'ComparisonEnd: fault'
                and d['fault'] == 'BODY_TILT_LIMIT'
                and trip == first((c['controller'] == 1) & (c['tilt_rad'] > .2)), 'Fault timing')
    elif bad is not None:
        require(raw['failure'] == 'ComparisonEnd: energy', 'Missing energy stop')
    else:
        require(raw['execution_completed'] and raw['failure'] is None, 'Unexpected termination')
    return trip, bad, samples

def after_release(d, sign, end):
    points = [f for f in d['raw']['frames'] if 2.5 <= f['elapsed_s'] < end]
    require(points and points[0]['elapsed_s'] == 2.5 and all(f['fault']=='NONE' for f in points),
            'Unexpected post-pulse frames')
    times = np.array([f['elapsed_s'] for f in points])
    require(np.allclose(np.diff(times), .02, rtol=0, atol=1e-12), 'Nonuniform frames')
    terms = [pc.prior.moments(f, sign) for f in points]
    def area(k):
        return math.fsum((x[k]+y[k])*.01 for x,y in zip(terms, terms[1:]))
    return dict(throughS=float(times[-1]), n=len(points), netNms=area('netNm'), equalNms=area('equalNm'),
                gapNms=area('differenceNm'), minimumNm=min(x['netNm'] for x in terms),
                maximumNm=max(x['netNm'] for x in terms), belowAtReleaseMm=terms[0]['belowMm'])


def describe(d, c, quiet, ref):
    trip, bad, samples = check(d, c, quiet, ref)
    h, raw = d['history'], d['raw']
    sign = ref['sign']
    released = [z for z in h if z['t'] >= 2.5]
    require(released[0]['t'] == 2.5 and h[-1]['t'] == c['time_s'][-1], 'Non-controller end')
    def tilt(z):
        return math.hypot(*z['rotation'])
    states = np.flatnonzero(c['controller'])
    t = float(c['time_s'][-1])
    eligible = c['eligible'][:-1].astype(bool)
    sent_gap = abs(c['sent_left'][:-1]-c['sent_right'][:-1])[eligible]
    angles = [tilt(z) for z in released]
    return dict(mode=d['mode'], kg=ref['kg'], sign=sign, dt=ref['dt'],
                inputHash=DIGEST(raw['inputs']), initialHash=DIGEST(raw['initialization']),
                framesHash=DIGEST(raw['frames']), sensorsHash=DIGEST(samples), prefix=quiet['prefix'],
                impulseNms=d['impulse'], peakNm=d['peak'], controllerSamples=len(states),
                releaseRad=angles[0], endRad=angles[-1], priorRad=angles[-2],
                minChangeRad=min(y-x for x,y in zip(angles, angles[1:])),
                rateAtRelease=sign*released[0]['lowerRateZ'], rateAtEnd=sign*h[-1]['lowerRateZ'],
                minRate=min(sign*z['lowerRateZ'] for z in released),
                endS=t, fault=d['fault'], tripS=t if trip is not None else None,
                completed=raw['execution_completed'] and raw['summary']['completed'],
                minimumShare=h[-1]['minShare'], losses=h[-1]['losses'], maxUtilization=h[-1]['maxUse'],
                energyJ={k:float(c[k][-1]) for k in LIMITS}, energyPass=bad is None,
                maxSentGapA=float(max(sent_gap)), afterRelease=after_release(d, sign, t))


def report(folder):
    hashes, grid, _ = pc.runs.inputs()
    sources = pc.sources()
    roll = json.loads((ROOT/pc.cases.probe.BASE).read_bytes())
    common = json.loads((ROOT/pc.prior.OUTPUT).read_bytes())
    refs = {pc.prior.key(r):r for r in roll['rows']}
    paired, rows, plots = {}, [], []
    for mode in pc.PLAN['modes']:
        archive = roll if mode == 'separate' else common
        controls = {(r['kg'],r['dt']):r for r in archive['rows'] if not r['sign']}
        for task in grid:
            job = task[1][1][:3]
            kg, sign, dt = job
            if not sign:
                continue
            quiet = controls[kg, dt]
            require(quiet['mission'] if mode == 'shared' else quiet['checks']['mission'], 'Quiet failure')
            d, c = load(folder, mode, task, hashes, sources)
            row = describe(d, c, quiet, refs[job])
            rows.append(row)
            paired.setdefault((mode,kg,sign), {})[dt] = (c, row)
            if sign == 1 and dt == .00025:
                h = [z for z in d['history'] if z['t'] >= 1.5]
                plots.append(dict(kg=kg, mode=mode, values=[
                    [round(z['t'],4),round(math.hypot(*z['rotation']),7)] for i,z in enumerate(h)
                    if i % 4 == 0 or i == len(h)-1]))
    pairs = []
    for (mode,kg,sign), records in paired.items():
        (a, ar), (b, br) = [records[dt] for dt in (.0005, .00025)]
        diff = timing.compare(a,b,min(ar['endS'],br['endS']))
        diff.pop('fullPeakDifferenceN')
        pairs.append(dict(kg=kg,sign=sign,mode=mode,sameTrip=ar['tripS']==br['tripS'],**diff))
    require(len(pairs) == 8 and len(rows) == 16 and len(plots) == 4, 'Incomplete pulse grid')
    require(hashes == pc.runs.inputs()[0] and sources == pc.sources(), 'Changed sources')
    sources['scripts/pulse_response.py'] = sha256(Path(__file__).read_bytes()).hexdigest()
    return dict(sources=sources, plan=pc.PLAN, rows=rows, pairs=pairs, plots=plots)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
