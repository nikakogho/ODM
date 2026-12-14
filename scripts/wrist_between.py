"""Matched forearm check at every remaining complete frame, no duplicate scheduled samples."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import numpy as np

from scripts import fixed_between as between, hand_replay as hand

ROOT = hand.ROOT
rig = hand.rig


def inputs():
    rows = []
    for clip in rig.source.PLAN['files']:
        raw = rig.source.load(clip,rig.LABELS+hand.EXTRA)
        ids, use, counts = between.complement(raw)
        valid = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in rig.LABELS])
        _, flags = hand.directions(raw,valid)
        p, check = rig.project(raw)
        if check!=json.loads(hand.replay.POSES.read_bytes())['counts'][clip]:
            raise ValueError('Changed projection')
        features, _ = rig.features(p)
        mid = dict(raw)
        for s in 'LR':
            mid[s+'WRA'] = (raw[s+'WRA']+raw[s+'WRB'])/2
        alt, _ = rig.project(mid)
        arms = {s:rig.unit(alt[s+'WRA']-alt[s+'ELB']) for s in 'LR'}
        if counts['between']!=len(ids):
            raise ValueError('Missing complete frames')
        for frame, i in zip(ids,np.flatnonzero(use),strict=True):
            rows.append(dict(clip=clip,frame=int(frame),flagged=bool(flags[i]),
                             pose=hand.replay.pose(features[i]),
                             arms={s: v[i].round(8).tolist() for s,v in arms.items()}))
    if len(rows)!=7248:
        raise ValueError('Unexpected schedule')
    return rows


def worker(rows):
    return hand.worker(rows,Path(__file__).with_suffix('.js'))


def summary(cases):
    result = dict(n=len(cases))
    for field in cases[0][2]['original']:
        pairs = [(r['original'][field],r['midpoint'][field]) for _,_,r in cases]
        result[field] = dict(original=sum(x for x,y in pairs), midpoint=sum(y for x,y in pairs),
                             added=pairs.count((False,True)),cleared=pairs.count((True,False)))
    # We evaluate this only when the arm-specific flag changes. Both totals
    # remain deliberately unknown for cases with unrelated crossings.
    result['wholeChanges'] = {key:sum(v['change']==sign for _,_,v in cases)
                              for sign,key in [(1,'added'),(-1,'cleared')]}
    result['newCases'] = [dict(build=name,frame=row['frame'],flagged=row['flagged'])
                          for row,name,v in cases if v['change']==1]
    return result


def report():
    rows = inputs()
    profiles = json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']
    parts = [rows[i:i+200] for i in range(0,len(rows),200)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        scores = [v for batch in pool.map(worker,parts) for v in batch]
    pairs = list(zip(rows,scores,strict=True))
    result = {}
    for clip in rig.source.PLAN['files']:
        cases = [(row,p['id'],v) for row,values in pairs if row['clip']==clip
                 for p,v in zip(profiles,values,strict=True)]
        result[clip] = dict(all=summary(cases),clean=summary([t for t in cases if not t[0]['flagged']]))
    return dict(source=rig.source.PLAN['files'],byClip=result)


if __name__=='__main__':
    (ROOT/'project/wrist-between.json').write_text(json.dumps(report(),indent=2,allow_nan=False)+'\n',
                                                  encoding='utf-8',newline='\n')
