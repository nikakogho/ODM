"""Audit the arm encounters and the effect of resetting the waist registration."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import pelvis_lock as replay

a = replay.a
ROOT,READ = a.ROOT,a.READ
OUTPUT = 'project/arm-gaps.json'
PROBES = (0,5,10,20,30)


def sources():
    name = 'scripts/arm_gap_report.py'
    return {**replay.sources(),name:sha256((ROOT/name).read_bytes()).hexdigest()}


def summarize(raw,locked,kg):
    t = raw['times'][kg]
    if len(set(map(tuple,t)))!=len(t) or list(raw['table'])!=list(locked['table']):
        raise ValueError('Changed clock or drawings')
    table = [r[kg] for r in raw['table'].values()]
    valid = np.array([[x is not None for x in group] for group in table])
    points = np.argwhere(valid)
    distances = np.array([[v['closest'] for v in table[i][j]] for i,j in points])
    hit = distances.min((1,2))<=1e-7
    clips = sorted({tuple(t[j]) for i,j in points[hit]})
    grouped = [(i,j,k,f) for i,j in points[hit] for k,v in enumerate(table[i][j]) for f in v['flags']]
    if len({(i,j) for i,j,_,_ in grouped})!=hit.sum() or any(f['side']!='L' for *_,f in grouped):
        raise ValueError('Review affected parts')
    if raw['resolution']==32:
        expected = READ(a.b.OUTPUT)['cases'][kg]['rows'][a.OPTION]
        if (len(points),int(hit.sum()),len(clips))!=(expected['retained'],expected['hits'],expected['frames']):
            raise ValueError('Changed comparison')
    def stats(key):
        return np.percentile([v[key] for *_,v in grouped],[0,50,100]).round(4).tolist()
    old = dict(scenes=len(points),hits=int(hit.sum()),clipFrames=clips,
               byModel=(distances.min(2)<=1e-7).sum(0).tolist(),
               armComparisons=len(grouped),markerLineMm=stats('marker'),upperMarkerMm=stats('upper'),
               shoulderShiftMm=stats('shoError'),elbowShiftMm=stats('elbError'),
               aligned={key:sum(f[key]<=1e-7 for *_,f in grouped) for key in ('alignShoulder','alignElbow')},
               probes=[dict(mm=mm,total=int((distances.min((1,2))<=mm+1e-7).sum()),
                            segments=(distances.min(1)<=mm+1e-7).sum(0).tolist(),
                            allModels=int((distances.min(2)<=mm+1e-7).all(1).sum())) for mm in PROBES])
    index = {tuple(pair):i for i,pair in enumerate(locked['times'])}
    ids = [index[tuple(v)] for v in t]
    offsets = {x['i']:x['delta'] for x in locked['offsets'][kg]}
    if ids!=list(offsets) or len(index)!=len(locked['times']):
        raise ValueError('Different frame set')
    old['leftOffsetMm'] = [round(offsets[index[k]][0],4) for k in clips]
    old['decimated'] = {str(n):[sum((k[1]%n)==j for k in clips) for j in range(n)] for n in (2,4)}
    other = [v[kg] for v in locked['table'].values()]
    paired = np.array([[r[i][4:] for i in ids] for r in other])
    ok = valid&((paired&a.w.WALL)==0).all(2)
    def count(mask):
        return int((mask&ok).sum())
    before = np.zeros(valid.shape,dtype=bool)
    before[valid] = hit
    after = ((paired&7)!=0).any(2)
    matched = dict(retained=count(True),lost=int(valid.sum()-ok.sum()),oldHits=count(before),
                   added=count(after&~before),removed=count(before&~after),hits=count(after),
                   lostHits=int((valid&~ok&before).sum()),
                   segments=[count(((paired&bit)!=0).any(2)) for bit in (1,2,4)])
    local = np.array([[v[:4] for v in group] for group in other])
    bits = local[:,:,:3]
    hits = (bits>0).any(2)
    broad = dict(frames=len(index),scenes=int(hits.size),hits=int(hits.sum()),profiles=int(hits.any(1).sum()),
                 distinct=int(hits.any(0).sum()),byModel=(bits>0).sum((0,1)).tolist(),
                 unanimous=int((bits>0).all(2).sum()),
                 onOld=int((hits[:,ids]&valid).sum()),
                 atOldFrames=[int(hits[:,index[k]].sum()) for k in clips],
                 segments=[int(((bits&bit)!=0).any(2).sum()) for bit in (1,2)],
                 probes=[dict(mm=mm,total=int(hits.sum() if not mm else (local[:,:,3]<=mm*10000).sum()))
                         for mm in PROBES])
    return dict(previous=old,matched=matched,local=broad)


def report(paths):
    identity = sources()
    results = {}
    for n,u,v in ((32,paths[0],paths[1]),(64,paths[2],paths[3])):
        raw,locked = READ(u),READ(v)
        if (raw['sources']!=a.sources() or locked['sources']!=replay.sources() or
                raw['resolution']!=n or locked['resolution']!=n or raw['option']!=a.OPTION):
            raise ValueError('Mismatched input')
        results[str(n)] = {k:summarize(raw,locked,k) for k in ('60','120')}
    if identity!=sources():
        raise ValueError('Changed inputs')
    return dict(sources=identity,cases=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths',type=Path,nargs=4)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.paths)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
