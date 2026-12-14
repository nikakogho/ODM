"""Upper arms only. Check all complete orientations, including the original sample."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from scripts import fixed_between as between, hand_replay as hand

PROJECT = hand.ROOT/'project'


def summarize(rows):
    out = dict(n=len(rows),tapered=sum(row['tapered'] for row in rows))
    for key in ('dip','trim'):
        pairs = [(row['tapered'],row[key]) for row in rows]
        out[key] = dict(total=sum(b for a,b in pairs),added=pairs.count((False,True)),
                        cleared=pairs.count((True,False)),
                        persistent=sum(row.get(key+'Persistent',False) for row in rows))
    return out


def report():
    _, baseline = between.replay.sample()
    counts, extra = between.samples()
    frames = baseline + extra
    groups = [[q for _,_,q in frames[i:i+200]] for i in range(0,len(frames),200)]
    with ThreadPoolExecutor(max_workers=5) as pool:
        parts = pool.map(lambda batch:hand.worker(batch,Path(__file__).with_suffix('.js')),groups)
        rows = [r for part in parts for r in part]
    if len(rows)!=7910 or len(baseline)!=662:
        raise ValueError('Changed frame counts')
    def flat(items):
        return [case for group in items for case in group]
    offset = len(baseline)
    result = dict(sampled=summarize(flat(rows[:offset])),between=summarize(flat(rows[offset:])),
                  all=summarize(flat(rows)),byClip={k:summarize(flat([r for r,s in zip(rows,frames,strict=True)
                                                                    if s[0]==k])) for k in counts})
    prior = json.loads((PROJECT/'chest-shapes.json').read_bytes())['sampled']
    for k in ('tapered','dip','trim'):
        value = result['sampled'][k]
        if (value if k=='tapered' else value['total'])!=prior[k]['upperArm']['total']:
            raise ValueError('Earlier sampled arm counts changed')
    return result


if __name__=='__main__':
    (PROJECT/'chest-between.json').write_text(json.dumps(report(),indent=2)+'\n',
                                               encoding='utf-8',newline='\n')
