"""Locate conflicts on the lower supports before choosing which path to change."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_lower_cases as cases

b,require,study = cases.b,cases.require,cases.study
OUTPUT = 'project/nine-lower.json'
JS = 'scripts/nine_lower.js'
PATHS = ('bend','lower','lowerProjected')


def sources():
    return {**cases.sources(),**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                                  for k in (JS,'scripts/nine_lower.py')}}


def inputs(folder):
    identity = b.read(folder/'identity.json')
    require(identity['sources']==cases.sources(),'Changed lower path inputs')
    files = []
    for file,digest in identity['files'].items():
        raw = (folder/file).read_bytes()
        require(sha256(raw).hexdigest()==digest,'Changed lower path observations')
        files.append(raw)
    require(len(files)==9,'Incomplete shapes')
    return files


def describe(rows):
    details = [h for row in rows for hits in row['hits'] for h in hits]
    result = {}
    for key in PATHS:
        points = [x for x in details if x['path']==key]
        result[key] = dict(positions=sum(any(h['path']==key for hits in row['hits'] for h in hits)
                                        for row in rows),
                           allLayouts=sum(all(any(h['path']==key for h in hits) for hits in row['hits'])
                                          for row in rows),
                           start=min((x['start'] for x in points),default=None),
                           end=max((x['end'] for x in points),default=None))
    return dict(anyLayout=len(rows),allLayouts=sum(all(r['hits']) for r in rows),
                endpoints=sum(any(h['start']==0 or h['end']==1 for hits in r['hits'] for h in hits)
                              for r in rows),parts=dict(Counter(h['part'] for h in details)),
                paths=result)


def summary(rows):
    result = {}
    old = b.read(cases.prior.OUTPUT)['clips']
    for label,groups in study.GROUPS.items():
        result[label] = {}
        for i,name in enumerate(cases.cases.MODES):
            sample = [r for row in rows for r in row['records'] if r['label'] in groups and r['mode']==i]
            common = [r for r in sample if all(r['hits'])]
            for k,items in [('shared',sample),('clean',[r for r in sample if not r['flag']])]:
                prev = old[label][k][name]
                require(len(items)==prev['anyLower'] and sum(all(r['hits']) for r in items)==prev['allLower'],
                        'Different lower contacts')
            result[label][name] = dict(sample=describe(sample),common=describe(common))
    return result


def run(raw):
    return json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,input=raw,timeout=360))


def report(folder):
    pin = sources()
    files = inputs(folder)
    with ThreadPoolExecutor(max_workers=5) as pool:
        rows = list(pool.map(run,files))
    totals = summary(rows)
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,summary=totals,mesh=64,rows=[dict(kg=r['kg'],shape=r['shape'],
         samples=len(r['records']),digest=sha256(json.dumps(r,sort_keys=True).encode()).hexdigest())
         for r in rows],thicknessMm=0,physicalClearance=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
    print(result['summary']['second']['both']['common'])
