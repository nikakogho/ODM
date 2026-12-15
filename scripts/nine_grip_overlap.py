"""Count the same lower support conflicts across all nine upper connections."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scripts import nine_grip as study

b,require = study.b,study.require
OUTPUT = 'project/nine-grip-overlap.json'


def sources():
    pin = study.sources()
    require(pin==b.read(study.OUTPUT)['sources'],'Changed comparison')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                  for k in (study.OUTPUT,'scripts/nine_grip_overlap.py')}}


def overlap(items,expected):
    hits = np.array([r['hits'] for r in items])
    flags = np.array([r['flag'] for r in items])
    shared = (hits>=0).all(axis=(1,2))
    result = {}
    for k,mask in [('shared',shared),('clean',shared&~flags)]:
        data = hits[mask]
        require(len(data)==expected[k],'Changed shared samples')
        result[k] = {}
        for j,m in enumerate(study.cases.MODES):
            low = (data[:,j,:]&8)>0
            require(study.counts(low)==expected['modes'][m][k]['lower'],'Changed lower counts')
            result[k][m] = dict(allLower=int(low.all(axis=1).sum()),
                anyLower=int(low.any(axis=1).sum()),allBlocked=int((data[:,j,:]>0).all(axis=1).sum()))
        result[k]['everyModeAndLayout'] = int((data>0).all(axis=(1,2)).sum())
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    pin = sources()
    rows = study.read(args.folder)[1]
    totals = b.read(study.OUTPUT)['totals']
    clips = {k:overlap(study.collect(rows,labels),totals[k]) for k,labels in study.GROUPS.items()}
    require(pin==sources(),'Changed inputs')
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(dict(sources=pin,clips=clips),stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
    print(clips['second'])
