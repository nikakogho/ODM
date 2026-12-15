"""Fixed-frame endpoint checks on one short 60 kg drawing, with revised row moments."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_depth_frame as frame, nine_rows as rows

depth, require, read, ROOT = frame.depth, rows.require, rows.read, rows.ROOT
OUTPUT = 'project/nine-row-frame.json'
CASES = (('LDB',0), ('LBD',10), ('LBD',20))


def sources():
    pins = {}
    for study in (frame, rows):
        current = study.sources()
        require(current == read(study.OUTPUT)['sources'], 'Changed '+study.OUTPUT)
        pins.update(current)
        pins[study.OUTPUT] = sha256((ROOT/study.OUTPUT).read_bytes()).hexdigest()
    pins['scripts/nine_row_frame.py'] = sha256(Path(__file__).read_bytes()).hexdigest()
    return pins


def relocate(model, original, order, step):
    layout = rows.geometry(order, step)
    delta = rows.shift(layout, 'nominal')
    boxes = []
    for (i,c,size), item in zip(original,layout,strict=True):
        require(item['index']==i and np.array_equal(size,item['mm']), 'Changed box')
        centre = np.array(item['centre'])-[0,0,depth.CONTROL]
        if (order,step)==CASES[0]:
            np.testing.assert_allclose(centre,c,atol=1e-10,rtol=0)
        boxes.append((i,centre,size))
    upper = tuple(v+d/model.upperMass for v,d in zip(model.upper,delta,strict=True))
    return replace(model,upper=upper), boxes, delta


def move_plane(model, boxes, plane):
    parts, total = depth.inventory()
    dy, dz = model.upper
    centre = (dy,dz-total*(plane-depth.CONTROL)/1000/model.upperMass)
    # Independent first-moment reconstruction from the relocated collision geometry.
    moment = np.array([.28*(model.upperMass-total),0.])
    for (w,_,_), (_,c,_) in zip(parts, boxes, strict=True):
        moment += w*(c[1:]-[0,plane-depth.CONTROL])/1000
    np.testing.assert_allclose(moment,np.array(centre)*model.upperMass,atol=1e-10,rtol=0)
    require(hypot(*moment)*model.gravity<model.spring, 'Ambiguous torso root')
    return replace(model,upper=centre)


def check(plane, model, parts, solve):
    try:
        pose = solve(plane, model)
    except ValueError as exc:
        if 'different signs' not in str(exc):
            raise
        return dict(planeMm=plane, upper=model.upper, stop='unbracketed', entry=None,
                    start=None, full=None)
    return dict(**pose, stop=None, start=frame.clearance(parts,plane,pose['loadedRad']),
                full=frame.clearance(parts,plane,pose['endRad']))


def report():
    pin = sources()
    old, old_frame = read(depth.OUTPUT), read(frame.OUTPUT)
    cfg, model, tips = depth.prepare()
    control, fixed, R, original_boxes = frame.frame()
    earlier, = [r for r in read(frame.levels.OUTPUT)['rows'] if (r['shape'],r['kg'])==('short',60)]
    for ref in earlier['checks']:
        q = control.balance(ref['level']/100,span=.08)
        gap = frame.clearance((fixed,R,original_boxes),depth.CONTROL,[q['lower'],q['upper']])
        require(all(ref[k]==v for k,v in gap.items()), 'Changed frame control')
    ref, length = depth.drive.standing(model,cfg,cfg['drive']['tail_tension_n'])
    location = depth.drive.slip.location(model,ref)
    support = model.weight-ref['ground']
    floor = depth.prior.p.pitch.floor
    dx = floor.frame.g.a.base.trial.reference(60)['ends'][0][0]-cfg['geometry']['left_eye_lower_local_m'][0]
    original, shapes = depth.load.reference(), floor.shapes()

    def solve(plane, moved):
        return depth.row(cfg,moved,tips,original,plane,location,length,support,dx)

    result = []
    with patch.object(floor,'shapes',lambda: shapes):
        for order, step in CASES:
            base, boxes, delta = relocate(model,original_boxes,order,step)
            for plane in depth.PLANES:
                row = check(plane,move_plane(base,boxes,plane),(fixed,R,boxes),solve)
                if (order,step)==CASES[0]:
                    prior, = [r for r in old['rows'] if r['planeMm']==plane]
                    geometry, = [r for r in old_frame['rows'] if r['planeMm']==plane]
                    require(row['stop'] is None and row['entry']==prior['entry'], 'Changed control entry')
                    for k in ('heelMm','loadedHeelMm','fullShare','upper','loadedRad','endRad'):
                        np.testing.assert_allclose(row[k],prior[k],atol=1e-8,rtol=0)
                    for k in ('start','full'):
                        require(abs(row[k]['minBoxMm']-geometry[k]['minBoxMm'])<1e-8 and
                                row[k]['withinRadius']==geometry[k]['withinRadius'], 'Changed frame gap')
                result.append(dict(order=order, stepMm=step, momentChangeKgM=delta, **row))
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin, kg=model.kg, shape='short', gearKg=model.gearKg, pairKg=depth.PAIR,
                packKg=depth.pack.pack_mass(), upperKg=model.upperMass, radiusMm=frame.levels.LIMIT,
                frameSegments=len(fixed), boxes=len(original_boxes), controls=len(earlier['checks']),
                scope='Fixed frame, nominal pack. Each gap is the minimum centreline-to-box distance '
                      'at one supplied static endpoint. Failed flat entries remain separate.',
                rows=result, transition=None, loadedMotion=None, physicalFit=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    text = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
