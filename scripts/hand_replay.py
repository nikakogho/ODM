"""Compare hand direction assumptions on the original marker clock and group assignments."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import subprocess
import numpy as np

from scripts import rig_replay as replay
rig = replay.rig
ROOT = replay.ROOT
MODES = ('original', 'left', 'right', 'both')
EXTRA = ['LWRB', 'RWRB', 'LFIN', 'RFIN']


def directions(raw, valid):
    p = {k: v[valid] for k, v in raw.items()}
    x = rig.unit(p['RBWT'] - p['LBWT'])
    y = rig.unit(np.cross(x, p['RFWT'] - p['RBWT']))
    z = np.cross(y, x)
    hands = {}
    flags = np.zeros(len(x), dtype=bool)
    for side in 'LR':
        a, b, tip = (p[side+k] for k in ('WRA', 'WRB', 'FIN'))
        span = np.linalg.norm(a-b, axis=1)
        if not np.isfinite([a, b, tip]).all() or (span < 1e-6).any():
            raise ValueError('Changed marker availability. Review before replay.')
        flags |= abs(span / np.median(span) - 1) > .20
        ray = rig.unit(tip - (a+b)/2)
        hands[side] = np.stack([rig.dot(ray, v) for v in (x,y,z)], axis=1)
    return hands, flags


def inputs():
    library = json.loads(replay.POSES.read_bytes())
    counts, check = replay.sample()
    clips, arrays, bins, selected, flags = [], [], [], [], []
    hands = {s: [] for s in 'LR'}
    arms = {s: [] for s in 'LR'}
    for clip in counts:
        raw = rig.source.load(clip, rig.LABELS + EXTRA)
        valid = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in rig.LABELS])
        rays, unusual = directions(raw, valid)
        points, _ = rig.project(raw)
        centered = dict(raw)
        for s in arms:
            centered[s+'WRA'] = (raw[s+'WRA']+raw[s+'WRB'])/2
        mid, _ = rig.project(centered)
        if len(mid['LWRA'])!=len(points['LWRA']):
            raise ValueError('Changed midpoint schedule')
        for s in arms:
            arms[s].extend(rig.unit(mid[s+'WRA']-mid[s+'ELB']))
        a, b = rig.features(points)
        arrays.append(a)
        bins.append(b)
        selected.extend(replay.scheduled(raw)[0])
        clips.extend([clip]*len(a))
        flags.extend(unusual)
        for s in hands:
            hands[s].extend(rays[s])
    vectors, category, clips = np.concatenate(arrays), np.concatenate(bins), np.array(clips)
    hands = {s: np.array(v) for s,v in hands.items()}
    arms = {s: np.array(v) for s,v in arms.items()}
    turn = np.degrees(np.arctan2(vectors[:,1,2], vectors[:,1,0]))
    lo, hi = np.percentile(turn[category==0], [5,95])
    category[(category==0)&(turn>=hi)] = 4
    category[(category==0)&(turn<=lo)] = 5
    groups = np.full(len(clips), '', dtype=object)
    poses = []
    for cat, names in enumerate(rig.GROUPS):
        indices = np.flatnonzero(category==cat)
        labels = rig.clusters(vectors[indices], len(names))
        for j, (name, label) in enumerate(names):
            ix = indices[labels==j]
            groups[ix] = name
            pose = rig.summarize(vectors[ix], clips[ix], name, label)
            if pose != library['poses'][len(poses)]:
                raise ValueError('Original pose mismatch')
            medians = {s: rig.median(v[ix,None,:])[0].round(8).tolist() for s,v in hands.items()}
            arm_medians = {s: rig.median(v[ix,None,:])[0].round(8).tolist() for s,v in arms.items()}
            poses.append(dict(pose=pose, hands=medians, arms=arm_medians, group=name, viewer=True))
    if not groups.all():
        raise ValueError('Missing group')
    rows = []
    for i in np.flatnonzero(np.array(selected) | (groups=='left-bent')):
        rows.append(dict(clip=str(clips[i]), group=groups[i], pose=replay.pose(vectors[i]),
                         hands={s: v[i].round(8).tolist() for s,v in hands.items()},
                         arms={s: v[i].round(8).tolist() for s,v in arms.items()},
                         flagged=bool(flags[i]), scheduled=bool(selected[i]), viewer=False))
    if [(r['clip'],r['group'],r['pose']) for r in rows if r['scheduled']] != check:
        raise ValueError('Changed schedule or assignment')
    return rows + poses


def worker(rows, js=Path(__file__).with_suffix('.js')):
    proc = subprocess.run(['node', str(js)],
                          input=json.dumps(rows, allow_nan=False), text=True,
                          capture_output=True, timeout=360)
    if proc.returncode:
        raise ValueError(proc.stderr[:500])
    parts = json.loads(proc.stdout)
    if len(parts)!=13 or any(len(p)!=len(rows) for p in parts):
        raise ValueError('Incomplete builds')
    return list(zip(*parts, strict=True))


def summary(rows):
    out = dict(n=len(rows))
    for k in rows[0]['original']:
        a = [r['original'][k] for r in rows]
        pairs = out[k] = dict(original=sum(a))
        for mode in MODES[1:]:
            vals = [r[mode][k] for r in rows]
            both = sum(x and y for x,y in zip(a, vals, strict=True))
            pairs[mode] = dict(total=sum(vals), added=sum(vals)-both, cleared=sum(a)-both)
    return out


def report():
    requests = inputs()
    batches = [requests[i:i+185] for i in range(0,len(requests),185)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        runs = [row for part in pool.map(worker,batches) for row in part]
    paired = list(zip(requests,runs,strict=True))
    def collect(predicate):
        return summary([case for r,group in paired if predicate(r) for case in group])
    sampled = [(r,group) for r,group in paired if r.get('scheduled')]
    def clip(name=None, clean=False):
        return summary([case for r,group in sampled if (name is None or r['clip']==name)
                        and not (clean and r['flagged']) for case in group])
    sampled_report = clip()
    if sampled_report['n']!=8606 or sampled_report['harness']['original']!=1389 or sampled_report['gear']['original']:
        raise ValueError('Baseline changed')
    by_clip = {k:dict(all=clip(k), clean=clip(k,True)) for k in rig.source.PLAN['files']}
    bent = collect(lambda r: not r['viewer'] and r['group']=='left-bent')
    if bent['n']!=858:
        raise ValueError('Changed bent-elbow sample')
    viewer = collect(lambda r:r['viewer'])
    if viewer['n']!=208 or viewer['harness']['original']!=18:
        raise ValueError('Viewer baseline changed')
    eligible = [mode for mode in MODES[1:] if
                all(bent[k][mode]['total'] < bent[k]['original'] for k in ('leftTrunk','leftShoulder'))
                and all(not series[k][mode]['added'] for section in by_clip.values()
                        for series in section.values() for k in ('trunk','harness','gear'))]
    return dict(source=rig.source.PLAN['files'],sampled=sampled_report,clean=clip(clean=True),
                byClip=by_clip,bent=bent,viewer=viewer,eligible=eligible,
                directions={r['group']:r['hands'] for r in requests if r['viewer']},
                byPose={r['group']:summary(group) for r,group in paired if r['viewer']})


if __name__=='__main__':
    (ROOT/'project/hand-replay.json').write_text(json.dumps(report(),indent=2,allow_nan=False)+'\n',
                                                 encoding='utf-8',newline='\n')
