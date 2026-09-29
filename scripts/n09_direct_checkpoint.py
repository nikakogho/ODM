"""Source-bound complete-state continuation for the declared direct-route fixture."""
from dataclasses import asdict,replace
from pathlib import Path
import hashlib,json,math
from scripts import n04_model as a,artifact_json,n09_routed_checkpoint as legacy
from work import n09_direct_probe as probe


def sources():
    paths=[Path(__file__).resolve(),Path(legacy.__file__).resolve()]
    return {**probe.sources(),**{p.relative_to(a.restart.ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def pack(config,m,env,state,fixed,base,phase='supported-hold',controller=None):
    payload=artifact_json.normalize(dict(schema='n09-direct-checkpoint-v1',config=config,model=asdict(m),environment=asdict(env),
        state=asdict(state),fixed=list(fixed),energy_reference_J=base,phase=phase,controller=controller,sources=sources(),runtime=a.restart.runtime()))
    encoded=a.restart.canonical(dict(payload=payload,sha256=a.restart.digest(payload)))
    unpack(encoded)
    return encoded


def from_initial_receipt(receipt):
    """Import a source-identical complete equilibrium, never a failed prefix."""
    from scripts import n09_direct_initial as initial
    if receipt.get('completed') is not True or receipt.get('sources_unchanged') is not True or receipt['sources']!=initial.sources():raise ValueError('Complete unchanged direct equilibrium required')
    m,e,s,_=a.build(receipt['input'])
    if artifact_json.normalize(asdict(m))!=receipt['model']:raise ValueError('Initial model/config mismatch')
    receiver=a.e.Spring(a.e.Point('world',(0.,0.,0.)),a.e.Point('hook'),0.,100000.,100.)
    e=replace(e,base=replace(e.base,springs=(*e.base.springs,receiver)))
    e=a.restart.restore(legacy.native_template(e),receipt['environment'])
    s=a.restart.restore(legacy.native_template(replace(s,modes=(0,0))),receipt['state'])
    if s.drive.time!=0.:raise ValueError('Fresh initial clock required')
    return pack(receipt['input'],m,e,s,tuple(receipt['fixed']),a.energy(m,e,s))


def unpack(encoded):
    obj=json.loads(encoded,object_pairs_hook=a.restart.unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('Finite JSON required')))
    if set(obj)!={'payload','sha256'} or obj['sha256']!=a.restart.digest(obj['payload']):raise ValueError('Direct checkpoint integrity')
    p=obj['payload']
    if set(p)!={'schema','config','model','environment','state','fixed','energy_reference_J','phase','controller','sources','runtime'} or p['schema']!='n09-direct-checkpoint-v1':raise ValueError('Exact direct checkpoint schema')
    if p['sources']!=sources() or p['runtime']!=a.restart.runtime():raise ValueError('Direct checkpoint source/runtime changed')
    if not {'single_layer','traverse','rolling_guide','guide_rotor'}.issubset(p['config']):raise ValueError('Actual direct-route configuration required')
    m,env,template,report=a.build(p['config'],p['model']['numerical_backend']);mm=m.mechanical
    if artifact_json.normalize(asdict(m))!=p['model']:raise ValueError('Direct model/config disagreement')
    if len(p['environment']['base']['springs'])!=len(env.base.springs)+1:raise ValueError('Exactly one finite receiver required')
    receiver=a.e.Spring(a.e.Point('world',(0.,0.,0.)),a.e.Point('hook'),0.,100000.,100.)
    env=replace(env,base=replace(env.base,springs=(*env.base.springs,receiver),dissipation=replace(env.base.dissipation,strain_viscosity=20.)))
    restored=a.restart.restore(legacy.native_template(env),p['environment']);receiver=replace(receiver,a=a.e.Point('world',restored.base.springs[-1].a.position))
    expected=replace(env,base=replace(env.base,springs=(*env.base.springs[:-1],receiver)))
    if restored!=expected:raise ValueError('Direct environment contract changed')
    env=restored;s=a.restart.restore(legacy.native_template(replace(template,modes=(0,0))),p['state']);a.d.validate(m,s.drive)
    fixed=(0,2,3,4,5,mm.size-8,mm.size-6,mm.size-5,mm.size-4,mm.size-3)
    if p['fixed']!=list(fixed):raise ValueError('Supported boundary changed')
    base=p['energy_reference_J']
    if type(base) not in (int,float) or not math.isfinite(base):raise ValueError('Finite original energy reference required')
    if p['phase']=='supported-hold':
        if p['controller'] is not None or not s.drive.isolated or s.modes!=(0,0):raise ValueError('Isolated both-held phase required')
    elif p['phase']=='direct-lifecycle':
        c=p['controller'];booleans={'released','preload_checked','isolated'}
        numeric={'feed_force_N','moving_mass_kg','initial_length_m','travel_m','position_gain_N_m','velocity_gain_N_s_m'}
        if not isinstance(c,dict) or set(c)!=booleans|numeric:raise ValueError('Complete lifecycle memory required')
        if any(type(c[k]) is not bool for k in booleans) or any(type(c[k]) not in (float,int) or not math.isfinite(c[k]) for k in numeric):raise ValueError('Typed finite control state required')
        if c['released'] and (not c['preload_checked'] or s.drive.time<1.-1e-10):raise ValueError('Impossible release history')
        if c['isolated'] and (not c['released'] or s.drive.time<5.6-1e-10):raise ValueError('Impossible isolation history')
        if c['isolated']!=s.drive.isolated:raise ValueError('Controller isolation differs from physical state')
    else:raise ValueError('Explicit supported-hold or direct-lifecycle phase required')
    return p['config'],m,env,s,fixed,base,p['phase'],p['controller'],report
