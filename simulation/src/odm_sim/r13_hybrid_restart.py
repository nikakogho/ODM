"""Source/configuration/runtime-bound restart of the hybrid traction reference."""
from dataclasses import asdict
import hashlib
import importlib.metadata
import json
from pathlib import Path
import numpy as np
import scipy
from . import r13_hybrid_traction as hybrid
from .stage12a2_energy_ports import finite, EnergyError

FILES=('r13_hybrid_restart.py','r13_hybrid_traction.py','r13_coulomb_traction.py','r13_coulomb_modes.py','r13_static_traction.py',
       'r13_sliding_traction.py','r13_storage_chain.py','r13_spatial_ale.py','r13_wound_geometry.py','r13_arc_material.py','r13_taut_quadrature.py','r13_hermite_span.py','r13_compiled_hermite.py','stage12a2_energy_ports.py')


def digest(value): return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def sources():
    root=Path(__file__).parent
    versions={}
    for name in ('numba','llvmlite'):
        try: versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: versions[name]=None
    return {'files':{name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in FILES},'numpy':np.__version__,'scipy':scipy.__version__,**versions}


def validate(model,state,configuration,contact_count=None):
    count=configuration.order+1 if contact_count is None else contact_count
    if type(count) is not int or not 1<=count<=16: raise EnergyError('invalid restart contact count')
    hybrid.contact.sliding.chain.validate(model,state.mechanical)
    for value in (state.friction_heat,state.projection_work,state.static_work): finite(value,'hybrid restart ledger')
    if state.friction_heat<-1e-12: raise EnergyError('invalid hybrid friction ledger')
    if state.modes is not None and (len(state.modes)!=count or any(type(x) is not int or x not in (-1,0,1,2) for x in state.modes)):
        raise EnergyError('invalid hybrid restart modes')
    previous=0.
    for event in state.events:
        if set(event)!=set(('time','bracket_end','reason','before','after')): raise EnergyError('unknown hybrid event fields')
        finite(event['time'],'hybrid event time',nonnegative=True); finite(event['bracket_end'],'hybrid event bound',nonnegative=True)
        if not previous<=event['time']<=event['bracket_end'] or event['time']>state.mechanical.time or event['bracket_end']>state.mechanical.time+1e-12:
            raise EnergyError('inconsistent hybrid event clock')
        if event['reason'] not in ('zero_slip','capacity_or_normal_limit','interval_reselection'): raise EnergyError('unknown hybrid event kind')
        for field in ('before','after'):
            if len(event[field])!=count or any(type(x) is not int or x not in (-1,0,1,2) for x in event[field]): raise EnergyError('invalid hybrid event modes')
        previous=event['time']


def snapshot(model,state,configuration):
    validate(model,state,configuration)
    payload={'version':1,'configuration':digest({'model':asdict(model),'contact':asdict(configuration)}),'sources':sources(),'state':asdict(state)}
    return {**payload,'integrity':digest(payload)}


def restore(model,configuration,payload):
    if not isinstance(payload,dict) or set(payload)!=set(('version','configuration','sources','state','integrity')): raise EnergyError('invalid hybrid snapshot envelope')
    raw={k:v for k,v in payload.items() if k!='integrity'}
    try: integrity=digest(raw)
    except (TypeError,ValueError) as exc: raise EnergyError('invalid hybrid snapshot data') from exc
    if payload['integrity']!=integrity or payload['version']!=1: raise EnergyError('hybrid snapshot integrity/version mismatch')
    if payload['configuration']!=digest({'model':asdict(model),'contact':asdict(configuration)}) or payload['sources']!=sources():
        raise EnergyError('hybrid snapshot source/configuration/runtime mismatch')
    try:
        data=dict(payload['state']); body=dict(data.pop('mechanical')); body['q']=tuple(body['q']); body['v']=tuple(body['v'])
        mechanical=hybrid.contact.sliding.chain.State(**body)
        data['modes']=None if data['modes'] is None else tuple(data['modes'])
        data['events']=tuple({**event,'before':tuple(event['before']),'after':tuple(event['after'])} for event in data['events'])
        result=hybrid.State(mechanical=mechanical,**data); validate(model,result,configuration)
    except (TypeError,ValueError,KeyError) as exc: raise EnergyError('invalid hybrid snapshot state') from exc
    return result
