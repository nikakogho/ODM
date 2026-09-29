"""Strict continuation snapshot for the provisional supported routed assembly.

The snapshot owns full state, environment, external supports, energy reference
and controller memory. It is not an initializer and never resets stored heat.
Reconstruction checks the configured model; the finite receiver is retained
explicitly because it is not part of the bare N04 equipment configuration.
"""
import hashlib,json,math
from dataclasses import asdict,replace,fields,is_dataclass
from pathlib import Path
import numpy as np
from scripts import n04_model as a,artifact_json
from work.n09_route_development import retrieve_probe as probe


def sources():return {**probe.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def native_template(value):
    """Normalize template scalars, not incoming checkpoint types or values."""
    if isinstance(value,np.generic):return value.item()
    if is_dataclass(value):return type(value)(**{f.name:native_template(getattr(value,f.name)) for f in fields(value)})
    if isinstance(value,tuple):return tuple(native_template(x) for x in value)
    return value


def pack(config,m,env,state,fixed,control,base):
    payload=dict(schema='n09-routed-checkpoint-v1',config=config,model=asdict(m),environment=asdict(env),state=asdict(state),
        fixed=list(fixed),controller=control,energy_reference_J=base,sources=sources(),runtime=a.restart.runtime())
    payload=artifact_json.normalize(payload)
    encoded=a.restart.canonical(dict(payload=payload,sha256=a.restart.digest(payload)))
    unpack(encoded)
    return encoded


def from_completed_run(run):
    """Import only an unchanged complete development run, not a failed prefix."""
    for key in ('completed','energy_passed','sources_unchanged','campaign_sources_unchanged','development_passed'):
        if run.get(key) is not True:raise ValueError('Complete passing source-bound run required')
    if run['sources']!=probe.sources():raise ValueError('Run physical sources changed')
    for name,digest in run['campaign_sources'].items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:raise ValueError('Run campaign sources changed')
    # Derive sizes from the actual model, not a separately guessed state layout.
    m,_,_,_=a.build(run['input'],run['model']['numerical_backend']);n=m.mechanical.size
    fixed=(0,2,3,4,5,n-8,n-6,n-5,n-4,n-3)
    checked=any(e['event'] in ('preload_pass','preload_inhibit') for e in run['events'])
    control={**run['control'],'preload_checked':checked,'isolated':run['final_state']['drive']['isolated']}
    p=dict(schema='n09-routed-checkpoint-v1',config=run['input'],model=run['model'],environment=run['environment'],state=run['final_state'],
        fixed=list(fixed),controller=control,energy_reference_J=0.,sources=sources(),runtime=a.restart.runtime())
    encoded=a.restart.canonical(dict(payload=p,sha256=a.restart.digest(p)))
    c,m,e,s,fixed,control,_,_=unpack(encoded)
    start=a.restart.restore(native_template(s),run['initial_state']);base=a.energy(m,e,start)
    return pack(c,m,e,s,fixed,control,base)


def unpack(encoded):
    obj=json.loads(encoded,object_pairs_hook=a.restart.unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('Finite JSON required')))
    if set(obj)!={'payload','sha256'} or a.restart.digest(obj['payload'])!=obj['sha256']:raise ValueError('Routed checkpoint integrity')
    p=obj['payload']
    keys={'schema','config','model','environment','state','fixed','controller','energy_reference_J','sources','runtime'}
    if set(p)!=keys or p['schema']!='n09-routed-checkpoint-v1':raise ValueError('Exact routed checkpoint schema')
    if p['sources']!=sources() or p['runtime']!=a.restart.runtime():raise ValueError('Routed checkpoint source/runtime mismatch')
    m,env,template,report=a.build(p['config'],p['model']['numerical_backend'])
    if artifact_json.normalize(asdict(m))!=p['model']:raise ValueError('Routed checkpoint model/config mismatch')
    # The declared routed fixture adds exactly one passive finite receiver and
    # strain viscosity to the configured guide/strap environment.
    if len(p['environment']['base']['springs'])!=len(env.base.springs)+1:raise ValueError('Exact finite receiver ownership required')
    receiver=a.e.Spring(a.e.Point('world',(0.,0.,0.)),a.e.Point('hook'),0.,100000.,100.)
    env=replace(env,base=replace(env.base,springs=(*env.base.springs,receiver),dissipation=replace(env.base.dissipation,strain_viscosity=20.)))
    restored=a.restart.restore(native_template(env),p['environment'])
    receiver=replace(receiver,a=a.e.Point('world',restored.base.springs[-1].a.position))
    expected_env=replace(env,base=replace(env.base,springs=(*env.base.springs[:-1],receiver)))
    if restored!=expected_env:raise ValueError('Environment differs from the declared routed fixture')
    env=restored
    if env.mechanical!=m.mechanical:raise ValueError('Shared environment/model ownership required')
    s=a.restart.restore(native_template(replace(template,modes=(0,0))),p['state']);a.d.validate(m,s.drive)
    mm=m.mechanical;fixed=(0,2,3,4,5,mm.size-8,mm.size-6,mm.size-5,mm.size-4,mm.size-3)
    if p['fixed']!=list(fixed):raise ValueError('Explicit original support boundary required')
    c=p['controller'];expected={'feed_force_N','released','moving_mass_kg','initial_length_m','travel_m','position_gain_N_m','velocity_gain_N_s_m',
        'preload_checked','isolated'}
    if set(c)!=expected:raise ValueError('Complete explicit controller memory required')
    for name in ('released','preload_checked','isolated'):
        if type(c[name]) is not bool:raise ValueError('Boolean controller memory required')
    for name in expected-{'released','preload_checked','isolated'}:
        if type(c[name]) not in (int,float) or not math.isfinite(c[name]):raise ValueError('Finite controller parameter required')
    if c['released'] and (not c['preload_checked'] or s.drive.time<1.-1e-10):raise ValueError('Impossible release history')
    if c['isolated'] and (not c['released'] or s.drive.time<5.6-1e-10):raise ValueError('Impossible isolation history')
    if c['isolated']!=s.drive.isolated:raise ValueError('Physical and controller isolation disagree')
    base=p['energy_reference_J']
    if type(base) not in (int,float) or not math.isfinite(base):raise ValueError('Finite unchanged energy reference required')
    return p['config'],m,env,s,fixed,c,base,report
