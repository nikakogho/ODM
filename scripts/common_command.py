"""Compare mean and independent requests on the same simulated timeline."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import common_cases as cases, roll_timing as timing
from scripts.roll_timing import require, LIMITS, DIGEST


ROOT, runs = cases.ROOT, cases.runs
OUTPUT = 'project/common-command.json'


def read_trace(path):
    with np.load(path, allow_pickle=False) as f:
        require(json.loads(str(f['identity'])) == cases.sources()
                and json.loads(str(f['experiment'])) == cases.PLAN, 'Changed experiment')
        trace = f['trace']
        require(tuple(f['columns']) == cases.COLUMNS and np.isfinite(trace).all(), 'Invalid data')
        return dict(zip(cases.COLUMNS, trace.T, strict=True))


def first(mask):
    hits = np.flatnonzero(mask)
    return int(hits[0]) if len(hits) else None


def audit(c, raw):
    dt, t = raw['dt_s'], c['time_s']
    done = raw['execution_completed']
    require(done != bool(raw['failure']) and len(t) and
            np.array_equal(t, np.arange(len(t))*dt), 'Invalid run')
    require(np.array_equal(c['controller'], np.arange(len(t)) % round(.005/dt) == 0)
            and np.all(c['limit_rad'] == .2), 'Controller grid')
    eligible = c['eligible'][:-1].astype(bool)
    require(eligible.any() and not np.any(c['fault'][:-1][eligible]), 'Unexpected intervention')
    left, right = c['request_left'][:-1], c['request_right'][:-1]
    for request, side in [(left, 'left'), (right, 'right')]:
        expected = np.where(eligible, left*.5+right*.5, request)
        require(np.array_equal(c['sent_'+side][:-1], expected), 'Wrong command')
    require(np.array_equal(c['max_tension_n'], np.maximum.accumulate(np.maximum(c['left_n'], c['right_n'])))
            and (not done or c['max_tension_n'][-1] == raw['summary']['maximum_tension_n']), 'Wrong peak')
    for key in LIMITS:
        require(np.all(np.diff(c[key]) >= 0) and (not done or c[key][-1] == raw['energy'][key]), 'Ledger mismatch')
    require(np.array_equal(c['maximum_interface_mismatch_j'],
                           np.maximum.accumulate(abs(c['signed_j']))), 'Mismatch ledger')
    trip = first(c['fault'])
    code = raw['summary']['fault_code'] if done else raw['partialFault']
    require((trip is None) == (code == 'NONE') and np.all(np.diff(c['fault']) >= 0), 'Fault trace')
    if code == 'BODY_TILT_LIMIT':
        require(trip == first((c['controller'] == 1) & (c['tilt_rad'] > c['limit_rad'])), 'Tilt timing')
    bad = first(np.logical_or.reduce([c[k] > v for k, v in LIMITS.items()]))
    if done:
        require((bad is None) == raw['passed_numerical_gates'], 'Gate disagreement')
    for s in raw['samples'][1:]:
        i = round(s['elapsed_i2_2c_s']/dt)
        if not done and i == len(t):
            continue
        require(s['elapsed_i2_2c_s'] == t[i] and (s['fault_code'] != 'NONE') == bool(c['fault'][i])
                and all(s[k+'_tension_n'] == c[k+'_n'][i] and
                        abs(s[k+'_retrieval_speed_m_per_s']-c['speed_'+k][i]) < 1e-10
                        for k in ('left', 'right')), 'Misaligned histories')
    return trip, bad


def metrics(c, stop):
    # Include the state at the decision, exclude the subsequent command and motion.
    prior, states = slice(stop), slice(stop+1)
    shared = c['eligible'][prior].astype(bool)
    active = shared & (c['controller'][prior] == 1)
    gap = abs(c['request_left'][prior]-c['request_right'][prior])
    sent = abs(c['sent_left'][prior]-c['sent_right'][prior])
    require(np.any(active) and c['controller'][stop], 'No matched controller interval')
    return dict(throughS=float(c['time_s'][stop]), tiltRad=float(c['tilt_rad'][stop]),
                maxTiltRad=float(c['tilt_rad'][states].max()),
                peakN=float(c['max_tension_n'][stop]),
                maxGapN=float(abs(c['left_n'][states]-c['right_n'][states]).max()),
                maxSpeedGapMps=float(abs(c['speed_left'][states]-c['speed_right'][states]).max()),
                opposite=bool(np.any(c['speed_left'][states]*c['speed_right'][states] < 0)),
                activeUpdates=int(active.sum()), maxRequestedGapA=float(gap[active].max()),
                maxSentGapA=float(sent[shared].max()), energyJ={k: float(c[k][stop]) for k in LIMITS})


def moments(frame, sign):
    """Line contribution about whole-system COM projected onto the disturbance axis."""
    lines = [frame['lines'][side] for side in ('left', 'right')]
    eyes = np.array([r['eye_m'] for r in lines])
    direction = np.array([r['anchor_m'] for r in lines])-eyes
    direction /= np.linalg.norm(direction, axis=1)[:, None]
    arms = eyes-frame['com_m']
    tensions = np.array([r['tension_n'] for r in lines])
    weights = sign*np.cross(arms, direction)[:, 2]
    actual = weights@tensions
    equal = weights.sum()*tensions.mean()
    return dict(netNm=float(actual), equalNm=float(equal), differenceNm=float(actual-equal),
                belowMm=float(-1000*arms[:, 1].mean()))


def aligned_moments(a, b, sign, through):
    """Final shared archived state strictly before the decision and sample integral."""
    def extract(raw):
        frames = [f for f in raw['frames'] if 1.5 <= f['elapsed_s'] < through-1e-10]
        require(frames and all(f['fault'] == 'NONE' for f in frames), 'Post-fault point')
        ts = [f['elapsed_s'] for f in frames]
        require(ts[0] == 1.5 and np.allclose(np.diff(ts), .02, atol=1e-12, rtol=0), 'Time gap')
        values = [moments(f, sign) for f in frames]
        impulse = sum((x['netNm']+y['netNm'])*.01 for x,y in zip(values,values[1:]))
        return ts, dict(**values[-1], estimatedImpulseNms=impulse)
    ta, ma = extract(a)
    tb, mb = extract(b)
    require(ta == tb, 'Different observation windows')
    return dict(lastS=ta[-1], n=len(ta), shared=ma, independent=mb)


def observation(c, raw, ref, old, verified):
    trip, bad = audit(c, raw)
    t, dt = c['time_s'], ref['dt']
    ends = [len(t)-1]
    if trip is not None:
        ends.append(trip)
    if bad is not None:
        ends.append(bad-1)
    if old is not None:
        ends.append(round(verified['faultS']/dt))
    stop = min(ends)
    stop -= stop % round(.005/dt)
    m = metrics(c, stop)
    if old is not None:
        require(np.array_equal(t[:stop+1], old['time_s'][:stop+1])
                and verified['energyPass'], 'Unverified comparison interval')
        m['independent'] = dict(tiltRad=float(old['tilt_rad'][stop]), faultS=verified['faultS'],
                                peakN=float(old['max_tension_n'][stop]),
                                maxGapN=float(abs(old['left_n'][:stop+1]-old['right_n'][:stop+1]).max()))
    return dict(comparison=m, faultEnergyJ=None if trip is None else {k: float(c[k][trip]) for k in LIMITS},
                firstFaultS=None if trip is None else float(t[trip]),
                firstBadEnergyS=None if bad is None else float(t[bad]),
                lastEnergyJ={k: float(c[k][-1]) for k in LIMITS}, endS=float(t[-1]),
                referenceMission=ref['checks']['mission'], referenceRiseM=ref['achieved_rise_m'])


def key(r):
    return r['kg'], r['sign'], r['dt']


def report(folder, reference):
    hashes, grid, _ = runs.inputs()
    original = cases.sources()
    prior = json.loads((ROOT/cases.probe.BASE).read_bytes())
    index = {key(r): r for r in prior['rows']}
    verified = {key(r): r for r in json.loads((ROOT/cases.TIMING).read_bytes())['rows']}
    collector = sha256((ROOT/'scripts/common_partial.py').read_bytes()).hexdigest()
    rows, pairs, traces = [], [], {}
    for task in grid:
        path = folder/runs.name(task)
        d = json.loads(path.read_bytes())
        raw = d['raw']
        job = task[1][1][:3]
        ref = index[job]
        kg, sign, dt = job
        require(d['hashes'] == hashes and d['protocol'] == runs.PLAN and raw['dt_s'] == dt,
                'Unmatched case')
        c = traces[job] = read_trace(path.with_suffix('.json.npz'))
        if d.get('incomplete'):
            require(d['collector'] == collector and not raw['execution_completed'] and
                    d['dt'] == dt and d['amplitude'] == ref['exposure']['amplitude_Nm']
                    and d['speed'] == .15*runs.PLAN['scale'], 'Unmatched partial replay')
            require(raw['last_tick'] == len(c['time_s']), 'Incomplete history')
            raw = dict(raw, samples=d['partialSamples'], partialFault=d['fault'])
            mission, code, rise = False, d['fault'], None
        else:
            item = d['result']
            require(d['record']['onlySpeedChanged'] and d['record']['request'] == .15*runs.PLAN['scale']
                    and (item['kg'], item['sign'], item['dt_s']) == job and item['setting_hash'] == ref['setting']
                    and item['case']['exposure']['amplitude_Nm'] == ref['exposure']['amplitude_Nm']
                    and raw['execution_completed'], 'Changed completed run')
            for field, name in [('frames', 'frames_hash'), ('samples', 'trajectory_hash')]:
                require(DIGEST(raw[field]) == item['case'][name], 'Changed '+field)
            case = item['case']
            mission, code, rise = case['checks']['mission'], case['fault_code'], case['achieved_rise_m']
        require(DIGEST(raw['inputs']) == ref['input_hash'] and
                DIGEST(raw['initialization']) == ref['initialization_hash'], 'Changed start')
        old = None
        if ref['sign']:
            p = reference/path.name
            old = timing.trace_columns(p.with_suffix('.json.npz'))
            independent = json.loads(p.read_bytes())['raw']
            require(timing.inspect(ref, independent, old) == verified[job],
                    'Different independent timeline')
        obs = observation(c, raw, ref, old, verified.get(job))
        if old is not None:
            m = obs['comparison']
            m['moments'] = aligned_moments(raw, independent, ref['sign'], m['throughS'])
        rows.append(dict(kg=kg, sign=sign, dt=dt, mission=mission, achievedRiseM=rise, fault=code,
                         executionCompleted=raw['execution_completed'], failure=raw['failure'],
                         failedTick=raw.get('last_tick'), prefix=runs.a.b.prefix(raw),
                         framesHash=DIGEST(raw['frames']), sensorsHash=DIGEST(raw['samples']),
                         inputHash=DIGEST(raw['inputs']), initialHash=DIGEST(raw['initialization']), **obs))
    by_key = {key(r): r for r in rows}
    for r in rows:
        require(r['prefix']['count'] == 76 and r['prefix'] == by_key[r['kg'],0,r['dt']]['prefix'],
                'Different quiet start')
    for kg, sign in sorted({(r['kg'],r['sign']) for r in rows}):
        pair = dict(kg=kg, sign=sign)
        pairs.append(pair)
        keys = [(kg, sign, dt) for dt in runs.PLAN['steps']]
        end = min(by_key[k]['comparison']['throughS'] for k in keys)
        pair['common'] = timing.compare(*(traces[k] for k in keys), end)
        pair['common'].pop('fullPeakDifferenceN')
        a, b = [by_key[k] for k in keys]
        if a['firstFaultS'] is not None and a['firstFaultS'] == b['firstFaultS']:
            pair['ownFault'] = timing.compare(*(traces[k] for k in keys), a['firstFaultS'])
            pair['ownFault'].pop('fullPeakDifferenceN')
    require(hashes == runs.inputs()[0] and original == cases.sources(), 'Source changed')
    files = {**original, 'scripts/common_partial.py': collector,
             'scripts/common_command.py': sha256(Path(__file__).read_bytes()).hexdigest()}
    return dict(sources=files, plan=cases.PLAN, rows=rows, pairs=pairs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    parser.add_argument('--reference', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report(args.folder, args.reference)
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
