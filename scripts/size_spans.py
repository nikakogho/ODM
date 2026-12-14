"""How much can grouping reduce the worst span across three paired measurements?"""
import argparse
from hashlib import sha256
from itertools import combinations,product
import json
import math
from pathlib import Path

import numpy as np

from scripts import body_sizes as survey

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/size-spans.json'
AXES = survey.AXES
HISTORY = 'project/body-sizes.json'


def sources():
    files = [HISTORY,'scripts/body_sizes.py','scripts/fit_study.py','scripts/fit_coverage.py',
             'scripts/size_spans.py']
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files}


def units(x):
    spans = np.ptp(x,axis=0)
    if min(spans)<=0:
        raise ValueError('Need varying dimensions')
    scale = math.lcm(*map(int,spans))
    return scale,(x-x.min(axis=0))*(scale//spans)


def describe(x,groups):
    spans = [np.ptp(x[g],axis=0) for g in groups]
    widths = np.max(spans,axis=0)
    sizes = [len(g) for g in groups]
    if not np.array_equal(np.sort(np.concatenate(groups)),np.arange(len(x))):
        raise ValueError('Each row must occur exactly once')
    return dict(counts=sizes,spansMm=[s.tolist() for s in spans],worstMm=widths.tolist(),
                fraction=float(max(widths/np.ptp(x,axis=0))))


def two(x):
    """For width < 1, groups must own opposite ends of each coordinate."""
    scale,y = units(x)
    trials = []
    for bits in product((0,1),repeat=x.shape[1]-1):
        flip = (0,*bits)
        z = np.where(flip,scale-y,y)
        low,high = z.max(axis=1),scale-z.min(axis=1)
        width = int(np.minimum(low,high).max())
        trials.append(dict(flip=list(flip),width=width,
                           overlap=int(((low<=width)&(high<=width)).sum())))
    best = min(trials,key=lambda t:t['width'])
    z = np.where(best['flip'],scale-y,y)
    pick = z.max(axis=1)<=scale-z.min(axis=1)
    if best['width']==scale:
        pick = np.arange(len(x))==0
    summary = describe(x,[np.flatnonzero(pick),np.flatnonzero(~pick)])
    if summary['fraction']!=best['width']/scale:
        raise ValueError('Corner assignment mismatch')
    return dict(scale=scale,trials=trials,**summary)


def ordered(x,score,n):
    """Find the tightest grouping by at most n consecutive bands. Never break a tie."""
    scale,y = units(x)
    ix = np.argsort(score,kind='stable')
    values,starts = np.unique(score[ix],return_index=True)
    low = np.minimum.reduceat(y[ix],starts,axis=0)
    high = np.maximum.reduceat(y[ix],starts,axis=0)
    def split(width):
        groups = []
        i = 0
        while i<len(starts) and len(groups)<n:
            spans = np.maximum.accumulate(high[i:],axis=0)-np.minimum.accumulate(low[i:],axis=0)
            stop = np.flatnonzero(np.any(spans>width,axis=1))
            j = i+int(stop[0]) if len(stop) else len(starts)
            if j==i:
                return None
            groups.append((i,j))
            i = j
        return groups if i==len(starts) else None
    left,right = -1,scale
    while left+1<right:
        mid = (left+right)//2
        if split(mid) is None:
            left = mid
        else:
            right = mid
    groups = split(right)
    result = describe(x,[ix[starts[i]:starts[j] if j<len(starts) else None] for i,j in groups])
    if result['fraction']!=right/scale:
        raise ValueError('Ordered grouping mismatch')
    return dict(cuts=[int(values[j-1]) for _,j in groups[:-1]],**result)


def sensitivity(x,scale,score,rules):
    # Only the selection measurements vary. Evaluate every possible assignment
    # against the unchanged recorded dimensions, with tied cuts going left.
    spans = np.ptp(x,axis=0)
    step = int((scale//spans)[1:].sum())
    cuts = ([scale],rules['thigh+torso']['3']['cuts'])
    def worst(thresholds,mm):
        left = np.searchsorted(thresholds,score-step*mm)
        right = np.searchsorted(thresholds,score+step*mm)
        possible = [x[(left<=i)&(right>=i)] for i in range(len(thresholds)+1)]
        widths = np.max([np.ptp(group,axis=0) for group in possible],axis=0)
        return dict(ambiguous=int((left!=right).sum()),worstMm=widths.tolist(),fraction=float(max(widths/spans)))
    rows = []
    for mm in range(51):
        rows.append(dict(mm=mm,two=worst(cuts[0],mm),three=worst(cuts[1],mm)))
    return rows


def held_out(x):
    # Split by ordinal in the pinned survey. No row values or IDs are saved.
    fold = np.array([int(sha256(f'ODM:{i}'.encode()).hexdigest(),16)%5 for i in range(len(x))])
    results = []
    for index in range(5):
        train,test = x[fold!=index],x[fold==index]
        scale,y = units(train)
        scores = y[:,1:].sum(1)
        test_scores = ((test-train.min(0))*(scale//np.ptp(train,axis=0)))[:,1:].sum(1)
        sizes = []
        for cuts in ([],[scale],ordered(train,scores,3)['cuts']):
            assigned = np.searchsorted(cuts,scores)
            picked = np.searchsorted(cuts,test_scores)
            inside,expanded = [],[]
            for k in range(len(cuts)+1):
                members = train[assigned==k]
                inside.append(((test>=members.min(0))&(test<=members.max(0))).all(1))
                expanded.append(np.ptp(np.vstack((members,test[picked==k])),axis=0))
            valid = np.array(inside)
            width = np.max(expanded,axis=0)
            sizes.append(dict(groups=len(cuts)+1,
                              outsideSelected=int((~valid[picked,np.arange(len(test))]).sum()),
                              outsideAll=int((~valid.any(axis=0)).sum()),
                              expandedMm=width.tolist(),fraction=float(max(width/np.ptp(x,axis=0)))))
        results.append(dict(n=len(test),sizes=sizes))
    return results


def report(rows):
    old = json.loads((ROOT/HISTORY).read_bytes())
    if len(rows)!=old['sample_n'] or survey.fit_study.REVISION!=old['survey_revision']:
        raise ValueError('Different survey')
    x = np.array([[r[k] for k in AXES] for r in rows],dtype=np.int64)
    ranges = np.stack([x.min(0),x.max(0)],axis=1).tolist()
    if ranges!=[old['ranges_mm'][k] for k in AXES]:
        raise ValueError('Different dimensions')
    scale,y = units(x)
    scores = {k:np.array([r[k] for r in rows]) for k in ('mass','stature',*AXES)}
    for n in (2,3):
        for axes in combinations(range(3),n):
            scores['+'.join(AXES[i] for i in axes)] = y[:,axes].sum(1)
    rules = {name:{str(n):ordered(x,v,n) for n in (2,3)} for name,v in scores.items()}
    fixed = {}
    for a,b in combinations(range(3),2):
        name = AXES[a]+'+'+AXES[b]
        pick = scores[name]<=scale
        fixed[name] = describe(x,[np.flatnonzero(pick),np.flatnonzero(~pick)])
    return dict(sources=sources(),surveyHashes={k:v[1] for k,v in survey.fit_study.FILES.items()},
                n=len(x),axes=list(AXES),rangesMm=ranges,two=two(x),ordered=rules,midpoints=fixed,folds=held_out(x),
                sensitivity=sensitivity(x,scale,scores['thigh+torso'],rules))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report(survey.survey())
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
