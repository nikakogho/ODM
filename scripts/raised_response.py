"""Compare re-settled virtual starts and pulse response using the unchanged mission checks."""
import argparse
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path

import numpy as np

from scripts import raised_cases as trial
from scripts.roll_timing import DIGEST, require, compare


pulse = trial.geo.study
ROOT = trial.ROOT
OUTPUT = 'project/raised-response.json'
nominal = trial.runs.study.nominal


def read(path):
    return json.loads(path.read_bytes())


def start_shift(previous, row, original):
    kg, dt = row['kg'], row['dt']
    old = read(previous/f'{kg}-0-{round(dt*1e6)}.json')['raw']
    for field, name in [('inputs','input_hash'), ('frames','frames_hash'),
                        ('initialization','initialization_hash'), ('samples','trajectory_hash')]:
        require(DIGEST(old[field]) == original[name], 'Unmatched original '+field)
    a = row['eyeM']
    frame = old['frames'][0]
    b = [frame['lines'][k]['eye_m'] for k in ('left','right')]
    contact = old['summary']['row_audit']
    require(DIGEST(trial.adjust(old['inputs'])) == row['inputHash'], 'Unexpected input change')
    return dict(kg=kg, dt=dt, eyeChangeMm=((np.array(a)-b)*1000).tolist(),
                originalBelowMm=(frame['com_m'][1]-b[0][1])*1000,
                raisedBelowMm=(row['comM'][1]-a[0][1])*1000,
                comShiftMm=1000*math.dist(frame['com_m'], row['comM']),
                originalNormalN=contact['initial_normals_N'], newNormalN=row['loads'],
                contactShiftMm=max(1000*math.dist(x,y) for x,y in
                                   zip(row['tips'],contact['local_tips_m'],strict=True)),
                spanChangeMm=1000*(math.dist(*row['tips'])-math.dist(*contact['local_tips_m'])))


def momentum_z(frame, cfg):
    V = trial.geo.V
    y, center = frame['body_state_26'], frame['com_m']
    lower = sum(cfg[k]['mass_kg']*cfg[k]['lower_fraction'] for k in ('person','equipment'))
    total = sum(cfg[k]['mass_kg'] for k in ('person','equipment'))
    result = 0.
    for name, mass, j in (('lower',lower,0),('upper',total-lower,13)):
        p, q = y[j:j+3], V.quat_normalize(y[j+3:j+7])
        v, omega = y[j+7:j+10], y[j+10:j+13]
        inertia = tuple(mass*k*k for k in cfg['body'][name+'_radius_gyration_m'])
        spin = V.mat_vec(V.diagonal_world(q,inertia),omega)
        result += mass*V.cross(V.sub(p,center),V.sub(v,frame['com_velocity_m_per_s']))[2]+spin[2]
    return result


def coast(raw, sign, stop):
    frames = [f for f in raw['frames'] if 2.5 <= f['elapsed_s'] < stop]
    require(frames and frames[0]['elapsed_s']==2.5 and
            np.allclose(np.diff([f['elapsed_s'] for f in frames]), .02, rtol=0, atol=1e-12),
            'Missing post-release samples')
    z = np.array([sign*momentum_z(f,raw['inputs']) for f in frames])
    turns = np.array([trial.pc.prior.moments(f,sign)['netNm'] for f in frames])
    cumulative = np.r_[0.,np.cumsum((turns[:-1]+turns[1:])*.01)]
    return dict(throughS=frames[-1]['elapsed_s'], n=len(frames),
                atReleaseNms=float(z[0]), minNms=float(z.min()), lastNms=float(z[-1]),
                estimatedLineNms=float(cumulative[-1]), mostOpposingNms=float(cumulative.min()),
                maxDiscrepancyNms=float(max(abs(z-z[0]-cumulative))),
                opposingFrames=int(sum(turns < 0)))


