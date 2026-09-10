"""Strict, source-bound JSON restart for the experimental material fixture.

Hashes detect accidental mismatch, not malicious authentication. Full numerical
inputs are required; no missing field falls back to a dataclass default.
"""
from dataclasses import asdict,fields
import hashlib
import json
from pathlib import Path
from . import controller
from .. import r14_closed_environment as world
from simulation.src.odm_sim import r08_geared_circuit as gear
from simulation.src.odm_sim.measurement_record import unique_object


def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()


def source_digest():
    root=Path(__file__).resolve().parents[2]
    paths=sorted((root/'work').rglob('*.py'))+sorted((root/'simulation/src/odm_sim').rglob('*.py'))
    if Path(__file__).resolve() not in paths or len(paths)<2:raise ValueError('Incomplete source inventory')
    return digest({str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})


def exact(cls,data,**nested):
    if not isinstance(data,dict) or set(data)!={f.name for f in fields(cls)}:raise ValueError('Complete exact '+cls.__name__+' fields required')
    values=dict(data);values.update(nested)
    return cls(**values)


def inputs(environment,model,controls,provenance):
    if not isinstance(provenance,str) or not provenance.strip():raise ValueError('Input provenance required')
    result=dict(environment=asdict(environment),model=asdict(model),controller=asdict(controls),provenance=provenance)
    models(result)
    return result


def models(data):
    if not isinstance(data,dict) or set(data)!={'environment','model','controller','provenance'}:raise ValueError('Exact input sections required')
    if not isinstance(data['provenance'],str) or not data['provenance'].strip():raise ValueError('Declared provenance required')
    d=world.drive;md=data['model']
    if not isinstance(md,dict):raise ValueError('Model required')
    mech=md.get('mechanical');ed=md.get('driver');contact=md.get('self_contact');air=md.get('air')
    if not isinstance(mech,dict) or not isinstance(ed,dict):raise ValueError('Mechanical and electrical parameters required')
    mechanical=exact(d.mechanical.Model,mech,gravity=tuple(mech.get('gravity',())))
    gd=ed.get('gear')
    if not isinstance(gd,dict):raise ValueError('Gear parameters required')
    g=exact(gear.Model,gd,circuit=exact(gear.Circuit,gd.get('circuit')))
    electrical=exact(d.electrical.Model,ed,gear=g,transfer=exact(d.electrical.t.Parameters,ed.get('transfer')))
    m=exact(d.Model,md,mechanical=mechanical,driver=electrical,
            self_contact=None if contact is None else exact(d.contact_join.contact.Model,contact),
            air=None if air is None else exact(d.air.Air,air,wind=tuple(air.get('wind',()))))
    return exact(world.Environment,data['environment']),m,exact(controller.Parameters,data['controller'])


def validate_world(e,m,s,c):
    world.drive.validate(m,s.drive);controller.validate(c,s.drive.time)
    if type(s.captured) is not bool or type(s.missed) is not bool or (s.captured and s.missed):raise ValueError('Invalid capture/miss latches')
    if s.captured:
        if s.capture_time is None or s.capture_point is None:raise ValueError('Capture metadata required')
        world.finite(s.capture_time,'capture time',nonnegative=True)
        if s.capture_time>s.drive.time or len(s.capture_point)!=3:raise ValueError('Invalid capture metadata')
        if any(v is not None and v<s.capture_time for v in vars(c).values()):raise ValueError('Control event precedes capture')
        for v in s.capture_point:world.finite(v,'capture point')
        if s.capture_point[0]!=e.receiver_x or sum(v*v for v in s.capture_point[1:])>e.receiver_aperture**2:raise ValueError('Capture point outside receiver')
    elif s.capture_time is not None or s.capture_point is not None or any(v is not None for v in vars(c).values()):raise ValueError('Uncaptured world has capture-dependent state')


def dumps(data,state,control_state):
    e,m,p=models(data);validate_world(e,m,state,control_state)
    payload=dict(inputs=data,world=asdict(state),controller=asdict(control_state))
    return json.dumps(dict(schema_version=1,source_sha256=source_digest(),payload_sha256=digest(payload),payload=payload),sort_keys=True,allow_nan=False).encode()


def loads(raw):
    if not isinstance(raw,bytes) or len(raw)>4*1024*1024:raise ValueError('Bounded JSON bytes required')
    def reject(value):raise ValueError('Nonfinite JSON number '+value)
    packet=json.loads(raw,object_pairs_hook=unique_object,parse_constant=reject)
    if not isinstance(packet,dict) or set(packet)!={'schema_version','source_sha256','payload_sha256','payload'} or type(packet['schema_version']) is not int or packet['schema_version']!=1:raise ValueError('Restart schema mismatch')
    if packet['source_sha256']!=source_digest():raise ValueError('Restart numerical source mismatch')
    payload=packet['payload']
    if digest(payload)!=packet['payload_sha256']:raise ValueError('Restart content mismatch')
    if not isinstance(payload,dict) or set(payload)!={'inputs','world','controller'}:raise ValueError('Complete runtime payload required')
    e,m,p=models(payload['inputs']);ws=payload['world'];ds=ws.get('drive') if isinstance(ws,dict) else None
    if not isinstance(ds,dict):raise ValueError('Full drive state required')
    drive=exact(world.drive.State,ds,mechanical=tuple(ds.get('mechanical',())),electrical=tuple(ds.get('electrical',())))
    s=exact(world.State,ws,drive=drive,capture_point=None if ws.get('capture_point') is None else tuple(ws['capture_point']))
    c=exact(controller.State,payload['controller']);validate_world(e,m,s,c)
    return payload['inputs'],e,m,p,s,c
