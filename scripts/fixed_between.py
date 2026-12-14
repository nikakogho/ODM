"""Fixed-size panel motion at all complete frames omitted by the every-twelfth schedule."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess

import numpy as np

from scripts import fixed_motion as original

replay = original.replay
rig = replay.rig
ROOT = replay.ROOT
JS = Path(__file__).with_suffix('.js')
PROFILES = ROOT/'project/rig-profiles.json'


def sources():
    paths = [Path(__file__), JS, PROFILES, replay.POSES,
             *(Path(m.__file__) for m in (replay, rig, rig.source, original)),
             *(ROOT/'desk'/name for name in ('fixed.js','carried.js','rig-model.js','rig-bands.js','rig-panels.js'))]
    return {path.relative_to(ROOT).as_posix():sha256(path.read_bytes()).hexdigest() for path in paths}


def complement(raw):
    selected, original_counts = replay.scheduled(raw)
    complete = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in rig.LABELS])
    ids = np.flatnonzero(complete)
    if not np.array_equal(selected, ids % 12 == 0):
        raise ValueError('Changed schedule')
    return ids[~selected], ~selected, dict(total=len(complete), incomplete=int((~complete).sum()),
                                          scheduled=original_counts['kept'], between=int((~selected).sum()))


def samples():
    library = json.loads(replay.POSES.read_bytes())
    if library['hashes'] != rig.source.PLAN['files'] or replay.STRIDE != 12:
        raise ValueError('Recording or stride changed')
    frames, counts = [], {}
    for name in library['hashes']:
        raw = rig.source.load(name, rig.LABELS)
        ids, mask, counts[name] = complement(raw)
        p, check = rig.project(raw)
        if check != library['counts'][name]:
            raise ValueError('Changed frame selection')
        features, _ = rig.features(p)
        frames.extend((name,int(i),replay.pose(v)) for i,v in zip(ids,features[mask],strict=True))
    if sum(c['scheduled'] for c in counts.values()) != 662:
        raise ValueError('Unexpected original count')
    return counts, frames


def worker(poses):
    result = subprocess.run(['node',str(JS)],text=True,input=json.dumps(poses,allow_nan=False),
                            capture_output=True,check=True,timeout=225)
    return json.loads(result.stdout)


def summary(rows):
    out = dict(n=len(rows))
    for mode in ('trunk','pivot'):
        series = [v[mode] for _,_,v in rows]
        out[mode] = dict(rms=original.stats([r['rms'] for r in series]),
                         **{k:sum(r[k] for r in series) for k in ('body','harness','any')})
    def delta(row):
        return row[2]['pivot']['rms']-row[2]['trunk']['rms']
    def extreme(row):
        ident, frame, scores = row
        return dict(profile=ident,frame=frame,change=round(delta(row),6),
                    **{m:round(scores[m]['rms'],6) for m in ('trunk','pivot')})
    def p95(mode):
        return sorted(r[mode]['rms'] for _,_,r in rows)[math.ceil(.95*len(rows))-1]
    diffs = [delta(r) for r in rows]
    pairs = [(r['trunk']['any'],r['pivot']['any']) for _,_,r in rows]
    out.update(addedVsTorso=pairs.count((False,True)),removedVsTorso=pairs.count((True,False)),
               worse=sum(d>0 for d in diffs), better=sum(d<0 for d in diffs), tied=diffs.count(0),
               p95Lower=p95('pivot')<p95('trunk'), worstIncrease=extreme(max(rows,key=delta)),
               worstPivot=extreme(max(rows,key=lambda r:r[2]['pivot']['rms'])))
    return out


def report():
    hashes = sources()
    ids = [p['id'] for p in json.loads(PROFILES.read_bytes())['profiles']]
    if len(ids)!=13 or len(set(ids))!=13:
        raise ValueError('Profiles changed')
    counts, frames = samples()
    print(counts, len(frames)*len(ids), 'matched cases', flush=True)
    width = math.ceil(len(frames)/4)
    groups = [[v for _,_,v in frames[i:i+width]] for i in range(0,len(frames),width)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        parts = list(pool.map(worker, groups))
    for part, group in zip(parts, groups, strict=True):
        if list(part)!=ids or any(len(v)!=len(group) for v in part.values()):
            raise ValueError('Missing profiles or scores')
    by_clip = {}
    for clip in counts:
        profiles = {}
        for ident in ids:
            scores = (r for part in parts for r in part[ident])
            profiles[ident] = [(ident,i,r) for (name,i,_),r in zip(frames,scores,strict=True) if name==clip]
        by_clip[clip] = dict(**summary([r for runs in profiles.values() for r in runs]),
                             byProfile={i:summary(rows) for i,rows in profiles.items()})
    if sources()!=hashes:
        raise ValueError('Sources changed during comparison')
    return dict(scope=__doc__,hashes=hashes,recordings=rig.source.PLAN['files'],
                counts=counts,byRecording=by_clip,
                passed=all(c['p95Lower'] and c['addedVsTorso']==0 for c in by_clip.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    path = parser.parse_args().output
    if path.exists():
        parser.error('Fresh output required')
    payload = json.dumps(report(),indent=2,allow_nan=False)
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        print(payload,file=stream)
