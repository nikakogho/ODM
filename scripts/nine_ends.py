"""Separate fixed endpoint obstructions from intersections along virtual supports."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_reach as r

p,b,d,s,require = r.p,r.b,r.d,r.s,r.require
JS = 'scripts/nine_ends.js'
OUTPUT = 'project/nine-ends.json'
SHIFTS = (10,60,110,160,210,260,310,360,410)


def sources():
    pin = r.sources()
    require(pin==b.read(r.OUTPUT)['sources'], 'Check earlier arm comparison')
    return {**pin, **{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (r.OUTPUT, JS, 'scripts/nine_ends.py')}}


def prepare():
    _, times, poses, _ = r.mesh.c.run.second.inputs()
    require(len(times)==len(poses)==4182, 'Changed second clip')
    arms = b.read(s.OUTPUT)
    ends = np.array(p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'])
    with p.h.run.replay.inputs() as dirs:
        cfg = p.h.config(dirs['reference'],120,.001)
        eyes = d.shifted_eyes([cfg['geometry'][side+'_eye_lower_local_m'] for side in ('left','right')])
    data = dict(radius=arms['diameterMm']/2,poses=poses,times=times)
    return eyes,ends,data


def trial(case, eyes, ends, shift):
    shape, base, _, R, plane, boxes = case
    seg,length,kg,centre,m,delta,_ = s.geometry(case,eyes,shift,True)
    room = d.FRAME+d.ROOM-kg
    require(room>0, 'Mass budget exceeded')
    estimate = d.sensitivity(base,centre,kg,plane)
    require(estimate['heelMm']>0, 'Flat start failed')
    f = d.observe(base,m,delta,R,seg,ends,m.balance(.25,span=.08),50)[0]
    return dict(shiftMm=shift,widthMm=float(np.ptp(seg[:,:,0])),lengthMm=length,
                **estimate),dict(segments=seg.tolist(),f=f)


def run(data):
    raw = subprocess.check_output(['node',JS],cwd=b.ROOT,text=True,timeout=240,
                                  input=json.dumps(data,allow_nan=False))
    row = json.loads(raw)
    old, = [v for v in b.read(r.OUTPUT)['rows'] if
            (v['mesh'],v['shape'])==(row['mesh'],row['shape'])]
    ref, = [v['stats'][1] for v in old['result'] if v['label']=='second']
    ctrl = row['stats'][0]
    require(ctrl['eligible']==4182-ref['wall'] and
            all(ctrl[k]==ref[k+'Away'] for k in ('line','low','high','rise','bothLow','bothHigh')),
            'Changed control')
    return row


def report():
    pin = sources()
    eyes,ends,data = prepare()
    jobs,geometry = [],{}
    for case in d.prepare():
        shape, base = case[:2]
        if base.kg!=120 or shape=='short':
            continue
        info,trials = zip(*(trial(case,eyes,ends,x) for x in SHIFTS))
        geometry[shape] = info
        jobs.extend(dict(**data,trials=trials,shape=shape,mesh=mesh) for mesh in (32,64))
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(run,jobs))
    require(len(rows)==4 and pin==sources(), 'Check channels')
    return dict(sources=pin,kg=120,verticalShare=.25,shiftsMm=SHIFTS,geometry=geometry,
                rows=rows,fitVerified=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
    for v in result['rows']:
        print(v['shape'], v['mesh'], [[a[k] for k in ('eye','tip','line','low','high','rise','any')]
                                    for a in v['stats']])
