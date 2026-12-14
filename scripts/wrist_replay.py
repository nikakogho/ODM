"""Explore changing the forearm direction, keeping pose groups and the clock fixed."""
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from scripts import hand_replay as hand


def worker(rows):
    return hand.worker(rows,Path(__file__).with_suffix('.js'))


def summary(rows):
    out = dict(n=len(rows))
    for key in rows[0]['original']:
        field = out[key] = dict(original=sum(row['original'][key] for row in rows))
        for mode in ('midpoint','combined'):
            pairs = [(row['original'][key], row[mode][key]) for row in rows]
            field[mode] = dict(total=sum(y for x,y in pairs),added=pairs.count((False,True)),
                               cleared=pairs.count((True,False)))
    return out


def report():
    rows = hand.inputs()
    batches = [rows[i:i+185] for i in range(0,len(rows),185)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        cases = [v for block in pool.map(worker,batches) for v in block]
    pairs = list(zip(rows,cases,strict=True))
    def collect(cond):
        return summary([case for row,items in pairs if cond(row) for case in items])
    prior = json.loads((hand.ROOT/'project/hand-replay.json').read_bytes())
    runs = dict(sampled=collect(lambda r:r.get('scheduled')),
                clean=collect(lambda r:r.get('scheduled') and not r['flagged']),
                bent=collect(lambda r:not r['viewer'] and r['group']=='left-bent'),
                viewer=collect(lambda r:r['viewer']))
    for k,v in runs.items():
        if v['n']!=prior[k]['n'] or any(v[key]['original']!=prior[k][key]['original']
            for key in ('harness','handHarness','trunk','shoulder','gear')):
            raise ValueError('Baseline mismatch')
    by_clip = {k:collect(lambda r:r.get('scheduled') and r['clip']==k) for k in prior['source']}
    return dict(**runs,byClip=by_clip,arms={r['group']:r['arms'] for r in rows if r['viewer']},
                byPose={r['group']:summary(c) for r,c in pairs if r['viewer']})


if __name__=='__main__':
    (hand.ROOT/'project/wrist-replay.json').write_text(json.dumps(report(),indent=2,allow_nan=False)+'\n',
                                                      encoding='utf-8',newline='\n')
