"""Matched arm clearance with variable virtual support radii and a fixed line envelope."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_spans_replay as replay

b,require,inputs = replay.b,replay.require,replay.inputs
JS = 'scripts/nine_radii.js'
OUTPUT = 'project/nine-radii.json'
RADII = [0,2,5,10,15,20]
MESHES = [64,32,128]


def sources():
    pin = replay.sources()
    require(b.read(replay.OUTPUT)['sources']==pin,'Changed replay')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (replay.OUTPUT,JS,'scripts/nine_radii.py')}}


def requests(folder):
    previous = b.read(replay.OUTPUT)['reports']['sameJunction']
    choice = b.read(replay.screen.OUTPUT)['options'][previous['low']*49+previous['high']]
    require(all(previous[k]==choice[k] for k in ('low','high')),'Changed path')
    rows = [json.loads(raw) for raw in inputs.load(folder)]
    ends = np.array(inputs.prior.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'])
    control = b.read(inputs.trade.OUTPUT)['results']
    for case in inputs.prior.d.prepare():
        shape,base = case[:2]
        def select(table,key='shape'):
            x, = [r for r in table if (r[key],r['kg'])==(shape,base.kg)]
            return x
        payload,ref = select(rows,'id'),select(previous['results'])
        route,info = replay.geometry(case,payload,select(control)['geometry'],choice,ends)
        require(json.loads(json.dumps(info))==ref['geometry'] and payload['radius']==5.5,'Changed model')
        yield dict(payload=payload,route=route,baseline=ref,max=max(RADII))


def worker(job):
    req,mesh = job
    data = json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,timeout=480,
        input=json.dumps(dict(req,mesh=mesh),allow_nan=False,separators=(',',':')).encode()))
    print(mesh,data['shape'],data['kg'],sum(len(g['events']) for g in data['results']),flush=True)
    return data


def totals(rows,labels,links,radius):
    groups = [g for r in rows for g in r['results'] if g['label'] in labels]
    counts = []
    for i in range(4):
        count = dict(wall=0,fixed=0,projected=0,union=0,unflagged=0,upper=0,lower=0,rear=0,line=0)
        for group in groups:
            for event in group['events']:
                if event['mode']!=i:
                    continue
                hits = [links[h['i']] for h in event['hits']
                        if links[h['i']]['bit']==32 or h['gap']<=radius]
                wall = event['wall']
                count['wall'] += wall
                for key,other in [('fixed','projected'),('projected','fixed')]:
                    count[key] += wall or any(x['end']!=other for x in hits)
                if wall or hits:
                    count['union'] += 1
                    count['unflagged'] += not event['flag']
                if not wall:
                    for key,bit in zip(['upper','lower','rear','line'],[4,8,16,32]):
                        count[key] += any(x['bit']==bit for x in hits)
        counts.append(count)
    return dict(n=sum(g['n'] for g in groups),counts=counts)


def report(folder):
    pin = sources()
    jobs = list(requests(folder))
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(worker,[(job,m) for m in MESHES for job in jobs]))
    links = results[0]['links']
    require(len(jobs)==9 and all(r.pop('links')==links for r in results),'Incomplete paths')
    previous = b.read(replay.OUTPUT)['reports']['sameJunction']['results']
    margins = np.array([r['geometry']['interiorMm'] for r in previous])
    groups = dict(inputs.study.GROUPS,combined=inputs.study.GROUPS['first']+inputs.study.GROUPS['second'])
    studies = []
    for mesh in MESHES:
        rows = [r for r in results if r['mesh']==mesh]
        values = [dict(radiusMm=r,**{k:totals(rows,v,links,r) for k,v in groups.items()}) for r in RADII]
        studies.append(dict(mesh=mesh,values=values,rows=rows))
    require(sources()==pin,'Changed sources')
    return dict(sources=pin,links=links,lineRadiusMm=5.5,studies=studies,
                interiorMinMm=margins.min(axis=0).tolist(),modes=inputs.replay.cases.MODES,
                physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
