"""Mass properties of two virtual upper-body cargo volumes in the standing frame."""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

import numpy as np

from scripts import segment_depth as depth

jobs = depth.jobs
b = jobs.primary.b
screen = b.nominal.screen
inputs = screen.inputs
V = b.nominal.V
ROOT = jobs.ROOT
REFERENCE = 'simulation/scenarios/e02_supported_reference.json'
GAP_MM = 11


def read(name):
    return json.loads((ROOT/name).read_bytes())


def hashes():
    files = ['scripts/spatial_body.py','scripts/spatial_body.js','project/segment-depth.json',
             'project/segment-results.json','project/rig-profiles.json','desk/rig-model.js',
             'scripts/contact_rows.py','scripts/span_motion.py',REFERENCE]
    for module in [V,inputs.p,inputs.p.yoke,screen,screen.model,b.nominal.rows.transition]:
        files.append(Path(module.__file__).relative_to(ROOT).as_posix())
    return {**depth.hashes(),**jobs.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def profiles():
    rows = json.loads(subprocess.check_output(['node',str(ROOT/'scripts/spatial_body.js')]))
    previous = read('project/segment-depth.json')
    if previous['sources']!=depth.hashes() or len(rows)!=13:
        raise ValueError('Stale standing examples')
    for row,old in zip(rows,previous['profiles'],strict=True):
        if row['id']!=old['id'] or any(abs(row[k][2]+old[k])>1e-8 for k in ('waist','hip')):
            raise ValueError('Changed joint depth')
    return rows


def inertia(covariance):
    return np.eye(3)*np.trace(covariance,axis1=-2,axis2=-1)[...,None,None]-covariance


def validate_tensor(matrix):
    if not np.isfinite(matrix).all() or not np.allclose(matrix,np.swapaxes(matrix,-2,-1),rtol=0,atol=1e-12):
        raise ValueError('Invalid inertia matrix')
    values = np.linalg.eigvalsh(matrix)
    if np.any(values[...,0]<=0) or np.any(values[...,2]>values[...,0]+values[...,1]+1e-10):
        raise ValueError('Impossible principal moments')


def combine(m1,c1,i1,m2,c2,i2):
    """Centres share one frame. Each inertia is about its own centre in those axes."""
    if min(m1,m2)<=0 or not np.isfinite(m1+m2):
        raise ValueError('Invalid mass')
    validate_tensor(i1)
    validate_tensor(i2)
    delta = np.asarray(c2)-np.asarray(c1)
    centre = c1+(m2/(m1+m2))*delta
    matrix = i1+i2+(m1*m2/(m1+m2))*inertia(delta[...,None]*delta[...,None,:])
    validate_tensor(matrix)
    return centre,matrix


def configuration(kg):
    gear = read('project/segment-inventory.json')['equipmentKg']
    cfg = screen.config_for(read(REFERENCE),'original',float(kg),gear)
    with jobs.allocation(jobs.fractions()['boxes']):
        return jobs.primary.configuration(cfg,gear)


def uniform(cfg,profile,origin):
    """Boxes-only boundary. Remaining equipment stays on the unchanged lower segment."""
    bd = cfg['body']
    wearer = cfg['person']['mass_kg']*(1-cfg['person']['lower_fraction'])
    mass = cfg['equipment']['mass_kg']*(1-cfg['equipment']['lower_fraction'])
    centre = np.asarray(bd['joint_to_upper_com_local_m'])
    unit = np.diag(np.square(bd['upper_radius_gyration_m']))
    if origin=='control':
        return combine(wearer,centre,wearer*unit,mass,centre,mass*unit)
    if origin not in ('waist','hip'):
        raise ValueError('Undeclared origin')
    dims = np.asarray(read('project/block-fit.json')['turned']['mm'])/1000
    midpoint = (np.asarray(profile[origin])-[0,0,GAP_MM])/1000
    spread = dims**2/12
    spread[0] += (profile['halfSpacingMm']/1000)**2
    return combine(wearer,centre,wearer*unit,mass,midpoint,mass*inertia(np.diag(spread)))


def as_rows(x):
    return tuple(tuple(float(v) for v in row) for row in x)


@contextmanager
def tensor_scope(tag,matrix):
    """Isolated worker only. Keep the original axes for rotations and constraints."""
    validate_tensor(matrix)
    if not np.allclose(tag,np.diag(matrix),atol=1e-12,rtol=0):
        raise ValueError('Stale inertia diagonal')
    calls = [0,0]
    def wrap(old,local,index):
        def world(q,diagonal):
            if diagonal is not tag:
                return old(q,diagonal)
            calls[index] += 1
            rotation = V.quat_matrix(q)
            return V.mat_mul(V.mat_mul(rotation,local),V.mat_transpose(rotation))
        return world
    direct = wrap(V.diagonal_world,as_rows(matrix),0)
    inverse = wrap(V.diagonal_world_inverse,as_rows(np.linalg.inv(matrix)),1)
    with patch.object(V,'diagonal_world',direct),patch.object(V,'diagonal_world_inverse',inverse):
        yield calls


def shifted(d,x,eyes,cfg,profile,origin):
    """Keep the starting joint and all lower-frame points fixed when the upper COM moves."""
    initial,state,base_eyes,_ = inputs.adapt(d,x,eyes,cfg)
    old = initial.i22b.i21.a5b.body
    k = V._kinematics(old,state.body_state_26)
    centre,matrix = uniform(cfg,profile,origin)
    delta = V.sub(tuple(centre.tolist()),old.joint_to_upper_com_local_m)
    change = V.scale(V.rotate(k['qu'],delta),old.upper_mass_kg/old.total_mass_kg)
    new = deepcopy(cfg)
    new['geometry']['initial_com_world_m'] = list(V.add(k['com'],change))
    new['body']['joint_to_upper_com_local_m'] = centre.tolist()
    new['body']['upper_radius_gyration_m'] = np.sqrt(np.diag(matrix)/old.upper_mass_kg).tolist()
    dynamic,start,fit,meta = inputs.adapt(d,x,eyes,new)
    layer = dynamic.i22b.i21
    body = layer.a5b.body
    mounts = {side+'_mount_point_upper_local_m':V.sub(getattr(layer,side+'_mount_point_upper_local_m'),delta)
              for side in ('left','right')}
    dynamic = replace(dynamic,i22b=replace(dynamic.i22b,i21=replace(layer,**mounts)))
    current = V._kinematics(body,start.body_state_26)
    def world(kin,point):
        return V.add(kin['pu'],V.rotate(kin['qu'],point))
    errors = [V.norm(V.sub(k[key],current[key])) for key in ('pl','pjl','pju')]
    errors += [V.norm(V.sub(world(k,getattr(layer,key)),world(current,val))) for key,val in mounts.items()]
    if base_eyes!=fit or k['ql']!=current['ql'] or k['qu']!=current['qu'] or max(errors)>1e-11:
        raise ValueError('Reference movement')
    meta.update(inertia_model='Combined uniform boxes, full upper tensor in original axes',
                upperTensor=matrix.tolist(),origin=origin,initialPointErrorM=max(errors),
                initialComMovementM=change,profile=profile['id'])
    meta['input_sha256'] = b.digest([new,meta])
    return (dynamic,start,fit,meta),matrix
