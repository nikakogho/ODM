"""Paired upper-panel crossings and changes relative to each drawing's own standing shape."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from scripts import chest_run as run, path_clips as study, relax_panels

ROOT = run.ROOT
METRICS = ('path','edge','pathAll','edgeAll')


def hashes():
    return {**run.hashes(),'scripts/chest_rim.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def flags(rows,key,field):
    def labels(r):
        if field=='either':
            return set(r['ends']+r['crossing'])
        return set(r[field])
    current = [labels(r[key]) for r in rows]
    original = [labels(r['original']) for r in rows]
    count = lambda v: sum(map(bool,v))
    gained = [a-b for a,b in zip(current,original,strict=True)]
    lost = [b-a for a,b in zip(current,original,strict=True)]
    return dict(n=count(current),byName=relax_panels.names(current),added=count(gained),removed=count(lost),
                gained=relax_panels.names(gained),lost=relax_panels.names(lost))


def summary(rows):
    out = dict(n=len(rows))
    for key in run.KEYS:
        group = out[key] = {f:flags(rows,key,f) for f in ('crossing','ends','either','hits','chest','equipment')}
        group['bothBands'] = sum(bool(r[key]['crossing']) and any(k.endswith(' / Waist') for k in r[key]['hits'])
                                 for r in rows)
        for metric in METRICS:
            vals = [r[key][metric] for r in rows]
            if not all(map(math.isfinite,vals)):
                raise ValueError('Missing score')
            group[metric] = study.stats(vals)
            group[metric]['worse'] = sum(r[key][metric]>r['original'][metric]+1e-7 for r in rows)
            if key=='remesh' and any(abs(r[key][metric]-r['original'][metric])>1e-7 for r in rows):
                raise ValueError('Changed panel under sampling control')
    return out


def summarize(data):
    before,tags,rows = data
    if before!=run.hashes():
        raise ValueError('Changed inputs')
    prior = json.loads((ROOT/'project/relax-panels.json').read_bytes())
    out = dict(sources=hashes(),schedule=prior['schedule'],all=summary(rows),
               byClip={c:summary([r for r,(clip,_) in zip(rows,tags,strict=True) if c==clip])
                       for c in prior['byClip']})
    if sum(v['n'] for v in out['byClip'].values())!=len(rows):
        raise ValueError('Unexpected clips')
    for group,old in [(out['all'],prior['all'])]+[(v,prior['byClip'][k]) for k,v in out['byClip'].items()]:
        ref = group['original']
        if group['n']!=old['n'] or ref['crossing']['byName']!=old['original']['allHits'] or (
            ref['crossing']['n']!=old['original']['anyHit'] or ref['hits']['n'] or ref['equipment']['n']):
            raise ValueError('Changed controls')
        for metric in METRICS:
            if any(ref[metric][k]!=v for k,v in old['original'][metric].items()):
                raise ValueError('Changed baseline '+metric)
    return out


def report():
    before = hashes()
    result = summarize(run.compute())
    if hashes()!=before:
        raise ValueError('Changed sources')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
