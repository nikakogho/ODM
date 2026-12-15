"""Check the unchanged rear support centrelines against the virtual rear boxes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_pull as n

b, p, require = n.b, n.p, n.require
OUTPUT = 'project/nine-brace.json'
ROOTS = """
const g=require('./scripts/guided_fit');
const {profiles}=require('./project/rig-profiles');
const out={};
for(const shape of ['short','middle','tall']){
  const profile=profiles.find(t=>t.id===shape);
  out[shape]=[32,64].map(k=>g.shape(profile,k).rear);
}
console.log(JSON.stringify(out));
"""


def sources():
    pin = n.sources()
    require(pin == b.read(n.OUTPUT)['sources'], 'Changed transfer')
    return {**pin, **{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (n.OUTPUT, 'scripts/nine_brace.py')}}


def segment(a, z, centre, mm):
    # Clip [0,1] to the interior along each local box axis.
    lo, hi = 0., 1.
    for x, d, h in zip(a-centre, z-a, mm*.5, strict=True):
        if abs(d) < 1e-10:
            if abs(x) >= h:
                return None
        else:
            left, right = sorted(((-h-x)/d, (h-x)/d))
            lo, hi = max(lo, left), min(hi, right)
            if hi-lo <= 1e-10:
                return None
    t = .5*(lo+hi)
    depth = min(mm*.5-abs((1-t)*a+t*z-centre))
    require(depth > 0, 'Non-interior witness')
    return dict(fraction=t, insideMm=depth)


def basis(a):
    return np.array([p.V.rotate(p.quaternion(a), v) for v in np.eye(3)])


def geometry(base, frame, roots):
    R, shift = p.pitch.floor.frame.registration(base.kg)
    offset = 1000*(np.array([0., *base.lower])@R-shift)
    prior, = [r for r in frame['runs'] if r['kg'] == base.kg and r['mode'] == 'reference']
    np.testing.assert_allclose(offset, prior['offset'], rtol=0, atol=1e-7)
    tip = np.array(frame['closest']['bend'])
    require(list(tip) == [155, 450, -500], 'Changed bend')
    np.testing.assert_allclose(roots[0], roots[1], rtol=0, atol=1e-8)
    links = []
    for j, sign in enumerate((-1, 1)):
        root = np.array(roots[0][j])
        require(root[0]*sign > 0 and root[2] < 0, 'Check rear belt')
        links.append([root, tip*[sign,1,1]-offset])
    return np.array(links), R


def check(links, R, q, boxes):
    # From the shared joint, lower drawing -> world -> upper drawing.
    A, B = basis(q['lower']), basis(q['upper'])
    M = R.T@A@B.T
    hits = []
    for side, (a, z) in enumerate(links@M):
        for key, centre, mm in boxes:
            witness = segment(a, z, centre, mm)
            if witness:
                t = witness['fraction']
                point = ((1-t)*links[side,0]+t*links[side,1])@R.T@A
                # Verify the witness lies inside by projection in world coordinates.
                gap = min(mm*.5-abs(B@(point-centre@B)))
                require(abs(gap-witness['insideMm']) < 1e-7, 'Witness did not replay')
                hits.append(dict(side=side, box=key, **witness))
    return hits


def report():
    pin = sources()
    data = b.read(n.OUTPUT)
    info, inventory = b.inventory(), b.read('project/nine-boxes.json')
    frame = b.read('project/frame-fit.json')
    roots = json.loads(subprocess.check_output(['node','-e',ROOTS], cwd=b.ROOT, text=True))
    rows = []
    for ref in b.read(p.OUTPUT)['cases']:
        base, shape = p.pitch.Model(**ref['model']), ref['profile']
        plane = info['planesMm'][shape]
        links, R = geometry(base, frame, roots[shape])
        for key in info['layouts']:
            prior, = [r for r in data['rows'] if (r['kg'], r['shape'], r['layout']) ==
                      (base.kg, shape, key)]
            h, rear = b.geometry(base, info, shape, key)
            boxes = [(v['index'], np.array(v['centre'])-[0,0,plane], np.array(v['mm']))
                     for v in inventory['layouts'][key]['items']]
            require(len(boxes) == 9, 'Changed inventory')
            for name, offset in zip(n.NAMES, (0, plane, -plane), strict=True):
                model = b.placed(base, h, rear+offset*info['remainingUpperKg']/info['boxKg'], info['boxKg'])
                m = n.moved(model, n.SHIFT)
                saved = prior['scenarios'][name]
                require(abs(n.start(m)-saved['heelMm']) < 1e-8, 'Changed transfer')
                first = check(links, R, m.solve(m.flat, 0., 0), boxes)
                require(first == check(links, R, model.solve(model.flat, 0., 0), boxes),
                        'Unloaded geometry changed with pull point')
                last = n.endpoint(model, n.SHIFT)
                require(abs(b.share(last)-saved['wallShare']) < 1e-9, 'Changed endpoint')
                final = check(links, R, last, boxes)
                rows.append(dict(shape=shape, kg=base.kg, layout=key, other=name,
                                 flatStart=saved['path'] is not None, start=first, end=final))
    require(len(rows) == 54 and pin == sources(), 'Review cases or inputs')
    return dict(sources=pin, rows=rows, betweenSamples=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(json.dumps(result, indent=2, allow_nan=False)+'\n')
    for key in ('flat','stack'):
        for name in n.NAMES:
            rows = [r for r in result['rows'] if r['layout'] == key and r['other'] == name]
            print(key, name, sum(bool(r['start']) for r in rows), sum(bool(r['end']) for r in rows),
                  sorted({v['box'] for r in rows for v in r['start']+r['end']}))
