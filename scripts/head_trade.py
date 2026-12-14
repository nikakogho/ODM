"""Stress the standing switch on the four affected builds. Save only paired summaries."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import numpy as np
from scripts import head_zero as zero

ROOT, JS = zero.ROOT, Path(__file__).with_suffix('.js')
shift = zero.shift
head = shift.motion.head
NAMES = ('long','half','short')


def hashes():
    names = ('scripts/head_trade.js','scripts/head_trade.py','project/head-zero.json')
    return {**zero.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def selected():
    tasks, held = shift.shape.inputs()
    old = json.loads((ROOT/'project/head-outline.json').read_bytes())
    jobs = [dict(task=t, power=old['folds'][label]['power'])
            for label,(rows,_) in shift.outline.groups(tasks,held).items() for t in rows]
    with ThreadPoolExecutor(max_workers=5) as pool:
        chunks = pool.map(shift.call,[jobs[i:i+200] for i in range(0,len(jobs),200)])
        rows = [r for group in chunks for r in group]
    return [t for t,r in zip(jobs,rows,strict=True) if r['changed']]


def inputs():
    frames = zero.centred(shift.frames())
    tracks = shift.motion.inputs()
    arms = [r for r in head.motion.hand_replay.inputs() if r.get('scheduled')]
    chosen = []
    for clip,(points,_) in tracks.items():
        raw = head.rig.source.load(clip,head.rig.LABELS+head.HEAD)
        projected, _ = head.rig.project(raw)
        schedule, _ = head.motion.hand_replay.replay.scheduled(raw)
        extras = head.project_extra(raw,projected)
        complete = np.logical_and.reduce([np.isfinite(v[schedule]).all(axis=1) for v in extras.values()])
        subset = [i for i,r in enumerate(arms) if r['clip']==clip]
        ids = np.array(subset)[complete]
        other, = set(tracks)-{clip}
        def lengths(values):
            return head.lengths(dict(zip(head.HEAD,values.transpose(1,0,2),strict=True)))
        keep = (abs(lengths(points)/np.median(lengths(tracks[other][0]),axis=0)-1)<=.10).all(axis=1)
        chosen.extend(ids[keep].tolist())
    if len(arms)!=662 or len(chosen)!=451 or [arms[i]['clip'] for i in chosen]!=[r['clip'] for r in frames]:
        raise ValueError('Clock mismatch')
    return frames, arms, chosen


def call(payload):
    job = subprocess.run(['node',str(JS)],input=json.dumps(payload,allow_nan=False),text=True,
                         capture_output=True,check=True,timeout=270)
    return json.loads(job.stdout)


def summary(rows,limbs):
    # rows: drawing x assumption x [suspect, long, half, short]. limbs: drawing x wrist x setting.
    clean = ~rows[:,:,0].any(axis=1)
    out = dict(n=len(rows),consistentBody=int(clean.sum()))
    for i,key in enumerate(NAMES,1):
        hits = rows[:,:,i]
        resolved = rows[:,:,1].all(axis=1)&~hits.any(axis=1)&clean
        added = ~rows[:,:,1].any(axis=1)&hits.all(axis=1)&clean
        arm = limbs[:,:,i-1]
        extra = arm&~limbs[:,:,0]
        out[key] = dict(always=int(hits.all(axis=1).sum()),ever=int(hits.any(axis=1).sum()),
                        alwaysWithoutBodyFlag=int((clean&hits.all(axis=1)).sum()),
                        resolved=int(resolved.sum()),introduced=int(added.sum()),
                        resolvedWithNewArm=int((resolved&extra.any(axis=1)).sum()),
                        extraArmBoth=int(extra.all(axis=1).sum()),
                        extraArmEither=int(extra.any(axis=1).sum()),
                        extraArmBothWithoutBodyFlag=int((extra.all(axis=1)&clean).sum()))
    return out


def report():
    before = hashes()
    frames, arms, indices = inputs()
    payload = [[r['pose'],r['arms']] for r in arms]
    with ThreadPoolExecutor(max_workers=4) as pool:
        parts = list(pool.map(call,[dict(**job,frames=frames,arms=payload) for job in selected()]))
    if len(parts)!=4:
        raise ValueError('Changed survey group')
    old = json.loads((ROOT/'project/head-zero.json').read_bytes())['changed']
    result = dict(sources=before,builds=len(parts))
    for n in ('28','56'):
        p = result[n] = {}
        for key in ('standing','neck'):
            p[key] = np.array([v[n][key] for v in parts]).sum(axis=0).tolist()
        rows = np.array([v[n]['rows'] for v in parts],dtype=bool)
        limbs = np.array([v[n]['limbs'] for v in parts],dtype=bool)
        if rows.shape!=(4,451,12,4) or limbs.shape!=(4,662,2,3):
            raise ValueError('Unexpected dimensions')
        union = np.array([v[n]['standing'] for v in parts]) | np.array([v[n]['neck'] for v in parts])
        p['standingEither'] = union.sum(axis=0).tolist()
        if not union[:,0].all() or union[:,2].any():
            raise ValueError('Unexpected standing control')
        check = rows[:,:,:3,1]&~rows[:,:,:3,0]
        if int(check.all(axis=-1).sum())!=old[n]['pooled']['aloneAll']:
            raise ValueError('Original crossings changed')
        p['limbs'] = {}
        for i,mode in enumerate(('original','midpoint')):
            v = limbs[:,:,i,:].reshape(-1,3)
            p['limbs'][mode] = {k:dict(total=int(v[:,j].sum()),added=int((v[:,j]&~v[:,0]).sum()),
                                      cleared=int((~v[:,j]&v[:,0]).sum())) for j,k in enumerate(NAMES)}
        p['grid'] = summary(rows.reshape(-1,12,4),limbs[:,indices].reshape(-1,2,3))
        p['byClip'] = {}
        for c in sorted(set(r['clip'] for r in frames)):
            keep = [r['clip']==c for r in frames]
            p['byClip'][c] = summary(rows[:,keep].reshape(-1,12,4),limbs[:,indices][:,keep].reshape(-1,2,3))
        result.setdefault('_rows',[]).append(rows.reshape(-1,12,4))
        result.setdefault('_arms',[]).append(limbs[:,indices].reshape(-1,2,3))
    result['across'] = summary(np.concatenate(result.pop('_rows'),axis=1),np.concatenate(result.pop('_arms'),axis=1))
    if before!=hashes():
        raise ValueError('Changed sources')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new destination')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(json.dumps(result,indent=2,allow_nan=False),file=dest)
