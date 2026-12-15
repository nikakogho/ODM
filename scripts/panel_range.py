"""Replay eight verified entry traces on the same 13 joined upper-panel targets."""
import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import entry_panels as entry
from scripts import panel_waist as waist

ROOT, require, read = waist.ROOT, waist.require, waist.read
climb, shapes = entry.motion.climb, entry.motion.shapes
study, ends = waist.study, waist.ends
OUTPUT = 'project/panel-range.json'
JOBS = [(kg,profile,dt) for dt in (.0005,.00025) for kg in (60,120) for profile in ('short','tall')]


def sources():
    require(waist.sources() == read(waist.OUTPUT)['sources'], 'Changed joined panels')
    paths = [waist.OUTPUT, 'scripts/panel_range.py', shapes.OUTPUT, entry.motion.OUTPUT,
             entry.lift.frame.g.a.OUTPUT, entry.lift.frame.g.fit.OUTPUT, climb.timed.path.OUTPUT,
             'scripts/frame_fit.py', 'scripts/continuous_climb.py', 'scripts/posture_path.py', study.JS]
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}


def capture(job):
    kg,profile,dt = job
    old, = (r for r in read(shapes.OUTPUT)['runs'] if (r['kg'],r['profile'],r['dt']) == job)
    require(old['gearKg']==30 and old['mu']==.3 and old['stop'] is None, 'Unexpected ascent')
    advance = climb.floor.advance
    samples = []
    tick = 0

    def observe(ctx, model, q, v, paid, speed, step, mu):
        nonlocal tick
        if tick % round(.025/dt) == 0:
            samples.append([round(tick*dt*1000),float(q[2]),float(q[3])])
        tick += 1
        return advance(ctx,model,q,v,paid,speed,step,mu)

    with patch.object(climb,'DURATION',3.), patch.object(climb.floor,'advance',observe):
        result = climb.run(job)
    require(result['stop'] is None and result['end']==3. and result['gearKg']==30,'Incomplete entry')
    for k in ('trace','events'):
        require(result[k]==[r for r in old[k] if r['s']<=3], 'Entry diverges from ascent')
    require([a[0] for a in samples]==list(range(0,3001,25))==
            [round(r['s']*1000) for r in result['trace']], 'Sample mismatch')
    if (kg,profile)==(120,'short'):
        control, = (r for r in read(entry.motion.OUTPUT)['runs'] if r['layout']=='prior' and r['dt']==dt)
        require(samples==control['angles'], 'Original angles changed')
    return dict(kg=kg,profile=profile,dt=dt,angles=samples,checked=len(result['trace']))


def project(run):
    # Recover the registration for this mass. Check the relative pitch
    # independently by removing the flat-foot offset from the lower angle.
    kg = run['kg']
    reg = entry.lift.frame.registration(kg)[0]
    flat, = (r['model']['flat'] for r in read(climb.timed.path.OUTPUT)['cases']
             if r['kg']==kg and r['profile']==run['profile'])

    def turn(angle):
        return entry.lift.frame.g.fit.rotation({'body_state_26':[0.,0.,0.,*entry.path.quaternion(angle)]})

    angles = np.array(run['angles'])
    np.testing.assert_allclose(reg,turn(flat),rtol=0,atol=1e-11)
    require(abs(angles[0,1]-flat)<1e-11, 'Initial foot not flat')
    frames = np.array([turn(u) @ (reg.T @ turn(l)).T for _,l,u in angles])
    pitch = angles[:,2]-(angles[:,1]-flat)
    np.testing.assert_allclose(frames,[turn(a) for a in pitch],rtol=0,atol=1e-11)
    np.testing.assert_allclose(np.linalg.det(frames),1.,rtol=0,atol=1e-12)
    return frames.tolist(), np.degrees(pitch)


def targets():
    data = ends.grids()
    edges = np.array(data['edges'])
    examples = {r['id']:r for r in data['drawings']}
    controls = {r['id']:r for r in read(ends.OUTPUT)['drawings']}

    def lengths(p):
        return np.linalg.norm(p[:,edges[:,0]]-p[:,edges[:,1]],axis=2).ravel()

    ref = lengths(np.array(examples['middle']['original']))
    return {key:{k:waist.rebuild(d,k,lengths,ref,controls[key][k])[1] for k in ends.KINDS}
            for key,d in examples.items()}, edges


def score(runs):
    # Build once from upright drawings. Neither wearer mass nor sole shape
    # selects a drawing or changes its target as the recorded pose evolves.
    fixed, edges = targets()
    frames = []
    for run in runs:
        sample, pitch = project(run)
        frames.append(sample)
        run.update(startDeg=float(pitch[0]),minDeg=float(min(pitch)),maxDeg=float(max(pitch)))
    payload = json.dumps(dict(runs=frames),allow_nan=False)
    with ThreadPoolExecutor(max_workers=5) as pool:
        batches = pool.map(lambda i: study.js(payload,str(i),'5'), range(5))
        raw = {r['id']:r for group in batches for r in group}
    require(len(raw)==13 and raw.keys()==fixed.keys(),'Missing drawing')
    previous = read(waist.OUTPUT)
    baseline = {r['id']:r for r in previous['drawings']}
    for i,run in enumerate(runs):
        index, = (j for j,c in enumerate(previous['cases']) if c['layout']=='prior' and c['dt']==run['dt'])
        rows = []
        for key,choices in fixed.items():
            standing = np.array(raw[key]['standing'])
            moving = raw[key]['moving'][i]
            row = dict(id=key)
            for kind,target in choices.items():
                values = study.score(target,standing,moving)
                control = baseline[key][kind]['runs'][index]['after']
                scenes = values.keys() if (run['kg'],run['profile'])==(120,'short') else ['upright']
                require(all(abs(values[k]-control[k])<1e-8 for k in scenes),'Changed joined control')
                peaks = waist.peak_edges(target,standing,moving,edges)
                row[kind] = dict(**values,along=peaks['movingAlong'],across=peaks['movingAcross'])
            change = row['separate']['moving']-row['uniform']['moving']
            row['change'] = change
            row['winner'] = 'tie' if abs(change)<=study.EPS else ('uniform' if change>0 else 'separate')
            rows.append(row)
        run['drawings'] = rows
        run['worst'] = {k:max(r[k]['moving'] for r in rows) for k in ends.KINDS}
    return [k for k in fixed if len({r['winner'] for run in runs for r in run['drawings'] if r['id']==k})>1]


def report():
    pin = sources()
    with ProcessPoolExecutor(max_workers=4) as pool:
        runs = list(pool.map(capture,JOBS,timeout=600))
    reversals = score(runs)
    require(pin==sources(),'Sources changed')
    return dict(sources=pin,runs=runs,changedWinners=reversals,gearKg=30,lowerGearKg=7.01,
                angleColumns=['ms','lowerRad','upperRad'],fitVerified=None,materialStrain=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = json.dumps(report(),separators=(',',':'),allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(data+'\n')
