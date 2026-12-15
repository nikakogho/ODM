"""Cross-check line and support conflicts using arm directions from both clips."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_spacing as s, nine_pair_mesh as mesh

p, b, d, require = s.p, s.b, s.d, s.require
OUTPUT = 'project/nine-reach.json'
JS = 'scripts/nine_reach.js'


def sources():
    pin = s.sources()
    require(pin == b.read(s.OUTPUT)['sources'], 'Spacing changed')
    earlier = mesh.sources()
    previous = b.read('project/nine-pair.json')['sources']
    require(all(previous.get(k)==v and pin.get(k,v)==v for k,v in earlier.items()),
            'Replay source mismatch')
    pin.update(earlier)
    pin['project/nine-pair.json'] = sha256((b.ROOT/'project/nine-pair.json').read_bytes()).hexdigest()
    return {**pin, **{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (s.OUTPUT, JS, 'scripts/nine_reach.py')}}


def report():
    pin = sources()
    first, other, _, _, a = mesh.c.run.first.batches.frames()
    _, second, later, _ = mesh.c.run.second.inputs()
    n = len(first)
    require((n,len(other),len(second),len(a),len(later))==(3224,504,4182,6952,4182),
            'Changed clip controls')
    groups = [dict(label=label,poses=poses,times=times) for label,poses,times in
              [('firstA',a[:n],first),('firstB',a[n:2*n],first),
               ('firstSingle',a[2*n:],other),('second',later,second)]]
    prior = b.read(s.OUTPUT)
    ends = np.array(p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'])
    with p.h.run.replay.inputs() as dirs:
        cfg = p.h.config(dirs['reference'],120,.001)
        eyes = d.shifted_eyes([cfg['geometry'][side+'_eye_lower_local_m'] for side in ('left','right')])
    jobs = []
    for case in d.prepare():
        shape, base, _, R, _, _ = case
        if base.kg != 120 or shape == 'short':
            continue
        trials = []
        for shift in (0,s.SHIFT):
            seg, length, _, _, m, delta, _ = s.geometry(case,eyes,shift,shift!=0)
            ref, = [v for v in prior['rows'] if (v['kg'],v['shape'],v['shiftMm'])==(120,shape,shift)]
            require(abs(length-ref['lengthMm']) < 1e-8, 'Frame mismatch')
            obs = d.observe(base,m,delta,R,seg,ends,m.balance(.25,span=.08),50)[0]
            trials.append(dict(segments=seg.tolist(), f=obs))
        jobs.extend(dict(shape=shape,mesh=k,groups=groups,trials=trials,radius=prior['diameterMm']/2)
                    for k in (32,64))
    def run(job):
        raw = subprocess.check_output(['node',JS],text=True,cwd=b.ROOT,timeout=180,
                                      input=json.dumps(job,allow_nan=False))
        return json.loads(raw)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(run,jobs))
    require(len(rows)==4 and pin==sources(), 'Changed inputs')
    for r in rows:
        old,new = r['controls']
        if r['shape']=='middle':
            require(all(x['forward']['bothLow'] and not x['forward']['wall'] for x in (old,new)),
                    'Missing lower contact')
        else:
            require(old['raised']['line'] and not new['raised']['line'], 'Missing line control')
    return dict(sources=pin,kg=120,share=.25,rows=rows,loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
    for r in result['rows']:
        print(r['shape'],r['mesh'],[[v['stats'][1][k] for k in
              ('wall','lineAway','lowAway','highAway','riseAway')] for v in r['result']])
