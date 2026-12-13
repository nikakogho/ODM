"""Check complete archived frame/sample pairs. Never synthesize a final reading."""
import argparse
import json
from pathlib import Path

from scripts.tilt_replay import digest, ROOT


def classify(trace):
    frames,raw,s = trace['frames'],trace['samples'],trace['summary']
    if len(raw)<3 or raw[0]['elapsed_i2_2c_s']!=0 or raw[1]['elapsed_i2_2c_s']!=0:
        raise ValueError('Expected initialization and controller samples at zero')
    samples = raw[1:]
    if len(frames)-len(samples) not in (0,1):
        raise ValueError('Unexpected frame count')
    previous = -1.
    for frame,sample in zip(frames[:len(samples)],samples,strict=True):
        t = frame['elapsed_s']
        if t!=sample['elapsed_i2_2c_s'] or not t>previous:
            raise ValueError('Unmatched or repeated interior timestamp')
        if previous>=0 and abs(t-previous-.02)>1e-8:
            if frame is not frames[-1] or t-previous>.02 or not s['completed']:
                raise ValueError('Sample cadence changed')
        if (frame['com_m']!=sample['com_m'] or frame['fault']!=sample['fault_code']
                or frame['com_velocity_m_per_s']!=sample['com_velocity_m_per_s']):
            raise ValueError('Sampled states disagree')
        previous = t
    end = frames[-1]
    gap = end['elapsed_s']-previous
    if (not abs(end['elapsed_s']-s['elapsed_time_s'])<1e-8 or end['com_m']!=s['final_com_m']
            or end['fault']!=s['fault_code']):
        raise ValueError('Missing or inconsistent terminal state')
    kind = 'paired'
    if len(frames)>len(samples):
        if end==frames[-2]:
            kind = 'duplicate'
        elif 0<gap<.02 and s['fault_code']!='NONE' and not s['completed']:
            kind = 'unsampled_fault'
        else:
            raise ValueError('Unexplained final frame')
    return dict(kind=kind,paired=len(samples),last_sample_s=previous,terminal_s=end['elapsed_s'],
                terminal_sensor_available=kind!='unsampled_fault',frames_hash=digest(frames),
                trajectory_hash=digest(raw))


def report(folder):
    checks = []
    for name in ('contact-passive-v1','span-motion-v1'):
        data = json.loads((ROOT/'work'/name/'summary.json').read_bytes())
        if not data['sources_unchanged']:
            raise ValueError('Unverified source')
        if name=='span-motion-v1':
            traces = [(r['trace_file'],r) for r in data['rows']]
            fine = json.loads((ROOT/'work/span-disturbance-v1/control-result.json').read_bytes())['row']
            traces.append((fine['trace_file'],fine))
        else:
            traces = [(f"fixed-{r['kg']:g}kg-{r['dt_s']*1000:g}ms.json",r) for r in data['fixed']]
            control, = [r for r in data['active'] if r['kg']==90 and r['dt_s']==.0005]
            traces.append(('active-90kg-0.5ms.json',control))
        for file,row in traces:
            raw = json.loads((folder/name/file).read_bytes())
            result = classify(raw)
            if (row['trajectory_hash']!=result['trajectory_hash'] or raw['summary']!=row['summary']
                    or digest(raw['frames'][:1])!=row['initial_frame_hash']
                    or ('frames_hash' in row and result['frames_hash']!=row['frames_hash'])):
                raise ValueError('Archive digest or summary differs')
            checks.append(dict(study=name,file=file,**result))
    return checks


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,default=ROOT/'tmp')
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    results = report(args.folder)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x',encoding='utf-8',newline='\n') as out:
        print(json.dumps(results,indent=2,allow_nan=False),file=out)
