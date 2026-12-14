"""Check the sole elevations of the revised 30 kg ascents against one fixed ground plane."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import ascent_panels as panels, sole_return as sole

frame,ascent,read,ROOT,require = panels.frame,panels.ascent,panels.read,panels.ROOT,panels.require
hold = ascent.hold
OUTPUT = 'project/start-floor.json'
JS = 'scripts/leg_reach.js'


def sources():
    sources = panels.sources()
    require(read(panels.OUTPUT)['sources']==sources,'Changed replay')
    paths = [panels.OUTPUT,sole.JS,'scripts/sole_return.py',JS,'scripts/start_floor.py']
    return {**sources,**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}}


def shapes():
    feet = json.loads(subprocess.check_output(['node',sole.JS],cwd=ROOT))
    legs = json.loads(subprocess.check_output(['node',JS],cwd=ROOT))
    require(feet.keys()==legs.keys() and len(feet)==13,'Missing drawing')
    return {k:dict(**v,**legs[k]) for k,v in feet.items()}


def min_gap(points,up,elevation):
    # Every point of a triangle lies no lower than its lowest vertex.
    return sole.vertices(np.asarray(up),points)+np.asarray(elevation)


def extension(shape,up):
    # Minimum possible vertical contribution from two freely pivoting segments
    # is minus their combined lengths. Preserve each foot mesh and orientation.
    current = np.asarray(shape['vectors'])@up
    return current+np.asarray(shape['lengths'])


def assess(folder,r,cfg,feet):
    kg = r['kg']
    c = frame.project(folder,r,cfg)
    raw = read(folder/f'lower-{kg}-250.json')['raw']
    require(all(s['ground_normal_n']==0 for s in raw['samples']),'Unexpected floor response')
    ground = read(frame.g.SCENE)['ground_contact']['plane_y']['value']
    require(ground==0,'Different common floor')
    up = np.array([f['up'] for f in c['frames']])
    base = np.array([f['floor'] for f in c['frames']])+up@np.array(c['offset'])
    B = frame.g.fit.rotation(raw['frames'][0])
    initial = raw['frames'][0]
    hinge = np.array(cfg['body']['lower_com_to_joint_local_m'])
    joint = np.array(initial['lower_com_m'])+hinge@B
    np.testing.assert_allclose(base[0],1000*(joint[1]-ground),rtol=0,atol=1e-7)
    result = {}
    for name,shape in feet.items():
        y = min_gap(shape['dense'],up,base)
        other = min_gap(shape['viewer'],up,base)
        diff = np.max(abs(y-other))
        require(diff<1e-6 and np.max(abs(y[0]-y[1]))<1e-6,'Resolve mesh or asymmetry')
        # Direct world projection is independent of the waist-to-joint offset.
        world = frame.registration(kg)[0].T@B
        direct = np.array(shape['dense'])@world+1000*joint
        np.testing.assert_allclose(direct[:,:,1].min(1),y[:,0],rtol=0,atol=1e-7)
        ext = extension(shape,up[0])
        minimum = y[:,0]-ext
        poses = [y[:,0]+np.array(v)@up[0] for v in shape['offsets'].values()]
        require(len(poses)==16 and np.min(poses-minimum)>-1e-6,'Leg bound failed')
        result[name] = dict(startMm=y[:,0].tolist(),lowestMm=float(y.min()),
                            extraMm=ext.tolist(),straightGapMm=minimum.tolist(),
                            closestPoseMm=float(np.min(poses)),meshDiffMm=float(diff))
    return dict(kg=kg,count=len(up),jointHeightMm=float(base[0]),up=up[0].tolist(),profiles=result)


def report(folder):
    identity = sources()
    feet = shapes()
    cases = []
    with frame.replay.inputs() as dirs:
        for pair in sorted(read(ascent.OUTPUT)['pairs'],key=lambda p:p['kg']):
            r, = [v for v in pair['runs'] if v['dt']==.00025]
            cfg = hold.config(dirs['reference'],r['kg'],r['dt'])
            cases.append(assess(folder,r,cfg,feet))
    require([(r['kg'],r['count']) for r in cases]==[(r['kg'],r['count']) for r in read(panels.OUTPUT)['cases']],
            'Different ascent cases')
    profiles = [p for r in cases for p in r['profiles'].values()]
    y = np.array([p['startMm'] for p in profiles])
    require(sources()==identity,'Changed inputs')
    return dict(sources=identity,cases=cases,groundMm=0.,minMm=float(y.min()),maxMm=float(y.max()),
                minStraightGapMm=min(min(p['straightGapMm']) for p in profiles),
                minDuringLiftMm=min(p['lowestMm'] for p in profiles))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
