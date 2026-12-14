"""Screen a chest band with narrower sides on paired sampled poses."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from scripts import hand_replay as hand

PROJECT = hand.ROOT/'project'


def summarize(rows):
    out = dict(n=len(rows))
    for key in rows[0]['original']:
        pairs = [(r['original'][key],r['tapered'][key]) for r in rows]
        out[key] = dict(original=sum(a for a,b in pairs),tapered=sum(b for a,b in pairs),
                        added=pairs.count((False,True)),cleared=pairs.count((True,False)))
    return out


def report():
    _, samples = hand.replay.sample()
    poses = json.loads(hand.replay.POSES.read_bytes())['poses']
    frames = [*poses, *(s[2] for s in samples)]
    builds = json.loads((PROJECT/'rig-profiles.json').read_bytes())['profiles']
    batches = [frames[i:i+60] for i in range(0,len(frames),60)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        parts = pool.map(lambda batch: hand.worker(batch, Path(__file__).with_suffix('.js')), batches)
        rows = [row for part in parts for row in part]
    if len(rows)!=len(frames) or len(samples)!=662:
        raise ValueError('Incomplete motion comparison')
    def flat(items):
        return [v for group in items for v in group]
    moving = rows[len(poses):]
    data = dict(typical=summarize(flat(rows[:len(poses)])),sampled=summarize(flat(moving)),
        byBuild={p['id']:summarize([row[i] for row in moving]) for i,p in enumerate(builds)},
        byClip={k:summarize(flat([row for row,s in zip(moving,samples,strict=True) if s[0]==k]))
                for k in sorted({s[0] for s in samples})})
    original = json.loads((PROJECT/'rig-bands.json').read_bytes())
    for key,base in [('typical','pooled'),('sampled','sampled')]:
        check = original[base]['inward']
        if (data[key]['harness']['original']!=check['counts']['any'] or
                data[key]['chest']['original']!=check['parts'].get('Chest',0) or
                data[key]['gear']['original']!=0):
            raise ValueError('Earlier harness or equipment result changed')
    return data


if __name__=='__main__':
    (PROJECT/'chest-motion.json').write_text(json.dumps(report(),indent=2)+'\n',encoding='utf-8',newline='\n')
