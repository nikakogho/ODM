"""Compare identical arm directions across five static support levels in all nine cases."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_via as v

b,d,e,p,require = v.b,v.d,v.e,v.p,v.require
JS = 'scripts/nine_persist.js'
OUTPUT = 'project/nine-persist.json'
LEVELS = (.05,.25,.5,.75,1.)


def sources():
    pin = v.sources()
    require(pin==b.read(v.OUTPUT)['sources'], 'Changed detour study')
    return {**pin, **{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (v.OUTPUT, JS, 'scripts/nine_persist.py')}}


def report():
    pin = sources()
    old = b.read(v.OUTPUT)
    selected = old['candidates'][old['selected']]['viaMm']
    first,other,_,_,a = e.r.mesh.c.run.first.batches.frames()
    n = len(first)
    groups = [dict(label='firstA',times=first,poses=a[:n]),
              dict(label='firstB',times=first,poses=a[n:2*n]),
              dict(label='firstSingle',times=other,poses=a[2*n:])]
    ends = np.array(p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'])
    radius = b.read(v.s.OUTPUT)['diameterMm']/2
    jobs = []
    with p.h.run.replay.inputs() as dirs:
        for case in d.prepare():
            shape,base,_,R,_,boxes = case
            cfg = p.h.config(dirs['reference'],base.kg,.001)
            eyes = d.shifted_eyes([cfg['geometry'][side+'_eye_lower_local_m'] for side in ('left','right')])
            info,data = v.trial(case,eyes,ends,selected)
            seg = np.array(data['segments'])
            segments = []
            for j,mid in enumerate(data['via']):
                under,out,rise,low,high = seg[j*5:j*5+5]
                segments.extend([under,out,rise,[low[0],mid],[mid,low[1]],high])
            segments = np.array(segments)
            length,centre = d.centroid(segments,R)
            require(abs(length-info['lengthMm'])<1e-8, 'Frame mismatch')
            m,delta = d.distribute(base,centre,0.,info['frameKg'])
            trials = []
            for f in LEVELS:
                q = m.balance(f,span=.08)
                require(not d.c.check(segments,R,q,boxes), 'New box crossing')
                obs = d.observe(base,m,delta,R,seg,ends,q,int(200*f))[0]
                trials.append(dict(data,f=obs))
            jobs.append((base.kg,dict(shape=shape,groups=groups,trials=trials,radius=radius)))
    def run(job):
        kg,data = job
        result = json.loads(subprocess.check_output(['node', JS],cwd=b.ROOT,timeout=240,text=True,
                            input=json.dumps(data,allow_nan=False)))
        shape = data['shape']
        if kg==120 and shape!='short':
            control, = [r for r in old['rows'] if r['shape']==shape and r['mesh']==64]
            for ref,trial in zip(control['groups'][1:],result,strict=True):
                require(trial['label']==ref['label'] and trial['counts'][1]==ref['results'][1],
                        'Lost quarter-support results')
        print(kg,shape,[(t['common'][0]['eligible'],t['persistent'],t['low'],t['high']) for t in result],flush=True)
        return dict(kg=kg,shape=shape,groups=result)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(run,jobs))
    require(len(rows)==9 and pin==sources(), 'Check cases')
    return dict(sources=pin,levels=LEVELS,mesh=64,rows=rows,loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
