"""Rebalance two paths, check intermediate wall crossings and replay the full matched sample."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_spans as screen

b,require,inputs = screen.b,screen.require,screen.inputs
d = inputs.prior.d
OUTPUT = 'project/nine-spans-replay.json'
JS = 'scripts/nine_spans_replay.js'


def sources():
    pin = screen.sources()
    require(b.read(screen.OUTPUT)['sources']==pin,'Changed screening')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (screen.OUTPUT,JS,'scripts/nine_spans_replay.py')}}


def geometry(case,payload,control,choice,ends):
    shape,base,old,R,plane,boxes = case
    trial = payload['trial']
    segments = np.array(trial['segments'])
    dx,dz = screen.LOW[choice['low']]
    fraction,offset = screen.UP[choice['high']]
    routes,low,high = [],[],[]
    for j,sign in enumerate((-1,1)):
        under,out,rise,edge,end = segments[j*5:j*5+5]
        mid = np.array(trial['via'][j])
        turn = .8*edge[0]+.2*mid+[sign*dx,0,dz]
        start = mid+fraction*(edge[1]-mid)
        via = .6*start+.4*end[1]+[sign*offset,0,0]
        lower = [[edge[0],turn],[turn,mid],[mid,edge[1]]]
        upper = [[start,via],[via,end[1]]]
        routes.extend([under,out,rise,*lower,*upper])
        low.extend(lower)
        high.extend(upper)
    routes = np.array(routes)
    length,centre = d.centroid(routes,R)
    mass = control['frameKg']*length/control['lengthMm']
    require(length-control['lengthMm']<=choice['maxExtraMm']+1e-5,'Frame length mismatch')
    require(np.ptp(routes[:,:,0])<=1440.000001 and mass<d.FRAME+d.ROOM,'Changed allowance')
    sensitivity = d.sensitivity(base,centre,mass,plane)
    model,delta = d.distribute(base,centre,0.,mass)
    margins = []
    for i in range(201):
        state = model.balance(i/200,span=.08)
        obs,_ = d.observe(base,model,delta,R,segments,ends,state,i)
        if i==50:
            frame = obs
            bodyHits = d.c.check(routes,R,state,boxes)
        normal = np.array(obs['normal'])
        for j,sign in enumerate((-1,1)):
            mid = np.array(trial['via'][j])
            start = mid+fraction*(np.array(obs['contacts'][j])-mid)
            via = .6*start+.4*np.array(obs['contacts'][j+2])+[sign*offset,0,0]
            # Fixed tips may compress beyond the virtual wall. Check every interior vertex.
            points = [low[3*j][1],mid,high[2*j][0],high[2*j][1],start,via]
            margins.append(obs['wall']-np.array(points)@normal)
            if i==50:
                low.append([mid,obs['contacts'][j]])
                high.extend([[start,via],[via,obs['contacts'][j+2]]])
    minima = np.min(margins,axis=0)
    info = dict(lengthMm=length,boxHits=bodyHits,interiorMm=minima.tolist(),**sensitivity)
    route = dict(trial=dict(trial,f=frame,branch=1+fraction),
                 low=np.array(low).tolist(),high=np.array(high).tolist())
    return route,info


def summarize(results):
    totals = {}
    old = b.read(inputs.trade.OUTPUT)
    for clip,labels in inputs.study.GROUPS.items():
        groups = [g for row in results for g in row['results'] if g['label'] in labels]
        totals[clip] = {}
        for i,k in enumerate(inputs.replay.cases.MODES):
            rows = [g['counts'][i] for g in groups]
            v = {key:sum(r[key] for r in rows) for key in rows[0]}
            require(v['before']==old['totals'][clip][k]['includingWall'] and
                    v['blocked']+v['wall']==v['before']+v['added']-v['removed'],'Lost observations')
            totals[clip][k] = dict(v,includingWall=v['blocked']+v['wall'])
    return totals


def report(folder):
    pin = sources()
    options = b.read(screen.OUTPUT)
    choices = dict(best=options['selected']['paired'],
        sameJunction=min((o for o in options['options'] if screen.UP[o['high']][0]==.9),
            key=lambda x:(max(x['counts']),sum(x['counts']),x['maxExtraMm'])))
    for c in choices.values():
        require(any(screen.LOW[c['low']]) and screen.UP[c['high']][1]!=0,'Expected two bends')
    rows = [json.loads(raw) for raw in inputs.load(folder)]
    ends = np.array(inputs.prior.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'])
    control = b.read(inputs.trade.OUTPUT)['results']
    previous = b.read(screen.ref.OUTPUT)['rows']
    jobs = []
    for case in inputs.prior.d.prepare():
        shape,base = case[:2]
        def select(table,key='shape'):
            x, = [r for r in table if (r[key],r['kg'])==(shape,base.kg)]
            return x
        data = select(rows,'id')
        for label,c in choices.items():
            route,info = geometry(case,data,select(control)['geometry'],c,ends)
            jobs.append((label,dict(payload=data,baseline=select(previous),route=route),info))
    def worker(job):
        label,request,info = job
        data = json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,timeout=360,
               input=json.dumps(request,allow_nan=False,separators=(',',':')).encode()))
        print(label,data['kg'],data['shape'],min(info['interiorMm']),flush=True)
        return label,dict(data,geometry=info)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(worker,jobs))
    reports = {}
    for label,c in choices.items():
        data = [r for k,r in results if k==label]
        reports[label] = dict(results=data,totals=summarize(data),low=c['low'],high=c['high'])
    require(len(results)==18 and sources()==pin,'Incomplete study')
    return dict(sources=pin,reports=reports,physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
