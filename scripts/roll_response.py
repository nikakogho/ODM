"""Compare two independent virtual drives during mirrored side disturbances."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from unittest.mock import patch

import numpy as np

from scripts import roll_cases as runs, central_pull as pull

OUTPUT = 'project/roll-response.json'
ROOT = runs.ROOT


def motion(raw):
    frames, samples = raw['frames'], raw['samples'][1:]
    trace = []
    for f, s in zip(frames, samples):
        pair = [f['lines'][k] for k in ('left', 'right')]
        if (f['elapsed_s'] != s['elapsed_i2_2c_s'] or
                any(x['tension_n'] != s[side+'_tension_n'] for x, side in zip(pair, ('left','right')))):
            raise ValueError('Frame and tension mismatch')
        if f['fault'] != 'NONE' or s['fault_code'] != 'NONE':
            break
        trace.append(pair)
    if not trace:
        raise ValueError('No samples before fault')
    def get(key):
        return np.array([[side[key] for side in pair] for pair in trace])
    forces = get('tension_n')
    eyes, fixed = 1000*get('eye_m'), 1000*get('anchor_m')
    values = pull.compare(eyes, fixed, forces)
    direction = (fixed-eyes)/pull.norm(fixed-eyes)[:, :, None]
    net = (direction*forces[:, :, None]).sum(axis=1)
    missed = values['sharedMomentNmPerKn']*pull.norm(net)/1000
    tips = raw['summary']['row_audit']['local_tips_m']
    law = runs.study.span_replay.contact_law()
    loads = np.array([[hit[1] for hit in runs.study.span_replay.contacts(f['body_state_26'], tips, law)]
                      for f in frames[:len(trace)]])
    total = loads.sum(axis=1)
    share = np.divide(loads.min(axis=1), total, out=np.zeros_like(total), where=total > 0)
    _, gap = pull.turns.decompose(get('paid_m'))
    diff = forces[:, 0]-forces[:, 1]
    return dict(n=len(trace), throughS=frames[len(trace)-1]['elapsed_s'],
                peakMissedNm=round(float(max(missed)), 6), minimumSampleShare=round(float(min(share)), 8),
                travelGapMm=round(float(max(abs(gap))*1000), 6),
                tensionGapN=round(float(max(abs(diff))), 6),
                signedPeakN=round(float(diff[np.argmax(abs(diff))]), 6),
                **pull.maxima(values))


def report(folder):
    hashes, grid, base = runs.inputs()
    prior = json.loads((ROOT/runs.a.OUTPUT).read_bytes())
    controls = {(r['kg'], r['dt']): r for r in prior['rows'] if r['scale'] == runs.PLAN['scale']}
    outputs, observations = [], []
    for task in grid:
        d = json.loads((folder/runs.name(task)).read_bytes())
        kg, sign, dt = task[1][1][:3]
        item, raw = d['result'], d['raw']
        case = item['case']
        if (d['hashes'] != hashes or d['protocol'] != runs.PLAN
                or (item['kg'], item['sign'], item['dt_s']) != (kg, sign, dt)
                or not d['record']['onlySpeedChanged']):
            raise ValueError('Unmatched checkpoint')
        for field, key in [('frames', 'frames_hash'), ('samples', 'trajectory_hash'),
                           ('inputs', 'input_hash'), ('initialization', 'initialization_hash')]:
            if runs.a.b.digest(raw[field]) != case[key]:
                raise ValueError('Saved evidence changed')
            if not sign and controls[kg, dt][key] != case[key]:
                raise ValueError('Quiet replay changed')
        outputs.append((item, d['compact']))
        observations.append(dict(motion=motion(raw), exposure=case['exposure'],
                                 energyChecks=case['numerical_gates'],
                                 mismatchJ=raw['energy']['maximum_interface_mismatch_j'],
                                 peakSampledTilt=case['peak_sampled_rad'],
                                 frameCount=case['frame_count'], sensorCount=case['sample_count'],
                                 firstFrameFault=case['first_frame_fault_s'], peakRiseM=d['record']['maximum']))
    with patch.dict(runs.a.study.PLAN, lower=[runs.PLAN['lower']]):
        rows, pairs = runs.a.study.reduce([item for ratio, item in grid], outputs, base)
    for row, obs in zip(rows, observations, strict=True):
        row.update(obs)
        row['checks']['matchesOlderHeavyStart'] = row['checks'].pop('matched_start')
    if hashes != runs.inputs()[0]:
        raise ValueError('Sources changed during reduction')
    for path in ('scripts/central_pull.py', 'scripts/turn_travel.py', 'scripts/roll_response.py'):
        hashes[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    return dict(sources=hashes, plan=runs.PLAN, quietHashesMatched=True, rows=rows, pairs=pairs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--folder', required=True, type=Path)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
