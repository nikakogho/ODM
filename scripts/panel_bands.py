"""Compare two and three groups with the same panel objective and candidate measurements."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import panel_split as p

read,ROOT,panels = p.read,p.ROOT,p.panels
OUTPUT = 'project/panel-bands.json'


def sources():
    if read(p.OUTPUT)['sources']!=p.sources():
        raise ValueError('Changed two-group comparison')
    return {**p.sources(),p.OUTPUT:sha256((ROOT/p.OUTPUT).read_bytes()).hexdigest(),
            'scripts/panel_bands.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def choose(v,field):
    # cost[i,j] covers whole measurement values i through j, including ties.
    ix = field.argsort(kind='stable')
    values,starts = np.unique(field[ix],return_index=True)
    low = np.minimum.reduceat(v[ix],starts,axis=0)
    high = np.maximum.reduceat(v[ix],starts,axis=0)
    n = len(values)
    if n<3:
        raise ValueError('Need three distinct values')
    cost = np.full((n,n),np.inf)
    width = np.ptp(v,axis=0)
    for i in range(n):
        sizes = np.maximum.accumulate(high[i:],axis=0)-np.minimum.accumulate(low[i:],axis=0)
        cost[i,i:] = (sizes/width).max(1)
    reference = p.choose(v,field)
    if min(np.maximum(cost[0,:-1],cost[1:,-1]))!=reference['fraction']:
        raise ValueError('Two-group control failed')
    # For each pair of boundaries, combine prefix, interior and suffix costs.
    scores = np.maximum(np.maximum(cost[0,:-2,None],cost[1:-1,1:-1]),cost[None,2:,-1])
    best = scores.min()
    i,j = np.where(scores==best)
    sizes = np.stack([starts[i+1],starts[j+2]-starts[i+1],len(v)-starts[j+2]],axis=1)
    # Among tied widths, choose the most balanced counts, then earliest cuts.
    k = np.ptp(sizes,axis=1).argmin()
    cuts = [int(values[i[k]]),int(values[j[k]+1])]
    assigned = np.searchsorted(cuts,field)
    retained = np.array(panels.widths(v,assigned,3)['worst'])/width
    if max(retained)!=best or best>reference['fraction']:
        raise ValueError('Unattained or dominated optimum')
    return dict(limits=cuts,fraction=float(best),retained=retained.tolist())


def check(v,fields,train):
    candidates = [dict(field=k,**choose(v[train],fields[k][train])) for k in p.FIELDS]
    best = min(candidates,key=lambda a:a['fraction'])
    groups = np.searchsorted(best['limits'],fields[best['field']])
    combined = panels.widths(v,groups,3)
    result = dict(best=best['field'],candidates=candidates,counts=combined['sizes'],
                  retained=(np.array(combined['worst'])/np.ptp(v,axis=0)).tolist())
    if not train.all():
        result['heldOut'] = panels.check_fold(v,groups,train,3)
    return result


def report():
    identity = sources()
    rows = p.menu.source.survey()
    data = p.menu.source.compute(rows)
    original = read(panels.OUTPUT)
    if panels.analyze(rows,data)!=dict(columns=original['columns'],summaries=original['summaries']):
        raise ValueError('Different panel targets')
    v = np.column_stack([p.menu.bounds(data[1],key,'standing').mean(2) for key in ('path','edge')])
    fields = {k:np.array([r[k] for r in rows]) for k in p.FIELDS}
    fold = np.array([int(sha256(f'ODM:{i}'.encode()).hexdigest(),16)%5 for i in range(len(rows))])
    old = read(p.OUTPUT)
    results = []
    for training,control in zip([fold>=0]+[fold!=i for i in range(5)],[old['complete'],*old['folds']],strict=True):
        if p.check(v,fields,training)!=control:
            raise ValueError('Changed split or fold')
        results.append(check(v,fields,training))
    if identity!=sources():
        raise ValueError('Changed inputs')
    return dict(sources=identity,columns=old['columns'],complete=results[0],folds=results[1:])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
