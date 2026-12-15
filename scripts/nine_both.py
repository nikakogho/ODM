"""Hold both hands at the earlier world pose for the entire matched sample."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_targets as prior

b,require,d,l = prior.b,prior.require,prior.d,prior.levels
JS = 'scripts/nine_both.js'
OUTPUT = 'project/nine-both.json'


def sources():
    pin = prior.sources()
    require(b.read(prior.OUTPUT)['sources']==pin,'Changed correction')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (prior.OUTPUT,JS,'scripts/nine_both.py')}}


def worker(job):
    row = json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,timeout=360,
        input=json.dumps(job,allow_nan=False,separators=(',',':')).encode()))
    print(row['shape'],row['kg'],sum(len(g['events']) for g in row['results']),flush=True)
    return row


def events(rows,labels,mode):
    for row in rows:
        for group in row['results']:
            if group['label'] in labels:
                for e in group['events']:
                    if e['mode']==mode:
                        yield (row['shape'],row['kg'],group['label'],e['index']),e


def compare(rows,levels,targets,labels,mode):
    sample = list(events(rows,labels,mode))
    changed = dict(sample)
    require(len(sample)==len(changed),'Repeated observation')
    n = sum(g['n'] for row in rows for g in row['results'] if g['label'] in labels)
    old = dict(events(levels['rows'],labels,mode))
    def at(level):
        return {key for key,e in old.items() if any(s['level']==level for s in e['seen'])}
    before = dict(quarter=at(25),full=at(100))
    cleared = {(r['shape'],r['kg'],c['label'],c['index']) for r in targets['rows'] for c in r['records']
               if c['label'] in labels and c['mode']==mode and c['status']=='clear'}
    require(cleared<=before['full'],'Unknown correction')
    before['selective'] = before['full']-cleared
    diffs = {}
    for name,keys in before.items():
        diffs[name] = dict(blocked=len(keys),kept=len(keys & changed.keys()),
                           added=len(changed.keys()-keys),cleared=len(keys-changed.keys()))
    misses = [m for e in changed.values() for m in e.get('misses',[])]
    links = levels['links']
    contacts = [[links[h['i']] for h in e['hits']] for e in changed.values() if e['status']=='support']
    counts = {k:sum(e['status']==k for e in changed.values()) for k in ('range','wall','support')}
    require(sum(counts.values())==len(changed)<=n,'Missing status')
    return dict(n=n,blocked=len(changed),**counts,unflagged=sum(not e['flag'] for e in changed.values()),
                comparisons=diffs,armsOutside=len(misses),maxMissMm=max((m['mm'] for m in misses),default=0),
                minHandGapMm=min((m['handMm'] for m in misses),default=None),
                beyondFive=sum(m['mm']>5 for m in misses),
                upper=sum(any(p['bit']==4 for p in links) for links in contacts),
                lower=sum(any(p['bit']==8 for p in links) for links in contacts))


def summary(rows,levels,targets):
    groups = l.r.inputs.study.GROUPS
    return {name:[compare(rows,levels,targets,labels,mode) for mode in range(4)]
            for name,labels in dict(groups,combined=groups['first']+groups['second']).items()}


def report(folder):
    pin = sources()
    levels,targets = b.read(l.OUTPUT),b.read(prior.OUTPUT)
    ends = np.array(d.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'])
    jobs = []
    for case,req,ctrl in zip(d.prepare(),l.r.requests(folder),levels['rows'],strict=True):
        routes,checks = l.stances(case,req,ends)
        require(checks==ctrl['checks'] and (ctrl['shape'],ctrl['kg'])==(case[0],case[1].kg),'Changed case')
        jobs.append(dict(payload=req['payload'],routes=routes,limit=l.LIMIT))
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(worker,jobs))
    totals = summary(rows,levels,targets)
    for name,values in totals.items():
        for i,v in enumerate(values):
            earlier = levels['totals'][name][i]
            require(v['n']==earlier['n'],'Changed sample')
            for k,j in [('quarter',1),('full',-1)]:
                ref = earlier['levels'][j]
                require(v['comparisons'][k]['blocked']==ref['wall']+ref['arm'],'Changed control')
    require(sources()==pin,'Changed sources')
    return dict(sources=pin,rows=rows,totals=totals,physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
