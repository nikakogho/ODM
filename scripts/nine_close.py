"""Locate and refine the smallest baseline separation for the revised virtual frame."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_detour as d

p, b, require = d.p, d.b, d.require
JS = 'scripts/nine_close.js'
OUTPUT = 'project/nine-close.json'


def sources():
    pin = d.sources()
    require(pin == b.read(d.OUTPUT)['sources'], 'Changed baseline')
    return {**pin, **{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (d.OUTPUT, JS, 'scripts/nine_close.py')}}


def report():
    pin = sources()
    data = b.read(d.OUTPUT)
    ref = min(data['rows'],key=lambda r:r['scenarios']['centred']['geometry'][1]['fixed']['armGapMm'])
    shape, base, old, R, plane, boxes = next(v for v in d.prepare()
        if (v[0], v[1].kg) == (ref['shape'], ref['kg']))
    with p.h.run.replay.inputs() as dirs:
        cfg = p.h.config(dirs['reference'],base.kg,.001)
        eyes = d.shifted_eyes([cfg['geometry'][s+'_eye_lower_local_m'] for s in ('left','right')])
    ends = np.array(p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'])
    seg = d.routes(base, old, R, eyes)
    centre = d.centroid(seg,R)[1]
    np.testing.assert_allclose(centre, ref['frameCentreMm'], rtol=0, atol=1e-8)
    m, delta = d.distribute(base, centre, 0.)
    frames = [d.observe(base,m,delta,R,seg,ends,m.balance(i/p.STEPS,span=.08),i)[0]
              for i in range(p.STEPS+1)]
    payload = dict(shape=shape,segments=seg.tolist(),frames=frames)
    out = json.loads(subprocess.check_output(['node', JS], cwd=b.ROOT, timeout=120, text=True,
                     input=json.dumps(payload,allow_nan=False)))
    for g, new in zip(ref['scenarios']['centred']['geometry'],out[:2],strict=True):
        require(g['mesh']==new['mesh'] and abs(g['fixed']['armGapMm']-new['gapMm']) < 1e-7,
                'Lost arm control')
    require(pin==sources(), 'Inputs changed')
    return dict(sources=pin,kg=base.kg,shape=shape,steps=p.STEPS,results=out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(result['results'])
