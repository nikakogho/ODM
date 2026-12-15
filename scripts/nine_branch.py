"""Assess upper link origins on the earlier lower path without widening the frame."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_persist as prior

v = prior.v
p,b,d,e,require = v.p,v.b,v.d,v.e,v.require
JS = 'scripts/nine_branch.js'
OUTPUT = 'project/nine-branch.json'
BRANCHES = (0, .25, .5, .75, 1., 1.25, 1.5, 1.75, 1.9)


def sources():
    pin = prior.sources()
    require(pin==b.read(prior.OUTPUT)['sources'], 'Check previous replay')
    return {**pin, **{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (prior.OUTPUT,JS,'scripts/nine_branch.py')}}


def inputs():
    eyes,ends,data = e.prepare()
    first,other,_,_,a = e.r.mesh.c.run.first.batches.frames()
    n = len(first)
    groups = [dict(label='firstA',times=first,poses=a[:n]),
              dict(label='firstB',times=first,poses=a[n:2*n]),
              dict(label='firstSingle',times=other,poses=a[2*n:]),
              dict(label='second',times=data['times'],poses=data['poses'])]
    return eyes,ends,groups,data['radius']


def trial(case,eyes,ends,branch):
    shape,base,old,R,plane,boxes = case
    via = b.read(v.OUTPUT)
    selected = via['candidates'][via['selected']]['viaMm']
    ref, data = v.trial(case,eyes,ends,selected)
    seg = np.array(data['segments'])
    routes = []
    for j,pt in enumerate(data['via']):
        under,out,rise,low,high = seg[j*5:j*5+5]
        mid = np.array(pt)
        upper = (low[0]+branch*(mid-low[0]) if branch<=1 else mid+(branch-1)*(low[1]-mid))
        routes.extend([under,out,rise,[low[0],mid],[mid,low[1]],[upper,high[1]]])
    routes = np.array(routes)
    length,centre = d.centroid(routes,R)
    mass = ref['frameKg']*length/ref['lengthMm']
    require(mass < d.FRAME+d.ROOM and np.ptp(routes[:,:,0])==ref['widthMm'], 'Frame limit')
    sensitivity = d.sensitivity(base,centre,mass,plane)
    m,delta = d.distribute(base,centre,0.,mass)
    require(sensitivity['heelMm']>0,'Flat start lost')
    state = m.balance(.25,span=.08)
    f = d.observe(base,m,delta,R,seg,ends,state,50)[0]
    hits = d.c.check(routes,R,state,boxes)
    # Distance to the wall varies linearly along a straight link. Check the
    # branch, the midpoint and the end under both contact conventions.
    observations = []
    for i in range(201):
        q = m.balance(i/200,span=.08)
        obs,_ = d.observe(base,m,delta,R,seg,ends,q,i)
        normal = np.asarray(obs['normal'])
        for j in range(2):
            attach,tip = routes[6*j+5]
            a = obs['wall']-normal@attach
            z = obs['wall']-normal@tip
            proj = (attach if branch<=1 else
                    (2-branch)*np.array(data['via'][j])+(branch-1)*np.array(obs['contacts'][j]))
            c = obs['wall']-normal@proj
            require(abs(obs['wall']-normal@obs['contacts'][j+2])<1e-7,'Lost projected tip')
            observations.append([a,c,(a+z)/2,c/2,z,max(0.,-z)/(a-z) if z<0 else 0.])
    a,c0,mid,midProjected,tip,_ = np.min(observations,axis=0)
    require(min(a,c0,mid,midProjected)>0,'Review wall crossing')
    wall = dict(startMm=a,projectedStartMm=c0,midMm=mid,projectedMidMm=midProjected,
                fixedTipMm=tip,maxFractionBeyond=max(t[-1] for t in observations))
    return dict(branch=branch,lengthMm=length,boxHits=hits,wall=wall,**sensitivity),dict(data,branch=branch,f=f)


def run(payload):
    return json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,timeout=300,text=True,
                      input=json.dumps(payload,allow_nan=False)))


def verify(kg, shape, rows):
    ref, = [v for v in b.read(prior.OUTPUT)['rows'] if (v['kg'],v['shape'])==(kg,shape)]
    for group in ref['groups']:
        actual, = [r['stats'][0] for r in rows if r['label']==group['label']]
        require(all(actual[k]==group['counts'][1][k] for k in
                    ('eligible','any','low','high','back','line')), 'Lost first clip control')
    if kg==120 and shape!='short':
        old, = [r for r in b.read(v.OUTPUT)['rows'] if r['shape']==shape and r['mesh']==64]
        actual, = [r['stats'][0] for r in rows if r['label']=='second']
        require(all(actual[k]==old['groups'][0]['results'][1][k] for k in
                    ('eligible','any','low','high','back','line')), 'Lost second clip control')


def summary(rows):
    result = []
    for i,branch in enumerate(BRANCHES):
        group = [g['common'][i] for row in rows for g in row['groups'] if g['label']!='firstB']
        cases = [row['info'][i] for row in rows]
        result.append(dict(branch=branch,**{k:sum(x[k] for x in group)
                           for k in ('eligible','any','low','high','back','line','occupied')},
                           maxFrameKg=max(x['frameKg'] for x in cases),
                           minHeelMm=min(x['heelMm'] for x in cases),
                           minRearHeelMm=min(x['rearHeelMm'] for x in cases),
                           minRoomKg=min(x['roomKg'] for x in cases)))
    return result


def report():
    pin = sources()
    eyes,ends,groups,radius = inputs()
    def evaluate(case):
        shape,base = case[:2]
        info,trials = zip(*(trial(case,eyes,ends,x) for x in BRANCHES))
        result = run(dict(shape=shape,mesh=64,radius=radius,trials=trials,groups=groups))
        verify(base.kg,shape,result)
        print(base.kg,shape,[[x['high'] for x in g['common']] for g in result if g['label']!='firstB'],flush=True)
        return dict(kg=base.kg,shape=shape,groups=result,info=info)
    cases = d.prepare()
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(evaluate,cases))
    require(len(rows)==9 and pin==sources(),'Changed cases or inputs')
    return dict(sources=pin,verticalShare=.25,mesh=64,summary=summary(rows),rows=rows,
                loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print([(x['branch'],x['any'],x['high'],x['low'],x['occupied']) for x in result['summary']])
