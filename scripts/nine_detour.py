"""Virtual rear clearance and the static effects of redistributing the frame allowance."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

import numpy as np
from scipy.optimize import brentq
from scripts import nine_brace as c

b, n, p, require = c.b, c.n, c.p, c.require
OUTPUT = 'project/nine-detour.json'
JS = 'scripts/nine_detour.js'
FRAME = 2.65934
ROOM = 1.03066



def sources():
    pin = c.sources()
    require(pin == b.read(c.OUTPUT)['sources'], 'Earlier frame changed')
    return {**pin, **{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (c.OUTPUT, JS, 'scripts/nine_detour.py')}}


def prepare():
    info = b.inventory()
    archived = b.read('project/traction-ledger.json')['archived']['frame']
    require(archived['kg'] == FRAME == info['frameKg'] and
            abs(FRAME+ROOM-info['remainingUpperKg']) < 1e-8, 'Changed mass ledger')
    frame = b.read('project/frame-fit.json')
    roots = json.loads(subprocess.check_output(['node','-e',c.ROOTS], cwd=b.ROOT, text=True))
    cases = []
    for ref in b.read(p.OUTPUT)['cases']:
        base, shape = p.pitch.Model(**ref['model']), ref['profile']
        old, R = c.geometry(base, frame, roots[shape])
        plane = info['planesMm'][shape]
        items = b.read('project/nine-boxes.json')['layouts']['flat']['items']
        boxes = [(v['index'], np.array(v['centre'])-[0,0,plane], np.array(v['mm'])) for v in items]
        # Recover the original intersections at both endpoints.
        h, rear = b.geometry(base, info, shape, 'flat')
        original = b.placed(base, h, rear, info['boxKg'])
        prior, = [r for r in b.read(c.OUTPUT)['rows'] if
                  (r['kg'],r['shape'],r['layout'],r['other']) == (base.kg,shape,'flat','centred')]
        first = original.solve(original.flat, 0., 0)
        last = n.endpoint(original, n.SHIFT)
        require(c.check(old, R, first, boxes) == prior['start'] and
                c.check(old, R, last, boxes) == prior['end'] and prior['start'] and prior['end'],
                'Lost original crossing')
        cases.append((shape, n.moved(original, n.SHIFT), old, R, plane, boxes))
    require(len(cases) == 9, 'Changed sample')
    return cases


def routes(base, old, R, eyes, via=True):
    # All segments expressed in the lower drawing frame relative to the joint.
    joint = np.array([0., *base.lower])
    high = 1000*(np.array(eyes)-joint)@R
    tips = 1000*(p.pitch.floor.frame.expand(p.read_tips())-joint)@R
    segments = []
    for j, (root, bend) in enumerate(old):
        knee = np.array([root[0], -65., -315.])
        rear = [(root,knee),(knee,bend)] if via else [(root,bend)]
        segments.extend(rear+[(bend, high[j]), (high[j], tips[j]), (high[j], tips[j+2])])
    return np.array(segments)


def centroid(segments, R):
    length = np.linalg.norm(segments[:,1]-segments[:,0], axis=1)
    mid = segments.mean(axis=1)
    com = np.average(mid, axis=0, weights=length)@R.T
    require(abs(com[0]) < 1e-6, 'Asymmetric frame')
    return float(length.sum()), com[1:]


def distribute(base, centre, other, frame=FRAME):
    # The old frame allowance and remaining room were at (280,0) above the joint.
    upper = base.upperMass-frame
    moments = base.upperMass*np.array(base.upper)-frame*np.array([.28,0.])
    moments[1] -= .001*other*(ROOM+FRAME-frame)
    lower = base.kg+30-upper
    delta = (np.array(base.lower)+.001*centre)*frame/lower
    def translate(v):
        return tuple(map(float, np.array(v)-delta))
    m = replace(base, upperMass=upper, upper=tuple(map(float, moments/upper)),
                lower=translate(base.lower), eye=translate(base.eye),
                tips=tuple(map(translate,base.tips)))
    require(abs(m.upperMass+lower-base.kg-30) < 1e-8 and
            m.upperMass*m.gravity*np.linalg.norm(m.upper) < m.spring, 'Mass or spring mismatch')
    return m, np.array([0., *delta])


def shifted_eyes(eyes):
    return np.array(eyes)-[0.,0.,.001*n.SHIFT]


def observe(base, m, delta, R, segments, ends, q, i):
    world = R.T@c.basis(q['lower'])
    upper = c.basis(q['upper'])@world.T
    centre = np.array([0., q['y'], q['z']])
    joint = centre+np.array([0.,*m.lower])@c.basis(q['lower'])
    require(np.linalg.norm(joint-centre-(np.array([0.,*base.lower])-delta)@c.basis(q['lower'])) < 1e-9,
            'Shifted joint')
    anchors = (ends-joint)@world.T*1000
    normal = world[:,2]
    wall = 1000*(m.wall-joint[2])
    tips = segments[[3,8,4,9],1]
    penetration = tips@normal-wall
    require(np.max(abs(np.maximum(penetration[::2],0)*m.stiffness*.001-q['rows'])) < 1e-7,
            'Wrong wall contacts')
    contacts = tips-penetration[:,None]*normal
    projected = segments.copy()
    projected[[3,8,4,9],1] = contacts
    _, point = centroid(projected, R)
    return dict(t=i,upper=upper.tolist(),up=world[:,1].tolist(),floor=1000*joint[1],
                normal=normal.tolist(),wall=wall,anchors=anchors.tolist(),
                contacts=contacts.tolist()), point


def screen(shape, segments, boxes, frames):
    payload = dict(shape=shape, segments=segments.tolist(), frames=frames,
                   boxes=[(k,v.tolist(),mm.tolist()) for k,v,mm in boxes])
    return json.loads(subprocess.check_output(['node', JS], cwd=b.ROOT, timeout=120, text=True,
                      input=json.dumps(payload, allow_nan=False)))


def sensitivity(base, centre, frame, plane):
    # Hold 30 kg fixed, charging added frame mass to the unassigned portion.
    room = FRAME+ROOM-frame
    require(0 < room <= ROOM+1e-8, 'Frame consumed allowance')
    def margin(offset):
        model, _ = distribute(base, centre, offset, frame)
        return n.start(model)
    limit = None
    if margin(plane) < 0:
        limit = brentq(margin, -plane, plane)
    m, _ = distribute(base, centre, 0, frame)
    return dict(frameKg=frame, roomKg=room, heelMm=margin(0), rearHeelMm=margin(plane),
                limitMm=limit, fullShare=b.share(n.endpoint(m, 0.)))


def run_case(case, inputs, ends, feet):
    shape, base, old, R, plane, boxes = case
    scene, state, eyes = inputs
    segments = routes(base, old, R, eyes)
    originalLength, _ = centroid(routes(base, old, R, eyes, False), R)
    length, centre = centroid(segments, R)
    require(length > originalLength and abs(eyes[0,2]-base.eye[1]) < 1e-9, 'Frame control')
    fixed = sensitivity(base, centre, FRAME, plane)
    scaled = sensitivity(base, centre, FRAME*length/originalLength, plane)
    preview = None
    if shape == 'short' and base.kg == 60:
        # Side projection relative to the upper segment at each flat start.
        def project(model, points):
            q = model.solve(model.flat, 0., 0)
            upper = points@R.T@c.basis(q['lower'])@c.basis(q['upper']).T
            return upper[:, [2,1]].tolist()
        revised = distribute(base, centre, 0)[0]
        preview = dict(old=project(base, old[0]), new=project(revised, segments[[0,0,1],[0,1,1]]),
                       boxes=[dict(index=k, centre=v[[2,1]].tolist(), size=mm[[2,1]].tolist())
                              for k,v,mm in boxes if k in (2,5,7)])
    scenarios = {}
    for name, offset in zip(n.NAMES, (0, plane, -plane), strict=True):
        m, delta = distribute(base, centre, offset)
        heel = n.start(m)
        end = n.endpoint(m, 0.)
        start = m.solve(m.flat, 0., 0)
        cfg = scene.i21.a5b
        body = replace(cfg.body, lower_com_to_joint_local_m=(0.,*m.lower),
                       joint_to_upper_com_local_m=(0.,*m.upper))
        require(abs(body.upper_mass_kg-m.upperMass) < 1e-9 and
                abs(body.total_mass_kg-m.kg-30) < 1e-9, 'Mass changed')
        kernel = replace(scene, i21=replace(scene.i21, a5b=replace(cfg, body=body)))
        tips = tuple(tuple(map(float, v)) for v in np.array(p.read_tips())-delta)
        ports = tuple(tuple(map(float, v)) for v in eyes-delta)
        frames, checks, records = [], [], []
        error = 0.
        # The original kernel reads wall coordinates separately from the body.
        with patch.object(p, 'read_tips', return_value=tips):
            for i in (range(p.STEPS+1) if heel > 0 else [p.STEPS]):
                f = i/p.STEPS
                q = m.balance(f, span=.08) if heel > 0 else end
                ref = base.solve(q['lower'], f, b.edge(q['lower'], base), upper=q['upper'])
                delta_world = delta@c.basis(q['lower'])
                diff = np.array([q['y']-ref['y'], q['z']-ref['z']])-delta_world[1:]
                error = max(error, float(np.linalg.norm(diff)))
                require(error < 1e-9, 'Recentring changed contact geometry')
                checks.append(p.validate(kernel, state, ports, feet, R, q, f))
                obs, alt = observe(base, m, delta, R, segments, ends, q, i)
                frames.append(obs)
                if heel > 0:
                    records.append(p.record(m, q, i))
                if i == 0:
                    projectedStart = alt
        require(abs(q['lower']-end['lower']) < 1e-8, 'Endpoint changed')
        if heel <= 0:
            _, projectedStart = observe(base, m, delta, R, segments, ends, start, 0)
        # Sensitivity only. Compare moments if the same allowance followed
        # the wall projections rather than the lower-local contact tips.
        def moment(point, a):
            return FRAME*m.gravity*.001*p.pitch.turn(point-centre, a)[1]
        result = screen(shape, segments, boxes, frames)
        scenarios[name] = dict(heelMm=heel, fullShare=b.share(end),
            trace=p.summarize(records) if records else None, observations=len(frames),
            geometry=result, maxTranslationErrorM=error, linear=max(v[0] for v in checks),
            angular=max(v[1] for v in checks), projectionNm=[moment(projectedStart,m.flat),
                                                           moment(alt,end['lower'])])
        print(base.kg,shape,name,round(heel,3),result[1]['fixed']['counts'],flush=True)
    return dict(kg=base.kg, shape=shape, preview=preview, originalLengthMm=originalLength, lengthMm=length,
                frameCentreMm=centre.tolist(), fixed=fixed, scaled=scaled, scenarios=scenarios)


def summary(rows):
    byName = {}
    for name in n.NAMES:
        trials = [r['scenarios'][name] for r in rows]
        def passed(v):
            return v['trace'] is not None and all(not any(g[k]['counts'].values()) and
                g[k]['floorMm'] > -1e-6 for g in v['geometry'] for k in ('fixed','projected'))
        byName[name] = dict(paths=sum(t['trace'] is not None for t in trials),
                            clear=sum(passed(t) for t in trials), minHeelMm=min(t['heelMm'] for t in trials),
                            minArmMm=min(g[k]['armGapMm'] for t in trials for g in t['geometry']
                                         for k in ('fixed','projected')))
    return byName


def report():
    pin = sources()
    cases = prepare()
    shapes = p.pitch.floor.shapes()
    original = p.prior.hold.reference()[:3]
    ends = np.array(p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'])
    rows = []
    with p.h.run.replay.inputs() as dirs:
        for kg in (60,90,120):
            cfg = p.h.config(dirs['reference'], kg, .001)
            cfg = dict(cfg, equipment=dict(cfg['equipment'], lower_fraction=(7.01+FRAME)/30))
            dyn, state, eyes, _ = p.h.run.inputs.adapt(*original, cfg)
            scene = replace(dyn.i22b, wall_stiffness_n_per_m=
                            dyn.i22b.wall_stiffness_n_per_m*p.base.PLAN['ratio'])
            for case in cases:
                shape, base = case[:2]
                if kg == base.kg:
                    np.testing.assert_allclose(ends[0,1:],base.anchor,rtol=0,atol=1e-10)
                    feet = np.array(shapes[shape]['dense'])/1000
                    rows.append(run_case(case,(scene,state,shifted_eyes(eyes)),ends,feet))
    require(pin == sources(), 'Changed inputs')
    trials = [v for r in rows for v in r['scenarios'].values()]
    return dict(sources=pin, rows=rows, summary=summary(rows), controls=2*len(rows),
                checks=sum(v['observations'] for v in trials),
                maxError={k:max(v[k] for v in trials) for k in ('linear','angular','maxTranslationErrorM')},
                loadedMotion=None, fitVerified=None, measuredMass=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(result['summary'], result['checks'], result['maxError'])
