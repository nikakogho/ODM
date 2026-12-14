"""Compare the best two-group panel-span bound with a single observable split."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts import panel_spans as panels

ROOT,read,menu = panels.ROOT,panels.read,panels.menu
OUTPUT = 'project/panel-split.json'
FIELDS = ('waist','thigh','torso','stature','shoulderHeight','chestHeight')


def sources():
    if panels.sources()!=read(panels.OUTPUT)['sources']:
        raise ValueError('Changed standing model')
    return {**panels.sources(),panels.OUTPUT:sha256((ROOT/panels.OUTPUT).read_bytes()).hexdigest(),
            'scripts/panel_split.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def unrestricted(v):
    # Opposing corners in four dimensions. Use floating ratios, not rounded spans.
    z = (v-v.min(0))/np.ptp(v,axis=0)
    cases = []
    for other in product([0,1],repeat=3):
        flip = (0,*other)
        y = np.where(flip,1-z,z)
        a,b = y.max(1),1-y.min(1)
        bounds = float(np.minimum(a,b).max())
        pick = a<=b
        if bounds<1:
            widths = np.maximum(np.ptp(v[pick],axis=0),np.ptp(v[~pick],axis=0))/np.ptp(v,axis=0)
            if abs(max(widths)-bounds)>1e-12:
                raise ValueError('Unattained bound')
        cases.append(dict(flip=list(flip),fraction=bounds))
    return cases


def choose(values,field):
    # Keep equal measurements together. At an exact objective tie, prefer more even groups.
    order = field.argsort(kind='stable')
    sorted_v = values[order]
    def spans(rows):
        return np.maximum.accumulate(rows,axis=0)-np.minimum.accumulate(rows,axis=0)
    widths = np.maximum(spans(sorted_v)[:-1],spans(sorted_v[::-1])[-2::-1])/np.ptp(values,axis=0)
    cuts = np.flatnonzero(np.diff(field[order]))
    if not len(cuts):
        raise ValueError('No split')
    peak = widths.max(axis=1)
    i = min(cuts,key=lambda j:(peak[j],abs(len(values)-2*(j+1)),j))
    return dict(limit=int(field[order[i]]),fraction=float(peak[i]),retained=widths[i].tolist())


def check(values,fields,train):
    cases = [dict(field=key,**choose(values[train],fields[key][train])) for key in FIELDS]
    best = min(cases,key=lambda r:r['fraction'])
    # The assignment never sees a panel value from the omitted fold.
    groups = (fields[best['field']]>best['limit']).astype(int)
    combined = panels.widths(values,groups,2)
    fractions = np.array(combined['worst'])/np.ptp(values,axis=0)
    result = dict(best=best['field'],candidates=cases,counts=combined['sizes'],retained=fractions.tolist())
    if not train.all():
        result['heldOut'] = panels.check_fold(values,groups,train,2)
    return result


def report():
    identity = sources()
    rows = menu.source.survey()
    data = menu.source.compute(rows)
    old = read(panels.OUTPUT)
    if panels.analyze(rows,data)!=dict(columns=old['columns'],summaries=old['summaries']):
        raise ValueError('Changed group spans')
    values = np.column_stack([menu.bounds(data[1],metric,'standing').mean(2) for metric in ('path','edge')])
    fields = {k:np.array([row[k] for row in rows],dtype=int) for k in FIELDS}
    fold = np.array([int(sha256(f'ODM:{i}'.encode()).hexdigest(),16)%5 for i in range(len(rows))])
    complete = check(values,fields,np.ones(len(rows),dtype=bool))
    checks = [check(values,fields,fold!=i) for i in range(5)]
    if identity!=sources():
        raise ValueError('Changed inputs')
    return dict(sources=identity,columns=old['columns'],bounds=unrestricted(values),complete=complete,folds=checks)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
