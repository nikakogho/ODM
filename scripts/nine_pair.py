"""Test the front pair without the battery and stress it with reflected motions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import subprocess

from scripts import nine_pair_mesh as mesh

c = mesh.c
JS = 'scripts/nine_pair.js'
OUTPUT = 'project/nine-pair.json'


def sources():
    return {**mesh.sources(), **{k:sha256((c.ROOT/k).read_bytes()).hexdigest()
                              for k in (JS,'scripts/nine_pair.py','scripts/nine_pair_control.js')}}


def report():
    pin = sources()
    controls = c.read(mesh.previous.OUTPUT)['channels']
    def check(payload):
        n,j = payload['grid'],payload['waistIndex']
        old, = [v for v in controls if v['grid']==n and v['waistIndex']==j]
        raw = subprocess.check_output(['node',JS],cwd=c.ROOT,text=True,
              input=json.dumps(payload),timeout=300)
        row = json.loads(raw)
        c.require(row['start']['upper']==old['upper'] and any(row['controlHits']),
                  'Previous separation or original collision missing')
        values = [row[key]['upper'] for key in ('start','all','edges','mirrored')]
        c.require(all(a>=b for a,b in zip(values,values[1:])), 'Lost previous exclusions')
        return dict(grid=n,waistIndex=j,triangles=payload['count'],**row)
    channels = mesh.build()
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(check,channels,timeout=360))
    pair = rows[0]['trial']
    c.require(len(rows)==4 and all(v['trial']==pair for v in rows) and pin==sources(),
              'Changed pair or inputs')
    a,b = pair
    return dict(sources=pin,shape='short',reference=17,moments=7910,channels=rows,
                gapMm=hypot(a[0]-b[0],a[1]-b[1])-150,
                anyHit=any(any(v['hits']) for v in rows),
                anyExpandedHit=any(any(v['expandedHits']) for v in rows),
                worstReflectedBoundMm=max(v['mirrored']['upper'] for v in rows),
                batteryPlaced=None,balance=None,loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
    for r in result['channels']:
        print(r['grid'],r['waistIndex'],r['edges']['upper'],r['mirrored']['upper'],
              r['hits'],r['expandedHits'],r['reflectedHits'])
