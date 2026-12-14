"""Check changed surfaces in context and retain new pairings even in previously flagged drawings."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from scripts import front_trials as run, relax_panels, path_clips

ROOT = run.ROOT


def hashes():
    names = ('scripts/front_motion.py','project/chest-rim.json','project/rim-sample.json')
    return {**run.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in names}}


def paired(rows,k,base):
    current = [set(r[k]['hits']) for r in rows]
    prior = [set(r[base]['hits']) for r in rows]
    added = [x-y for x,y in zip(current,prior,strict=True)]
    removed = [y-x for x,y in zip(current,prior,strict=True)]
    count = lambda v: sum(map(bool,v))
    out = dict(anyHit=count(current),added=count(added),removed=count(removed),
               hits=relax_panels.names(current),new=relax_panels.names(added),lost=relax_panels.names(removed),
               newlyClear=sum(not x and bool(y) for x,y in zip(current,prior,strict=True)),
               newlyFlagged=sum(bool(x) and not y for x,y in zip(current,prior,strict=True)))
    for metric in ('path','edge','pathAll','edgeAll'):
        d = [r[k][metric]-r[base][metric] for r in rows]
        out[metric] = dict(**path_clips.stats([r[k][metric] for r in rows]),worse=sum(v>1e-7 for v in d),
                           better=sum(v< -1e-7 for v in d),largestIncrease=round(max(0,max(d)),5))
    return out


def summarize(data):
    out = dict(sources=hashes(),grids={},sampling={})
    checks = json.loads((ROOT/'project/rim-sample.json').read_bytes())
    checks['recorded'] = json.loads((ROOT/'project/chest-rim.json').read_bytes())['all']
    screen = json.loads((ROOT/'project/belt-front.json').read_bytes())['grids']
    for before,grids in data:
        if before!=run.hashes():
            raise ValueError('Changed inputs')
        for n in ('28','56'):
            target = out['grids'].setdefault(n,{})
            for label,rows in grids[n].items():
                if label in target or len(rows)!=checks[label]['n']:
                    raise ValueError('Wrong sample')
                group = target[label] = {str(k):paired(rows,str(k),'0') for k in run.AMOUNTS}
                if n=='28':
                    for metric in ('path','edge','pathAll','edgeAll'):
                        old = checks[label]['direct'][metric]
                        if any(group['0'][metric][k]!=old[k] for k in ('mean','median','p95','worst')):
                            raise ValueError('Changed control '+label+' '+metric)
                if label=='step':
                    for k,r in group.items():
                        expected = screen[n][k]
                        if r['hits'].get('Waist / Chest',0)!=expected['count']['bands']:
                            raise ValueError('Missing band intersections')
                        for panel in ('L front','R front'):
                            if r['hits'].get('Waist / '+panel,0)!=expected['names']['waist'].get(panel,0):
                                raise ValueError('Missing front crossing')
                            if r['hits'].get(panel+' / Chest',0)!=expected['names']['chest'].get(panel,0):
                                raise ValueError('Missing chest crossing')
        for label,a in grids['28'].items():
            b = grids['56'][label]
            out['sampling'][label] = {str(k):sum(r[str(k)]['hits']!=s[str(k)]['hits']
                                                  for r,s in zip(a,b,strict=True)) for k in run.AMOUNTS}
    if set(out['sampling'])!={'standing','step','recorded'}:
        raise ValueError('Missing sample')
    return out


def report():
    before = hashes()
    result = summarize([run.compute('survey'),run.compute('replay')])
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
