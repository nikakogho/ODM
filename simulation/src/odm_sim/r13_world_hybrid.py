"""Full hybrid material state in world coordinates with quaternion orientation.

Freeze one inertial basis for a macrostep, resolve ALL internal mode events in
that basis, then change coordinate representation only. Force callbacks are
pure stage evaluations, never persisted as hidden physical state.
"""
from dataclasses import replace, asdict
from pathlib import Path
import hashlib
import numpy as np
from . import r13_world_orientation as world
from . import r13_hybrid_restart as restart

hybrid=restart.hybrid
State=hybrid.State  # mechanical member is world.State here


def to_world(model,local, rotation, origin, frame_quaternion):
    q=np.array(local.q); v=np.array(local.v)
    relative=world.quaternion_from_vector(q[9:12])
    quat=world.body.quat_normalize(world.body.quat_mul(frame_quaternion,relative))
    _,j=world.chain.spatial.rotation(q[9:12])
    for k in (0,3,6):
        q[k:k+3]=origin+rotation@q[k:k+3]
        v[k:k+3]=rotation@v[k:k+3]
    v[9:12]=rotation@j@v[9:12]
    for index in world.chain.internal_node_indices(model):
        q[index:index+3]=origin+rotation@q[index:index+3]
        q[index+3:index+6]=rotation@q[index+3:index+6]
        v[index:index+3]=rotation@v[index:index+3]
        v[index+3:index+6]=rotation@v[index+3:index+6]
    return world.State(tuple(map(float,(*q[:9],*quat,*q[12:]))),tuple(map(float,v)),
                       local.time,local.work,local.constraint_work)


def step(model,state,dt,configuration=hybrid.contact.Contact(),force=None,event_tolerance=1e-10):
    lm,ls,r,origin=world.local_view(model,state.mechanical)
    quat=state.mechanical.q[9:13]
    def local_force(local):
        physical=to_world(model,local,r,origin,quat)
        value=force(physical) if callable(force) else force
        f=np.zeros(len(local.v)) if value is None else np.asarray(value,dtype=float).copy()
        if f.shape!=(len(local.v),) or not np.all(np.isfinite(f)):
            raise world.EnergyError('invalid world hybrid force')
        for k in (0,3,6): f[k:k+3]=r.T@f[k:k+3]
        for k in range(16+model.arc_degree,world.chain.coordinate_count(model),3): f[k:k+3]=r.T@f[k:k+3]
        _,j=world.chain.spatial.rotation(np.array(local.q[9:12])); f[9:12]=j.T@r.T@f[9:12]
        return f
    result=hybrid.step(lm,replace(state,mechanical=ls),dt,configuration,local_force,event_tolerance)
    return replace(result,mechanical=to_world(model,result.mechanical,r,origin,quat))


def sources():
    files=restart.sources()
    for name in ('r13_world_orientation.py','r13_world_hybrid.py','stage08a_multibody_3d.py'):
        files['files'][name]=hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
    return files


def validate(model,state,configuration):
    lm,ls,_,_=world.local_view(model,state.mechanical)
    restart.validate(lm,replace(state,mechanical=ls),configuration)


def snapshot(model,state,configuration):
    validate(model,state,configuration)
    payload={'version':'world-hybrid-1','configuration':restart.digest({'model':asdict(model),'contact':asdict(configuration)}),
             'sources':sources(),'state':asdict(state)}
    return {**payload,'integrity':restart.digest(payload)}


def restore(model,configuration,payload):
    if not isinstance(payload,dict) or set(payload)!=set(('version','configuration','sources','state','integrity')):
        raise world.EnergyError('invalid world hybrid snapshot envelope')
    raw={k:v for k,v in payload.items() if k!='integrity'}
    try: integrity=restart.digest(raw)
    except (ValueError,TypeError) as exc: raise world.EnergyError('invalid world hybrid snapshot data') from exc
    if payload['version']!='world-hybrid-1' or payload['integrity']!=integrity:
        raise world.EnergyError('world hybrid snapshot integrity/version mismatch')
    if payload['sources']!=sources() or payload['configuration']!=restart.digest({'model':asdict(model),'contact':asdict(configuration)}):
        raise world.EnergyError('world hybrid snapshot source/configuration/runtime mismatch')
    try:
        data=dict(payload['state']); mechanical=dict(data.pop('mechanical'))
        mechanical['q']=tuple(mechanical['q']); mechanical['v']=tuple(mechanical['v'])
        data['modes']=None if data['modes'] is None else tuple(data['modes'])
        data['events']=tuple({**e,'before':tuple(e['before']),'after':tuple(e['after'])} for e in data['events'])
        result=State(mechanical=world.State(**mechanical),**data); validate(model,result,configuration)
    except (TypeError,ValueError,KeyError) as exc: raise world.EnergyError('invalid world hybrid snapshot state') from exc
    return result
