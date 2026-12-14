"""Unoccupied virtual startup and static pitch screen for the rear path."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import raised_cases as r

ROOT, V = r.ROOT, r.geo.V
OUTPUT = 'project/rear-start.json'
READ = lambda path: json.loads((ROOT/path).read_bytes())
DIGEST = r.geo.study.DIGEST
SIDES = ('left','right')
GRID = [(0,0,1), (100,0,1), (300,0,1), (0,300,1), (300,300,1), (300,300,.5)]


def sources():
    hashes = {}
    for file in ['project/waist-route.json','project/raised-response.json']:
        for key, digest in READ(file)['sources'].items():
            if sha256((ROOT/key).read_bytes()).hexdigest() != digest:
                raise ValueError('Changed source '+key)
            hashes[key] = digest
        hashes[file] = sha256((ROOT/file).read_bytes()).hexdigest()
    for key in ['scripts/rear_start.py', 'scripts/body_balance.py', 'scripts/contact_span.py',
                'simulation/scenarios/integration_i2_supported_transition_3d.json',
                'simulation/src/odm_sim/anchor_a5b_continuous_capture_3d.py',
                'simulation/src/odm_sim/stage09b3_changed_geometry_motion_3d.py',
                'simulation/src/odm_sim/integration_i2_supported_transition_3d.py']:
        hashes[key] = sha256((ROOT/key).read_bytes()).hexdigest()
    return hashes


def reference(folder, kg):
    raw = READ(folder/f'{kg}-0-250.json')['raw']
    row, = [x for x in READ('project/roll-response.json')['rows']
            if (x['kg'],x['sign'],x['dt']) == (kg,0,.00025)]
    for field, key in [('frames','frames_hash'),('inputs','input_hash'),('initialization','initialization_hash')]:
        if DIGEST(raw[field]) != row[key]:
            raise ValueError('Changed reference '+field)
    return raw['frames'][0], row


def move(cfg, f, rise, rear, step):
    changed = deepcopy(cfg)
    q = V.quat_normalize(f['body_state_26'][3:7])
    for side, unit in zip(SIDES,r.geo.arrays([f])[-1],strict=True):
        key = side+'_eye_lower_local_m'
        line = f['lines'][side]
        ray = V.sub(line['anchor_m'],line['eye_m'])
        delta = V.add(V.scale(ray,.001*rise/ray[1]), (0.,0.,-.001*rear))
        # Scale after rotation to preserve the archived 100 mm control bit for bit.
        offset = V.add(V.scale(tuple(map(float,unit)),.001*rise),
                       V.rotate(V.quat_conjugate(q),(0.,0.,-.001*rear)))
        local = V.add(cfg['geometry'][key],offset)
        reconstructed = V.add(f['body_state_26'][:3],V.rotate(q,local))
        if math.dist(reconstructed,V.add(line['eye_m'],delta)) > 1e-10:
            raise ValueError('Different reference pose')
        changed['geometry'][key] = list(local)
    changed['initialization']['settle_dt_s'] = step*.001
    return changed


def static(f, height, weight, rise, rear, ends):
    """Balanced vertical force on symmetric rays. A wall push at h supplies -h*N."""
    p, anchors, travel = r.geo.arrays([f])[:3]
    eyes = p[0]+.001*rise*travel[0]-[0,0,.001*rear]
    ray = np.asarray(ends)-eyes
    forces = .5*weight*ray/ray[:,1:2]
    total = forces.sum(axis=0)
    moment = np.cross(eyes-f['com_m'],forces).sum(axis=0)
    np.testing.assert_allclose([total[0],total[1],*moment[1:]],[0,weight,0,0],atol=1e-7,rtol=0)
    n = float(total[2])
    if n <= 0:
        raise ValueError('Wall cannot supply tension')
    need = float(moment[0])/n
    return dict(rearMm=rear, riseMm=rise, needM=need, normalN=n, pitchNm=float(moment[0]),
                excessNm=max(0., abs(float(moment[0]))-height*n))


def bound(f, height, weight, kg, ends):
    """Greatest depth allowed by the upper pitch limit in the frozen pose."""
    p, anchors, travel = r.geo.arrays([f])[:3]
    a = np.asarray(ends)-f['com_m']
    eyes = p[0]+.3*travel[0]-f['com_m']
    if min(a[:,1]) <= height or min(a[:,1]-eyes[:,1]) <= 0 or min(a[:,2]-eyes[:,2]) <= 0:
        raise ValueError('Expected upward rays toward the wall')
    limit = eyes[:,2]-(eyes[:,1]-height)*a[:,2]/(a[:,1]-height)
    if abs(limit[0]-limit[1])>1e-9 or min(limit)<=0:
        raise ValueError('Asymmetric or invalid pitch limit')
    mm = float(1000*limit.mean())
    if abs(static(f,height,weight,300,mm,ends)['needM']-height)>1e-9:
        raise ValueError('Check pitch root')
    rear = READ('project/waist-route.json')['rear'][str(kg)]
    if [v['rearDepth'] for v in rear['rows'][1:]] != [0,100,200,300]:
        raise ValueError('Different rear routes')
    cases = [dict(**static(f,height,weight,300,v['rearDepth'],ends),hits=v['anyModel'])
             for v in rear['rows'][1:]]
    return dict(heightM=height,limitMm=mm,ends=ends,
                endOffsetMm=(1000*np.linalg.norm(anchors[0]-ends,axis=1)).tolist(),scenes=rear['scenes'],cases=cases)


def run(payload):
    job, f, ref, (rise,rear,step) = payload
    kg = ref['kg']
    prepare = r.screen.inputs.prepare
    detail = {}
    def adjust(cfg):
        if DIGEST(cfg) != ref['input_hash'] or cfg['equipment'] != dict(mass_kg=40,lower_fraction=.4):
            raise ValueError('Changed control')
        return move(cfg,f,rise,rear,step)
    def measure(*args):
        d, x, eyes, init = prepare(*args)
        base = d.i22b
        settle = init['settling']
        samples = settle['samples']
        audit = init['initial_audit']
        weight = (kg+40)*base.i21.a5b.gravity_m_per_s2
        height = base.wall_half_height_m
        if len(samples)!=201 or settle['duration_s']!=4 or settle['time_step_s']!=.001*step:
            raise ValueError('Different settling history')
        normals = [v['wall_normal_n'] for v in samples]
        # The logged display point is a centre. The dynamics use a distinct line endpoint.
        ends = [r.screen.inputs.p.yoke.a5b._tether_attachment(base.i21.a5b,x.projectiles[k])[0]
                for k in SIDES]
        if any(math.dist(x.projectiles[k].p,f['lines'][k]['anchor_m'])>1e-10 for k in SIDES):
            raise ValueError('Different fixed centres')
        detail.update(ends=ends,riseMm=rise,rearMm=rear,settleMs=step,heightM=height,weightN=weight,
                      static=static(f,height,weight,rise,rear,ends),
                      speed=settle['final_com_speed_m_per_s'],
                      spin=settle['final_maximum_segment_angular_speed_rad_per_s'],
                      accel=audit['maximum_initial_segment_linear_acceleration_m_per_s2'],
                      angularAccel=audit['maximum_initial_segment_angular_acceleration_rad_per_s2'],
                      minNormalN=min(normals),zeroSamples=normals.count(0.),sampleCount=len(normals),
                      history=[dict(s=v['elapsed_settle_s'],normalN=v['wall_normal_n'],
                                    spin=v['maximum_segment_angular_speed_rad_per_s']) for v in samples[::10]])
        return d, x, eyes, init
    with patch.object(r,'adjust',adjust), patch.object(r.screen.inputs,'prepare',measure):
        start = r.preflight(job)
    if (rise,rear)==(0,0) and (start['initialHash']!=ref['initialization_hash'] or
                              start['startHash']!=DIGEST(f)):
        raise ValueError('Failed original reproduction')
    if (rise,rear)==(100,0):
        old, = [a for a in READ('project/raised-response.json')['starts']
                if (a['kg'],a['dt'])==(kg,start['dt'])]
        if json.loads(json.dumps(start)) != old:
            raise ValueError('Failed raised reproduction')
    print(kg,rise,rear,step,start['ready'],detail['static'],detail['zeroSamples'],flush=True)
    return dict(**start,**detail)


def report(folder):
    identity = sources()
    _, grid, _ = r.runs.inputs()
    jobs = []
    for kg in (60,120):
        f, ref = reference(folder,kg)
        job, = [t for t in grid if t[1][1][:3]==(kg,0,.00025)]
        jobs.extend((job,f,ref,case) for case in GRID)
    with ProcessPoolExecutor(max_workers=10) as pool:
        rows = list(pool.map(run,jobs))
    limits = {}
    for kg in (60,120):
        f,_ = reference(folder,kg)
        height, = {x['heightM'] for x in rows if x['kg']==kg}
        weight, = {x['weightN'] for x in rows if x['kg']==kg}
        ends, = {tuple(x['ends']) for x in rows if x['kg']==kg}
        limits[str(kg)] = bound(f,height,weight,kg,ends)
        control, = [x for x in rows if x['kg']==kg and x['riseMm']==x['rearMm']==0]
        if abs(control['static']['normalN']-sum(control['loads']))>1e-3:
            raise ValueError('Static balance does not reproduce the original wall force')
    if identity!=sources():
        raise ValueError('Sources changed')
    return dict(sources=identity,limits=limits,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report(args.original)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(data,fp,indent=2,allow_nan=False)
        fp.write('\n')