def analyze(data, trace, row, quiet, start, old):
    raw = data['raw']
    kg, sign, dt = row['kg'], row['sign'], row['dt']
    require(start['startHash'] == DIGEST(raw['frames'][0]), 'Different first frame')
    ref = dict(kg=kg,sign=sign,dt=dt,input_hash=start['inputHash'],initialization_hash=start['initialHash'])
    trip, bad, samples = pulse.check(data, trace, quiet, ref)
    h = data['history']
    ctrl = np.flatnonzero(trace['controller'])
    angles = trace['tilt_rad'][ctrl]
    t = trace['time_s'][ctrl]
    after = np.flatnonzero(t >= 2.5)
    require(t[after[0]] == 2.5 and h[-1]['t'] == t[-1], 'Missing release or terminal reading')
    i = int(after[np.argmax(angles[after])])
    series = [[round(float(x), 6), round(float(a), 8)] for j,(x,a) in enumerate(zip(t,angles,strict=True))
              if x >= 1.5 and (j % 4 == 0 or j == i or j == len(t)-1)]
    outcome = nominal.baseline.compact(raw)
    checks = nominal.assess(outcome, dict(name=raw['name'],kg=kg,dt_s=dt,input_hash=start['inputHash'],
                            initialization_hash=start['initialHash'],initial_frame_hash=DIGEST(raw['frames'][:1])))
    require(checks.pop('matched_start'), 'Unmatched compact start')
    summary = raw.get('summary', {})
    end = float(trace['time_s'][-1])
    selected = trace['eligible'][:-1].astype(bool)
    gap = abs(trace['sent_left'][:-1]-trace['sent_right'][:-1])[selected]
    result = dict(**row, inputHash=DIGEST(raw['inputs']), initialHash=DIGEST(raw['initialization']),
                  startHash=start['startHash'], prefix=trial.runs.a.b.prefix(raw),
                  framesHash=DIGEST(raw['frames']), sensorsHash=DIGEST(samples),
                  appliedImpulseNms=data['impulse'], maxSentGapA=float(gap.max()),
                  endS=end, tripS=end if trip is not None else None, fault=data['fault'],
                  collectedTo=raw['failure'] or summary['terminal_state'],
                  executed=raw['execution_completed'], mission=checks['mission'],
                  energyPass=bad is None, energyJ={k:float(trace[k][-1]) for k in pulse.LIMITS},
                  checks=checks if raw['execution_completed'] else None,
                  missionChecks=outcome['decision']['checks'] if raw['execution_completed'] else None,
                  passed=raw['execution_completed'] and all(checks.values()),
                  finalRiseM=summary.get('achieved_rise_m'), maxRiseM=summary.get('maximum_rise_m'),
                  throughS=float(t[-1]), releaseRad=float(angles[after[0]]),
                  peakAfterRad=float(angles[i]), peakAfterS=float(t[i]), finalRad=float(angles[-1]),
                  peakRad=float(max(angles)), rateAtEnd=sign*h[-1]['lowerRateZ'],
                  minimumShare=h[-1]['minShare'], losses=h[-1]['losses'], maxUse=h[-1]['maxUse'])
    if old is not None:
        result['coast'] = coast(raw, sign, end)
        stop = min(end, old['tripS'])
        index = int(round(stop/.005))
        require(abs(t[index]-stop) < 1e-9, 'Unmatched controller tick')
        result['matched'] = dict(oldTripS=old['tripS'], throughS=stop,
                                 raisedRad=float(angles[index]), oldReleaseRad=old['releaseRad'],
                                 moments=pulse.after_release(data,sign,stop))
    return result, outcome, series


def report(folder, previous):
    starts = read(folder/'starts.json')
    hashes, grid, _ = trial.runs.inputs()
    identity = trial.sources()
    require(starts['inputs']==hashes and starts['sources']==identity and starts['plan']==trial.PLAN,
            'Different preflight')
    prepared = {(s['kg'],s['dt']):s for s in starts['starts']}
    original = read(ROOT/trial.pc.cases.probe.BASE)['rows']
    old = read(ROOT/pulse.OUTPUT)['rows']
    shifts = []
    for r in prepared.values():
        require(r['ready'] and r['startFault']=='NONE' and min(r['loads'])>0 and r['wrenchError']<=1e-7,
                'Failed start')
        match, = [o for o in original if (o['kg'],o['sign'],o['dt'])==(r['kg'],0,r['dt'])]
        shifts.append(start_shift(previous, r, match))
    rows, pairs, plots, grouped = [], [], [], {}
    for mode in trial.PLAN['modes']:
        quiet = {}
        for task in sorted(grid, key=lambda j:abs(j[1][1][1])):
            kg, sign, dt = task[1][1][:3]
            ref = None
            if sign:
                ref, = [o for o in old if (o['mode'],o['kg'],o['sign'],o['dt']) == (mode,kg,sign,dt)]
            data, trace = pulse.load(folder, mode, task, hashes, identity)
            if not sign:
                quiet[kg,dt] = dict(prefix=trial.runs.a.b.prefix(data['raw']))
            result, obs, series = analyze(data,trace,dict(mode=mode,kg=kg,sign=sign,dt=dt),
                                          quiet[kg,dt],prepared[kg,dt],ref)
            rows.append(result)
            grouped.setdefault((mode,kg,sign),{})[dt] = (trace,obs,result)
            if sign==1 and dt==.00025:
                plots.append(dict(mode=mode,kg=kg,values=series))
    require(set(grouped)==set(product(trial.PLAN['modes'],(60,120),(-1,0,1)))
            and len(rows)==24 and len(prepared)==4 and len(plots)==4, 'Grid changed')
    for (mode,kg,sign),steps in grouped.items():
        (a,oa,ra),(b,ob,rb) = [steps[dt] for dt in (.0005,.00025)]
        match = compare(a,b,min(ra['throughS'],rb['throughS']))
        full = nominal.baseline.pair(oa,ob)
        pairs.append(dict(mode=mode,kg=kg,sign=sign,throughCommon=match,
                          sameTrip=ra['tripS']==rb['tripS'],full=full,
                          passed=ra['passed'] and rb['passed'] and full['agreement']))
    require(hashes == trial.runs.inputs()[0] and identity == trial.sources(), 'Changed sources')
    for name in ('scripts/raised_response.py','scripts/contact_passive.py','scripts/roll_cases.py',
                 'simulation/src/odm_sim/stage08a_multibody_3d.py'):
        identity[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    return dict(sources=identity, plan=trial.PLAN, starts=starts['starts'],
                shifts=shifts, rows=rows, pairs=pairs, plots=plots)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    parser.add_argument('--previous', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    data = report(args.folder, args.previous)
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
