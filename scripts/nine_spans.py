"""Compare moving the upper junction and bending the two remaining obstructed spans."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_split_map as ref

b,require,inputs = ref.b,ref.require,ref.inputs
JS = 'scripts/nine_spans.js'
OUTPUT = 'project/nine-spans.json'
LOW = [(0,0)]+[p for p in product((-90,-60,-30,0,30,60,90),repeat=2) if p!=(0,0)]
UP = [(.9,0)]+[p for p in product((.65,.75,.83,.9,.94,.97,.98),(-120,-80,-40,0,40,80,120))
                 if p!=(.9,0)]


def sources():
    pin = ref.sources()
    old = b.read(ref.OUTPUT)
    require(pin==old['sources'] and all(old['summary'][k]['count']==0
            for k in ('lower','lowerProjected')),'Changed fixed span')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (ref.OUTPUT,JS,'scripts/nine_spans.py')}}


def worker(raw):
    payload = json.loads(raw)
    control, = [r for r in b.read(ref.OUTPUT)['rows']
                if (r['kg'],r['shape'])==(payload['kg'],payload['id'])]
    data = dict(payload=payload,baseline=control,lower=LOW,upper=UP)
    result = json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,timeout=450,
        input=json.dumps(data,allow_nan=False,separators=(',',':')).encode()))
    print(result['shape'],result['kg'],flush=True)
    return result


def matrix(rows,labels):
    samples = [s for r in rows for g in r['results'] if g['label'] in labels for s in g['residual']]
    result = []
    for mode in range(4):
        selected = [s for s in samples if s['mode']==mode]
        hits = [s['hits'] for s in selected if 'hits' in s]
        # Inclusion-exclusion counts each arm pair only once, even when both spans hit.
        a = np.array([h[0] for h in hits],dtype=int).reshape(-1,len(LOW))
        z = np.array([h[1] for h in hits],dtype=int).reshape(-1,len(UP))
        result.append(a.sum(0)[:,None]+z.sum(0)[None,:]-a.T@z+len(selected)-len(hits))
    return np.stack(result,axis=2)


def report(folder):
    pin = sources()
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(worker,inputs.load(folder)))
    clips = {key:matrix(rows,labels) for key,labels in inputs.study.GROUPS.items()}
    combined = clips['first']+clips['second']
    require(combined[0,0].tolist()==[130,37,83,79],'Changed replay')
    changes = np.stack([np.add.outer(*r['delta']) for r in rows])
    options = []
    for i,j in product(range(len(LOW)),range(len(UP))):
        options.append(dict(low=i,high=j,counts=combined[i,j].tolist(),
                     maxExtraMm=round(float(changes[:,i,j].max()),6)))
    def rank(x):
        return max(x['counts']),sum(x['counts']),x['maxExtraMm']
    selected = {}
    for name,filter_fn in [('junction',lambda x:not x['low'] and not UP[x['high']][1]),
                            ('lower',lambda x:not x['high']),('upper',lambda x:not x['low']),
                            ('paired',lambda x:True)]:
        best = min(filter(filter_fn,options),key=rank)
        selected[name] = dict(best,clips={k:v[best['low'],best['high']].tolist() for k,v in clips.items()})
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,lower=LOW,upper=UP,selected=selected,options=options,balanced=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
    print(data['selected'])
