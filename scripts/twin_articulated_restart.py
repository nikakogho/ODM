"""Complete articulated twin restart, composed with strict four-port validation."""
import json,hashlib
from dataclasses import asdict,replace
from pathlib import Path
from scripts import twin_articulated_hybrid as h,twin_hybrid_restart as cable,body_hybrid_restart as body

common=cable.common


def sources():
    path=Path(__file__)
    return {**cable.sources(),**body.sources(),path.relative_to(cable.ROOT).as_posix():hashlib.sha256(path.read_bytes()).hexdigest()}


def pack(m,s,commands,dt,energy_reference):
    payload=dict(schema='articulated-twin-hybrid-v1',model=asdict(m),state=asdict(s),schedule=commands,dt=dt,energy_reference=energy_reference,sources=sources(),runtime=common.runtime())
    envelope=dict(payload=payload,sha256=common.digest(payload));unpack(m,common.canonical(envelope));return envelope


def unpack(m,encoded):
    if not isinstance(encoded,str) or len(encoded)>3000000:raise ValueError('Bounded full articulated twin restart')
    doc=json.loads(encoded,object_pairs_hook=common.unique)
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or common.digest(doc['payload'])!=doc['sha256']:raise ValueError('Complete integrity envelope')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','model','state','schedule','dt','energy_reference','sources','runtime'} or p['schema']!='articulated-twin-hybrid-v1':raise ValueError('Exact articulated twin schema')
    if common.canonical(p['model'])!=common.canonical(asdict(m)) or p['sources']!=sources() or p['runtime']!=common.runtime():raise ValueError('Matching complete model/source/runtime')
    raw=p['state']
    if not isinstance(raw,dict) or set(raw)!={'drive','modes','projection_work','events'}:raise ValueError('Complete hybrid state')
    state=common.restore(h.drive.initial(m),raw['drive']);h.drive.validate(m,state)
    # Reuse exact mode, event, heat, clock and schedule validation for the cable
    # portion. The outer manifest/model were checked before this local envelope.
    cm=m.circuit_model();cs=h.drive.cable_state(m,state)
    local={**p,'schema':'twin-hybrid-v1','model':asdict(cm),'state':{**raw,'drive':asdict(cs)},'sources':cable.sources()}
    envelope=dict(payload=local,sha256=common.digest(local))
    verified,commands,dt,energy=cable.unpack(cm,common.canonical(envelope))
    return replace(verified,drive=state),commands,dt,energy
