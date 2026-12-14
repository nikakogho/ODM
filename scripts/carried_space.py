"""Run the wearable envelope check on the pinned motion sample, in memory."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from statistics import median
from pathlib import Path
import math
import json
import subprocess
from scripts import rig_replay

ROOT = rig_replay.ROOT
LAYOUTS = ('pelvis', 'trunk', 'sides')


def node(payload):
    run = subprocess.run(['node', str(Path(__file__).with_suffix('.js'))], text=True,
                         input=json.dumps(payload, allow_nan=False), timeout=300,
                         capture_output=True, check=True)
    return json.loads(run.stdout)


def summary(rows):
    values = sorted(v['divergence'] for v in rows)
    out = dict(n=len(rows), divergence=dict(median=round(median(values), 4),
               p95=round(values[math.ceil(.95*len(rows))-1], 4), max=round(max(values), 4)))
    for key in LAYOUTS:
        hits = [v[key] for v in rows]
        out[key] = {k: sum(bool(h[k]) for h in hits) for k in ('body','harness','any')}
        out[key]['byPart'] = dict(sorted(Counter(p for h in hits for p in h['body']+h['harness']).items()))
    return out


def report():
    counts, samples = rig_replay.sample()
    if len(samples) != 662:
        raise ValueError('Replay schedule changed')
    cases = [s[2] for s in samples]
    with ThreadPoolExecutor(max_workers=3) as pool:
        parts = list(pool.map(node, [dict(frames=cases[i:i+221]) for i in range(0,len(cases),221)]))
    ids = [p['id'] for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
    series = {k: [r for part in parts for r in part[k]] for k in ids}
    if len(ids)!=13 or any(len(v)!=len(samples) for v in series.values()):
        raise ValueError('Incomplete cases')
    return dict(**node(dict(summary=True)), counts=counts,
                sampled=summary([r for v in series.values() for r in v]),
                byProfile={k:summary(v) for k,v in series.items()},
                byRecording={clip:summary([r for v in series.values()
                    for r,s in zip(v,samples,strict=True) if s[0]==clip]) for clip in counts})


if __name__ == '__main__':
    (ROOT/'project/carried-space.json').write_text(json.dumps(report(),indent=2)+'\n',encoding='utf-8',newline='\n')
