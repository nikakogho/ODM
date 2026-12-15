"""Screen alternative lower support paths, then check the selected one on withheld arms."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_ends as e

b,d,s,p,require=e.b,e.d,e.s,e.p,e.require
OUTPUT = 'project/nine-via.json'
JS = 'scripts/nine_via.js'
SHIFT = 110
GRID = [(x,y,z) for x in (520,620,720) for y in (-310,-150,50) for z in (-50,170)]


def sources():
    pin = e.sources()
    require(pin==b.read(e.OUTPUT)['sources'], 'Changed endpoints')
    return {**pin, **{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (e.OUTPUT, JS, 'scripts/nine_via.py')}}


def trial(case,eyes,ends,via):
    shape, base, _, R, plane, boxes = case
    seg, _, _, _, _, _, _ = s.geometry(case,eyes,SHIFT,True)
    old = d.centroid(d.routes(base,case[2],R,eyes,False),R)[0]
    routes, points = [], []
    for j, sign in enumerate((-1,1)):
        under, out, rise, low, high = seg[j*5:j*5+5]
        mid = low[0] if via is None else np.array(via)*[sign,1,1]
        points.append(mid.tolist())
        routes.extend([under,out,rise,[low[0],mid],[mid,low[1]],high])
    routes = np.array(routes)
    length, centre = d.centroid(routes, R)
    kg = d.FRAME*length/old
    require(kg < d.FRAME+d.ROOM, 'Exceeded allowance')
    estimate = d.sensitivity(base,centre,kg,plane)
    require(estimate['heelMm']>0, 'No flat start')
    m,delta = d.distribute(base,centre,0,kg)
    state = m.balance(.25,span=.08)
    f = d.observe(base,m,delta,R,seg,ends,state,50)[0]
    hits = d.c.check(routes,R,state,boxes)
    return dict(viaMm=via,widthMm=float(np.ptp(routes[:,:,0])),lengthMm=length,
                boxHits=hits,**estimate),dict(via=points,segments=seg.tolist(),f=f)


def run(job):
    return json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,text=True,timeout=240,
                      input=json.dumps(job,allow_nan=False)))


def prepare():
    eyes,ends,data = e.prepare()
    cases = {case[0]:case for case in d.prepare() if case[1].kg==120 and case[0]!='short'}
    return eyes,ends,data,cases


def control(shape,mesh,row):
    data = b.read(e.OUTPUT)
    prior, = [v for v in data['rows'] if v['shape']==shape and v['mesh']==mesh]
    saved = prior['stats'][data['shiftsMm'].index(SHIFT)]
    require(all(row[k]==saved[k] for k in ('eligible','low','high','line','any')) and
            row['back']==saved['rise'], 'Straight lower support changed')


def report():
    pin = sources()
    eyes,ends,data,cases = prepare()
    second = dict(label='second',times=data['times'],poses=data['poses'])
    info,trials = zip(*(trial(cases['tall'],eyes,ends,via) for via in [None,*GRID]))
    sample, = run(dict(shape='tall',mesh=32,trials=trials,groups=[second],radius=data['radius']))
    control('tall',32,sample['results'][0])
    winner = min((i for i,t in enumerate(info) if not t['boxHits']),
                 key=lambda i:(sample['results'][i]['any'],info[i]['widthMm'],info[i]['frameKg']))
    via = info[winner]['viaMm']
    require(via is not None, 'Direct route won')
    first,other,_,_,a = e.r.mesh.c.run.first.batches.frames()
    n = len(first)
    require((n,len(other),len(a))==(3224,504,6952), 'Changed first clip')
    groups = [second, dict(label='firstA',times=first,poses=a[:n]),
              dict(label='firstB',times=first,poses=a[n:2*n]),
              dict(label='firstSingle',times=other,poses=a[2*n:])]
    jobs, alternatives = [], [None,via]
    for shape, case in cases.items():
        tests = [trial(case,eyes,ends,x)[1] for x in alternatives]
        jobs.extend(dict(shape=shape,mesh=k,trials=tests,groups=groups,radius=data['radius'])
                    for k in (32,64))
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = [dict(shape=job['shape'],mesh=job['mesh'],groups=result)
                for job,result in zip(jobs,pool.map(run,jobs),strict=True)]
    for row in rows:
        check = row['groups'][0]['results']
        control(row['shape'],row['mesh'],check[0])
        if row['shape']=='tall' and row['mesh']==32:
            require(check[1]==sample['results'][winner], 'Winner changed')
    sensitivity = []
    for case in d.prepare():
        shape,base = case[:2]
        # All three wearer masses have the same nominal line origins in this comparison.
        np.testing.assert_allclose(eyes[0,1:],base.eye,rtol=0,atol=1e-9)
        trialInfo, _ = trial(case,eyes,ends,via)
        sensitivity.append(dict(kg=base.kg,shape=shape,**trialInfo))
    require(pin==sources() and len(sensitivity)==9,'Changed inputs')
    return dict(sources=pin, shiftMm=SHIFT, selected=winner, candidates=info,
                sample=sample, rows=rows, sensitivity=sensitivity,
                fitVerified=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result['selected'])
    for row in result['rows']:
        print(row['shape'],row['mesh'],[[s['any'] for s in v['results']] for v in row['groups']])
