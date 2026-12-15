"""Compare symmetric groups in front, behind and to the sides of 13 virtual shapes."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import combinations,product
import json
import subprocess

from scripts import nine_balance as balance

ROOT,read,require = balance.ROOT,balance.read,balance.require
JS = 'scripts/nine_around.js'
ORDER = ['brake','limiter','drive','electronics','power']
IDS = list(read(balance.OUTPUT)['inventory']['planesMm'])
MODES = ('flat','stack')


def sources():
    prior = read(balance.OUTPUT)['sources']
    files = [balance.OUTPUT,'scripts/nine_around.py',JS]
    return {**prior,**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def geometry():
    def worker(name):
        data = json.dumps(dict(id=name))
        row = json.loads(subprocess.check_output(['node',JS],cwd=ROOT,input=data,text=True,timeout=90))
        require(row['id']==name and len(set(row['poses']))==17,'Changed pose coverage')
        require(not any(v['side']=='B' for v in row['hits']),'Lost rear clearance')
        return name,row
    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(pool.map(worker,IDS,timeout=240))


def index(v):
    return ORDER.index('electronics' if v['key'] in ('controller','other') else v['key'])


def arrange(layout,code):
    require(len(code)==5 and code[4] in 'BF' and set(code)<=set('BFS'),'Invalid placement')
    return [layout[code[index(v)]][i] for i,v in enumerate(layout['B'])]


def overlaps(items):
    return [(a['index'],b['index']) for a,b in combinations(items,2)
            if all(abs(x-y)*2<u+v-1e-7 for x,y,u,v in zip(a['centre'],b['centre'],a['mm'],b['mm']))]


def lookup(data):
    hits = defaultdict(list)
    for p,row in data.items():
        for h in row['hits']:
            v = row['layouts'][h['name']][h['side']][h['i']]
            kind = h['kind']
            if kind=='body' and h['part'].split()[-1] in ('arm','forearm','hand','thumb'):
                kind = 'arm'
            hits[h['name'],h['side'],index(v)].append((p,h['pose'],h['n'],kind,h['part']))
    return hits


def blocked(hits,mode,code):
    union = set()
    kinds = defaultdict(set)
    parts = defaultdict(set)
    for i,side in enumerate(code):
        for p,q,n,k,label in hits[mode,side,i]:
            union.add((p,q))
            kinds[k].add((p,q))
            parts[label].add((p,q))
    return dict(any=len(union),standing=sum(q=='stand' for p,q in union),
                kinds={k:len(v) for k,v in sorted(kinds.items())},
                parts={k:len(v) for k,v in sorted(parts.items())})


def options():
    return [''.join(k) for k in product('BFS','BFS','BFS','BFS','BF')]
