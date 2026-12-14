"""Audit bands separately from the adjoining panels in the full-body drawing."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
from collections import Counter
from scripts import rig_population as pop

ROOT = pop.ROOT


def calculate(frames):
    result = subprocess.run(['node', str(Path(__file__).with_suffix('.js'))],
                            input=json.dumps(frames, allow_nan=False), text=True,
                            capture_output=True, check=True, timeout=240)
    return json.loads(result.stdout)


def summarize(rows):
    out = dict(n=len(rows))
    for key in ('old', 'next', 'inward', 'outward'):
        scores = [r[key] for r in rows]
        counts = {k: sum(s['flags'][k] for s in scores) for k in scores[0]['flags']}
        peaks = {k: round(max(s[k] for s in scores), 5) for k in ('drift','growth','shortening')}
        out[key] = dict(counts=counts, peaks=peaks, parts=dict(Counter(
            hit for s in scores for hit in s['hits'])))
    for flag in ('any','band','body','fold'):
        pairs = [(r['old']['flags'][flag], r['next']['flags'][flag]) for r in rows]
        out[flag] = dict(added=pairs.count((False, True)), removed=pairs.count((True, False)))
    for key in ('inward','outward'):
        pairs = [(r['next']['flags']['any'], r[key]['flags']['any']) for r in rows]
        out[key]['vsShaped'] = dict(added=pairs.count((False,True)), removed=pairs.count((True,False)))
    return out


def report():
    _, samples = pop.replay.sample()
    groups = json.loads((ROOT/'project/rig-poses.json').read_bytes())['poses']
    # The first request is the standing reference and the pooled poses.
    frames = ['stand', *groups, *(s[2] for s in samples)]
    size = (len(frames)+2)//3
    with ThreadPoolExecutor(max_workers=3) as pool:
        parts = list(pool.map(calculate, [frames[i:i+size] for i in range(0,len(frames),size)]))
    series = {k:[r for piece in parts for r in piece[k]] for k in parts[0]}
    if len(series)!=13 or any(len(v)!=len(frames) for v in series.values()):
        raise ValueError('Incomplete comparison')
    offset = 1+len(groups)
    data = dict(standing=summarize([v[0] for v in series.values()]),
                pooled=summarize([r for v in series.values() for r in v[1:offset]]),
                sampled=summarize([r for v in series.values() for r in v[offset:]]),
                byProfile={k:summarize(v[offset:]) for k,v in series.items()},
                byRecording={k:summarize([r for v in series.values()
                                         for r,s in zip(v[offset:],samples,strict=True) if s[0]==k])
                             for k in sorted({s[0] for s in samples})})
    control = json.loads((ROOT/'project/rig-population.json').read_bytes())['overall']
    baseline = data['sampled']['old']['counts']
    if baseline['body']!=control['body'] or baseline['fold']!=control['self']:
        raise ValueError('Panel control mismatch')
    return data


if __name__ == '__main__':
    (ROOT/'project/rig-bands.json').write_text(json.dumps(report(),indent=2)+'\n',encoding='utf-8',newline='\n')
