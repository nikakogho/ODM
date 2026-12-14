"""Do standing size groups reduce the spread of panel targets in the drawing?"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import path_menu as menu, size_choice as choice

ROOT,read,span = menu.ROOT,choice.read,choice.span
OUTPUT = 'project/panel-spans.json'
CONTROL = 'project/path-menu.json'


def sources():
    if menu.hashes()!=read(CONTROL)['sources'] or span.sources()!=read(choice.PREVIOUS)['sources']:
        raise ValueError('Changed control method')
    paths = [CONTROL,choice.PREVIOUS,'scripts/size_choice.py','scripts/panel_spans.py']
    return {**menu.hashes(),**span.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}}


def assignments(x,train,count):
    # Only paired dimensions determine the group. Never fit on panel targets.
    if count==1:
        return np.zeros(len(x),dtype=int)
    known = x[train]
    scale,y = span.units(known)
    limits = [scale] if count==2 else span.ordered(known,y[:,1:].sum(1),3)['cuts']
    scores = ((x-known.min(0))*(scale//np.ptp(known,axis=0)))[:,1:].sum(1)
    return np.searchsorted(limits,scores)


def widths(values,groups,count):
    samples = [values[groups==k] for k in range(count)]
    ranges = [np.ptp(a,axis=0) for a in samples]
    middle = [np.ptp(np.percentile(a,[5,95],axis=0,method='linear'),axis=0) for a in samples]
    return dict(sizes=[len(a) for a in samples],ranges=np.array(ranges).tolist(),
                worst=np.max(ranges,axis=0).tolist(),central=np.max(middle,axis=0).tolist())


def check_fold(values,groups,train,expected):
    held = ~train
    within = np.zeros_like(values,dtype=bool)
    for k in range(expected):
        members = train&(groups==k)
        rows = held&(groups==k)
        sample = values[members]
        within[rows] = (values[rows]>=sample.min(0))&(values[rows]<=sample.max(0))
    misses = ~within[held]
    result = widths(values,groups,expected)
    return dict(n=int(held.sum()),outside=misses.sum(axis=0).tolist(),
                outsideEither=[int(misses[:,j:j+2].any(axis=1).sum()) for j in (0,2)],
                combinedWidth=result['worst'])


def analyze(rows,data):
    previous = read(choice.PREVIOUS)
    if span.report(rows)!=previous or menu.summarize(data)!=read(CONTROL):
        raise ValueError('Failed to reproduce the paired measurements or earlier panel study')
    x = np.array([[r[k] for k in span.AXES] for r in rows],dtype=np.int64)
    # Midrange minimizes the maximum absolute percentage error per family.
    values = np.column_stack([menu.bounds(data[1],metric,'standing').mean(axis=2) for metric in ('path','edge')])
    if values.shape!=(len(rows),4) or (np.ptp(values,axis=0)<=0).any():
        raise ValueError('Missing scales')
    folds = np.array([int(sha256(f'ODM:{i}'.encode()).hexdigest(),16)%5 for i in range(len(x))])
    summaries = []
    for count in (1,2,3):
        groups = assignments(x,np.ones(len(x),dtype=bool),count)
        result = widths(values,groups,count)
        expected = [[len(x)],previous['midpoints']['thigh+torso']['counts'],
                    previous['ordered']['thigh+torso']['3']['counts']][count-1]
        if result['sizes']!=expected:
            raise ValueError('Changed group selection')
        checks = []
        for i in range(5):
            train = folds!=i
            checks.append(check_fold(values,assignments(x,train,count),train,count))
        summaries.append(dict(groups=count,**result,folds=checks))
    return dict(columns=['upperPath','hipPath','upperEdge','hipEdge'],summaries=summaries)


def report():
    identity = sources()
    rows = menu.source.survey()
    result = analyze(rows,menu.source.compute(rows))
    if sources()!=identity:
        raise ValueError('Changed inputs')
    return dict(sources=identity,**result)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
