"""Check straight virtual line width, comparing unchanged and wider pull positions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

import numpy as np
from scripts import nine_close as prev

d, p, b, require = prev.d, prev.p, prev.b, prev.require
OUTPUT = 'project/nine-spacing.json'
JS = 'scripts/nine_spacing.js'
SHIFT = 10


def sources():
    pin = prev.sources()
    require(pin == b.read(prev.OUTPUT)['sources'], 'Arm control changed')
    return {**pin, **{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (prev.OUTPUT, JS, 'scripts/nine_spacing.py')}}


def geometry(case, eyes, shift, scaled):
    shape, base, old, R, plane, boxes = case
    shifted = eyes+np.array([[-1,0,0],[1,0,0]])*shift*.001
    segments = d.routes(base, old, R, shifted)
    length, centre = d.centroid(segments, R)
    priorLength = d.centroid(d.routes(base, old, R, eyes, False), R)[0]
    frame = d.FRAME*length/priorLength if scaled else d.FRAME
    model, delta = d.distribute(base, centre, 0, frame)
    return segments, length, frame, centre, model, delta, shifted


def controls(case, eyes, ends, radius, shift):
    shape, base, _, R, _, boxes = case
    seg, length, frame, centre, m, delta, _ = geometry(case, eyes, shift, False)
    frames = [d.observe(base,m,delta,R,seg,ends,m.balance(i/p.STEPS,span=.08),i)[0]
              for i in range(p.STEPS+1)]
    return dict(shiftMm=shift,frameKg=frame,lengthMm=length), payload(
        shape,seg,boxes,frames,radius,True,[32,64,128] if shift==0 else [64])


def payload(shape, segments, boxes, frames, radius, quick, meshes):
    return dict(shape=shape, segments=segments.tolist(), frames=frames, meshes=meshes,
                radius=radius, quick=quick, extended=not quick,
                boxes=[(k,v.tolist(),mm.tolist()) for k,v,mm in boxes])


def check(case, cfg, original, ends, feet, radius, shift):
    shape, base, _, R, plane, boxes = case
    eyes = d.shifted_eyes([cfg['geometry'][s+'_eye_lower_local_m'] for s in ('left','right')])
    seg, length, frame, centre, m, delta, shifted = geometry(case,eyes,shift,shift!=0)
    other = d.sensitivity(base,centre,frame,plane)
    require(other['heelMm']>0, 'Lost flat start')
    cfg = dict(cfg,equipment=dict(cfg['equipment'], lower_fraction=(7.01+frame)/30))
    dyn,state,raw,_ = p.h.run.inputs.adapt(*original,cfg)
    np.testing.assert_allclose(d.shifted_eyes(raw),eyes,rtol=0,atol=1e-10)
    scene = replace(dyn.i22b,wall_stiffness_n_per_m=dyn.i22b.wall_stiffness_n_per_m*p.base.PLAN['ratio'])
    a = scene.i21.a5b
    body = replace(a.body,lower_com_to_joint_local_m=(0.,*m.lower),
                   joint_to_upper_com_local_m=(0.,*m.upper))
    require(abs(body.upper_mass_kg-m.upperMass)<1e-8 and
            abs(body.total_mass_kg-base.kg-30)<1e-8, 'Changed mass')
    kernel = replace(scene,i21=replace(scene.i21,a5b=replace(a,body=body)))
    tips = tuple(tuple(map(float,v)) for v in np.array(p.read_tips())-delta)
    ports = tuple(tuple(map(float,v)) for v in shifted-delta)
    checks, frames, rows = [], [], []
    with patch.object(p,'read_tips',return_value=tips):
        for i in range(p.STEPS+1):
            f = i/p.STEPS
            q = m.balance(f,span=.08)
            checks.append(p.validate(kernel,state,ports,feet,R,q,f))
            frames.append(d.observe(base,m,delta,R,seg,ends,q,i)[0])
            rows.append(p.record(m,q,i))
    trace = p.summarize(rows)
    require(abs(b.share(q)-other['fullShare']) < 1e-8, 'Lost endpoint')
    old, = [r for r in b.read(d.OUTPUT)['rows'] if (r['kg'],r['shape'])==(base.kg,shape)]
    if not shift:
        require(trace == old['scenarios']['centred']['trace'], 'Changed previous path')
    return dict(kg=base.kg,shape=shape,shiftMm=shift,frameCentreMm=centre.tolist(),
                lengthMm=length,previousLengthMm=old['lengthMm'],balance=other,trace=trace,
                linear=max(v[0] for v in checks),angular=max(v[1] for v in checks)), payload(
                    shape,seg,boxes,frames,radius,False,[32,64])


def screen(pair):
    row, data = pair
    output = json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,timeout=180,text=True,
                        input=json.dumps(data,allow_nan=False)))
    require([v['mesh'] for v in output]==data['meshes'], 'Missing mesh')
    print(row.get('kg'),data['shape'], row['shiftMm'],
          output[-1]['baseline']['positive']['gapMm'],flush=True)
    return dict(**row, screens=output)


def summary(rows, radius):
    out = {}
    for shift in (0, SHIFT):
        items = [r for r in rows if r['shiftMm']==shift]
        require(len(items)==9, 'Cases changed')
        tables = [v for r in items for v in r['screens']]
        obstacles = [s for t in tables for s in t['screen']]
        conflicts = [v for s in obstacles for v in s['conflicts']]
        def clear(r, key):
            return all(not x['affected'] and not x['boxFlags'] for t in r['screens']
                       for x in (t[key]['zero'],t[key]['positive']))
        out[str(shift)] = dict(clear=sum(clear(r,'baseline') for r in items),
            extendedClear=sum(clear(r,'extended') for r in items),
            minSurfaceMm=min(t['extended'][k]['gapMm'] for t in tables for k in ('zero','positive'))-radius,
            minHeelMm=min(r['balance']['heelMm'] for r in items),
            boxesHit=any(s['boxesHit'] for s in obstacles),
            originalSupportsClear=all(s['baseline'] for s in obstacles),
            wall=sorted({v['key'] for v in conflicts if v['wall']}),
            away=sorted({v['key'] for v in conflicts if v['away']}),
            isolated=sorted({v['key'] for v in conflicts if v['lineOnly']}))
    return out


def report():
    pin = sources()
    radius = b.read('project/box-audit-inputs.json')['line']['diameterMm']/2
    require(radius==5.5 and p.STEPS==200,'Review nominal line width')
    cases = d.prepare()
    reference = b.read(prev.OUTPUT)
    target, = [v for v in cases if (v[0],v[1].kg)==(reference['shape'],reference['kg'])]
    ends = np.array(p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'])
    shapes = p.pitch.floor.shapes()
    original = p.prior.hold.reference()[:3]
    futures = []
    with ThreadPoolExecutor(max_workers=4) as pool, p.h.run.replay.inputs() as dirs:
        cfg = p.h.config(dirs['reference'],target[1].kg,.001)
        eyes = d.shifted_eyes([cfg['geometry'][s+'_eye_lower_local_m'] for s in ('left','right')])
        trials = list(pool.map(screen,[controls(target,eyes,ends,radius,x) for x in (0,SHIFT,25)]))
        for saved, new in zip(reference['results'],trials[0]['screens'],strict=True):
            r = new['baseline']['zero']
            require(abs(saved['gapMm']-r['gapMm'])<1e-7 and saved['part']==r['witness']['part'] and
                    saved['pose']==r['witness']['pose'], 'Changed forearm control')
        for case in cases:
            cfg = p.h.config(dirs['reference'],case[1].kg,.001)
            feet = np.array(shapes[case[0]]['dense'])/1000
            for shift in (0,SHIFT):
                futures.append(pool.submit(screen,check(case,cfg,original,ends,feet,radius,shift)))
        rows = [v.result() for v in futures]
    require(pin==sources(), 'Inputs changed')
    return dict(sources=pin,diameterMm=2*radius,shiftMm=SHIFT,checks=len(rows)*(p.STEPS+1),
                trials=trials,summary=summary(rows,radius),rows=rows,fitVerified=None,
                loadedMotion=None,slackShape=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result['summary'])
