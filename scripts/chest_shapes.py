"""Check alternative upper edges on paired poses and survey dimensions."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import numpy as np
from scripts import hand_replay as hand, rig_profiles as rig

PROJECT = rig.PROJECT
JS = Path(__file__).with_suffix('.js')


def survey_batch(rows):
    payload = [{k:r[k] for k in rig.MM} for r in rows]
    proc = subprocess.run(['node',str(JS)],input=json.dumps(dict(survey=payload),allow_nan=False),
                          text=True,capture_output=True,timeout=300)
    if proc.returncode:
        raise ValueError(proc.stderr[:500])
    cases = json.loads(proc.stdout)
    if len(rows)!=len(cases):
        raise ValueError('Missing cases')
    return cases


def summarize(rows):
    result = dict(n=len(rows))
    for variant in rows[0]:
        tab = result[variant] = {}
        for key in rows[0][variant]:
            pairs = [(r['tapered'][key],r[variant][key]) for r in rows]
            if key=='area':
                values = [100*(b/a-1) for a,b in pairs]
                tab['areaChangePercent'] = dict(zip(('min','median','max'),
                    np.percentile(values,[0,50,100]).round(4).tolist(),strict=True))
            else:
                tab[key] = dict(total=sum(b for a,b in pairs), added=pairs.count((False,True)),
                                cleared=pairs.count((True,False)))
    return result


def report():
    records = rig.survey()
    if rig.report(records)!=json.loads((PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Survey mismatch')
    _, samples = hand.replay.sample()
    frames = [s[2] for s in samples]
    with ThreadPoolExecutor(max_workers=5) as pool:
        groups = pool.map(survey_batch,[records[i:i+240] for i in range(0,len(records),240)])
        survey = summarize([r for g in groups for r in g])
        blocks = pool.map(lambda batch:hand.worker(batch,JS),[frames[i:i+54] for i in range(0,len(frames),54)])
        moving = [r for batch in blocks for r in batch]
    if len(moving)!=662 or survey['n']!=5428:
        raise ValueError('Changed inputs')
    sampled = summarize([v for group in moving for v in group])
    ref = json.loads((PROJECT/'chest-motion.json').read_bytes())['sampled']
    for key,item in sampled['tapered'].items():
        if item['total']!=ref[key]['tapered']:
            raise ValueError('Changed motion baseline')
    standing = json.loads((PROJECT/'chest-edges.json').read_bytes())['survey']
    if survey['tapered']['chest']['total']!=standing['tapered']['hit']:
        raise ValueError('Changed standing baseline')
    return dict(survey=survey,sampled=sampled,
                byClip={k:summarize([v for g,s in zip(moving,samples,strict=True) if s[0]==k for v in g])
                        for k in sorted({s[0] for s in samples})})


if __name__=='__main__':
    (PROJECT/'chest-shapes.json').write_text(json.dumps(report(),indent=2,allow_nan=False)+'\n',
                                             encoding='utf-8',newline='\n')
