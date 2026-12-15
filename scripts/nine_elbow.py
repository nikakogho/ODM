"""Compare geometric alternatives for blocked wrists, with or without hand rotation."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_elbow_inputs as inputs

b,require = inputs.b,inputs.require
OUTPUT = 'project/nine-elbow.json'
JS = 'scripts/nine_elbow.js'


def sources():
    return {**inputs.sources(),**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                                    for k in (JS,'scripts/nine_elbow.py')}}


def count(rows,branch,labels):
    groups = [g for r in rows for g in r['groups'] if g['label'] in labels]
    hits = [v for g in groups for c in g['cases'] if (v:=c['trials'][branch]) is not None]
    def affected(k):
        return sum(any(side[k] for side in v['sides']) for v in hits)
    def options(k):
        angles = [v[k] for v in hits if v[k] is not None]
        return dict(clear=len(angles),upTo15=sum(x<=15 for x in angles),maxDeg=max(angles,default=None))
    return dict(eligible=sum(g['eligible'] for g in groups),blocked=len(hits),
                hand=affected('hand'),arm=affected('arm'),sphere=affected('obstruction'),
                fixed=options('fixed'),rigid=options('rigid'))


def summary(rows):
    labels = dict(first=['firstA','firstSingle'],second=['second'],alternate=['firstB'])
    return [dict(branch=branch,**{k:count(rows,j,v) for k,v in labels.items()})
            for j,branch in enumerate((0,1.9))]


def report(folder):
    pin = sources()
    identity = b.read(folder/'identity.json')
    require(identity['sources']==inputs.sources(),'Stale replay')
    def evaluate(entry):
        path,digest = entry
        raw = (folder/path).read_bytes()
        require(sha256(raw).hexdigest()==digest,'Changed input')
        payload = json.loads(raw)
        inputs.verify(payload)
        out = json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,input=raw,timeout=300))
        print(out['kg'],out['shape'],flush=True)
        return out
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(evaluate,identity['files'].items()))
    require({(r['kg'],r['shape']) for r in rows}==
            {(kg,s) for kg in (60,90,120) for s in ('short','middle','tall')}
            and len(rows)==9 and pin==sources(),'Missing rows or changed inputs')
    return dict(sources=pin,rows=rows,summary=summary(rows),mesh=64,stepDeg=1,
                verticalShare=.25,continuousMotion=None,anatomicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
    print(data['summary'])
