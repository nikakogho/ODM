"""Offline diagnostic of frame versus sensor status on the refined traces.

This preserves both streams and never updates or approves an earlier audit.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import span_refine as study, tilt_replay as tilt

ROOT = study.ROOT
SOURCE = study.PROTOCOL.with_name('summary.json')
OUTPUT = ROOT/'work/phase-boundary-v1/summary.json'


def inspect(raw, q):
    frames = raw['frames']
    samples = raw['samples'][1:]
    if len(frames)-len(samples) not in (0,1) or not samples:
        raise ValueError('Unpaired recording')
    events = []
    onset = next((i for i,s in enumerate(samples) if s['fault_code']!='NONE'),None)
    for i,(f,s) in enumerate(zip(frames[:len(samples)],samples,strict=True)):
        if (f['tick']!=i*160 and i<len(samples)-1 or
                f['elapsed_s']!=s['elapsed_i2_2c_s'] or
                f['tick']*raw['dt_s']!=f['elapsed_s'] or
                f['com_m']!=s['com_m'] or
                f['com_velocity_m_per_s']!=s['com_velocity_m_per_s']):
            raise ValueError('Inconsistent pose or timestamp')
        before = (f['phase'],f['fault'])
        after = (s['supervisor_state'],s['fault_code'])
        changed = before!=after
        if changed or (onset is not None and abs(i-onset)<=1):
            orientation = f['body_state_26'][3:7]
            events.append(dict(tick=f['tick'],t_s=f['elapsed_s'],frame=before,sensor=after,
                               different=changed,lower_q=orientation,angle_rad=tilt.tilt(orientation,q)))
    return dict(paired=len(samples),events=events)


def report():
    summary = json.loads(SOURCE.read_bytes())
    q = tilt.verified(tilt.CHECKPOINT,tilt.CHECKPOINT_SHA)['runtime']['body_state_26'][3:7]
    manifest = tilt.verified(tilt.SUMMARY,tilt.SUMMARY_SHA)['source_manifest']
    limit = tilt.verified(tilt.ASCENT,manifest[tilt.ASCENT])['fault_detection']['maximum_body_tilt']['value']
    traces = []
    for r in summary['rows']:
        path = study.TRACES/r['trace']['file']
        raw = tilt.verified(path,r['trace']['sha256'])
        if r['dt_s']!=.000125 or raw['dt_s']!=r['dt_s'] or any(
                tilt.digest(raw[k])!=r['trace'][k] for k in ('frames','samples')):
            raise ValueError('Log differs from the refinement')
        traces.append(dict(kg=r['kg'],sign=r['sign'],**inspect(raw,q)))
    paths = [Path(__file__),SOURCE,ROOT/tilt.CHECKPOINT,ROOT/tilt.ASCENT,
             ROOT/'simulation/scripts/run_e04_campaign.py',
             ROOT/'simulation/src/odm_sim/stage12a2_owned_kernel.py',
             ROOT/'simulation/src/odm_sim/stage12a_shared_timeline.py']
    return dict(scope=__doc__,hashes={p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest()
                                    for p in paths},reference_q=q,limit_rad=limit,traces=traces)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x',encoding='utf-8',newline='\n') as out:
        print(json.dumps(result,indent=2,allow_nan=False),file=out)
    print([r['paired'] for r in result['traces']])
