"""Compare adding two extreme choices with offering the full second set of targets."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from scripts import path_axis as axis

ROOT, menu = axis.ROOT, axis.menu


def hashes():
    return {**axis.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
             for k in ('scripts/path_fallback.py','project/path-axis.json')}}


def select(base,candidate,ends):
    # Compare only at standing. Keep the old choice on ties or on any regression.
    ok = (candidate['path'] < base['path'][:,None]-menu.EPS) & (candidate['edge'] < base['edge'][:,None]-menu.EPS)
    if ends:
        ok[:,1:-1] = False
    best = np.argmin(np.where(ok,candidate['path'],np.inf),axis=1)
    return np.where(ok.any(axis=1),best,-1)


def evaluate(data,key,ends):
    base = axis.evaluate(data,'originalUniform','path')
    alt = {p:{m:np.array([r[key][m][p] for r in data]) for m in ('path','edge')} for p in ('standing','motion')}
    pick = select({m:b['standing'] for m,b in base.items()},alt['standing'],ends)
    use = pick>=0
    out = dict(switched=int(use.sum()),shorter=int((use & (pick<4)).sum()),longer=int((pick>4).sum()))
    for phase in ('standing','motion'):
        record = out[phase] = {}
        changes = []
        for m in ('path','edge'):
            ref = base[m][phase]
            new = np.where(use,alt[phase][m][np.arange(len(use)),pick],ref)
            changes.append(new-ref)
            record[m] = dict(**menu.stats(new),vsOriginal=menu.compare(new,ref),
                             largestIncrease=round(float(np.max(new-ref)),5),
                             largestDecrease=round(float(np.max(ref-new)),5))
        delta = np.stack(changes)
        record['bothBetter'] = int(np.all(delta < -menu.EPS,axis=0).sum())
        record['eitherWorse'] = int(np.any(delta > menu.EPS,axis=0).sum())
        record['bothWorse'] = int(np.all(delta > menu.EPS,axis=0).sum())
        record['byDirection'] = {}
        for label,mask in [('shorter',use & (pick<4)),('longer',pick>4)]:
            part = delta[:,mask]
            record['byDirection'][label] = dict(n=int(mask.sum()),
                bothBetter=int(np.all(part < -menu.EPS,axis=0).sum()),
                eitherWorse=int(np.any(part > menu.EPS,axis=0).sum()),
                bothWorse=int(np.all(part > menu.EPS,axis=0).sum()))
    if out['standing']['bothBetter']!=out['switched'] or out['standing']['eitherWorse']:
        raise ValueError('Changed standing rule')
    return out


def summarize(data):
    if axis.summarize(data)!=json.loads((ROOT/'project/path-axis.json').read_bytes()):
        raise ValueError('Changed control')
    _,rows = data
    out = dict(sources=hashes(),n=len(rows))
    for name in ('half20Axis','quarter20Axis','quarter30Axis'):
        out[name] = dict(ends=evaluate(rows,name,True),all=evaluate(rows,name,False))
    return out


def report():
    before = hashes()
    result = summarize(axis.source.compute())
    if before!=hashes():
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
