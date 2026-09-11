"""Complete source-bound articulated hybrid state and command schedule."""
from dataclasses import asdict
import hashlib,json
from pathlib import Path
import numpy as np
from scripts import body_hybrid_join as h,body_drive_join as d,variational_restart as common

ROOT=Path(__file__).resolve().parents[1]


def sources():
    paths=list((ROOT/'experiments').glob('*.py'))+list((ROOT/'scripts').glob('body_*.py'))+[ROOT/'scripts/articulated_body.py',ROOT/'scripts/reduced_coulomb.py',ROOT/'scripts/variational_restart.py',ROOT/'scripts/variational_dissipation.py',ROOT/'scripts/cable_bending.py',ROOT/'scripts/cable_self_contact.py',ROOT/'scripts/spherical_strap_route.py',ROOT/'scripts/arrow_mass_solve.py',ROOT/'scripts/sparse_winding_mass.py',ROOT/'work/r11_self_contact.py']+list((ROOT/'simulation/src/odm_sim').rglob('*.py'))
    paths.extend((ROOT/'scripts/articulated_compiled.py',ROOT/'scripts/articulated_model_inputs.py'))
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths))}


def pack(m,s,schedule,dt,energy_reference):
    payload=dict(schema='articulated-hybrid-v1',model=asdict(m),state=asdict(s),schedule=schedule,dt=dt,energy_reference=energy_reference,sources=sources(),runtime=common.runtime())
    envelope=dict(payload=payload,sha256=common.digest(payload));unpack(m,common.canonical(envelope));return envelope


def unpack(m,encoded):
    doc=json.loads(encoded,object_pairs_hook=common.unique)
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or common.digest(doc['payload'])!=doc['sha256']:raise ValueError('Complete integrity envelope required')
    p=doc['payload']
    if set(p)!={'schema','model','state','schedule','dt','energy_reference','sources','runtime'} or p['schema']!='articulated-hybrid-v1':raise ValueError('Exact versioned payload required')
    if common.canonical(p['model'])!=common.canonical(asdict(m)) or p['sources']!=sources() or p['runtime']!=common.runtime():raise ValueError('Matching model/source/runtime required')
    common.commands(p['schedule'])
    if type(p['dt']) not in (int,float) or not np.isfinite(p['dt']) or not 0<p['dt']<=m.electrical.transfer.dt:raise ValueError('Bounded finite timestep')
    if type(p['energy_reference']) not in (int,float) or not np.isfinite(p['energy_reference']):raise ValueError('Original finite energy reference required')
    raw=p['state']
    if not isinstance(raw,dict) or set(raw)!={'drive','modes','projection_work','events'}:raise ValueError('Complete hybrid state')
    drive=common.restore(d.initial(m),raw['drive']);d.validate(m,drive)
    selected=None if raw['modes'] is None else tuple(raw['modes'])
    if selected is not None and (len(selected)!=2 or any(type(x) is not int or x not in (-1,0,1,2) for x in selected)):raise ValueError('Two valid hybrid modes')
    if selected is not None:
        static=[i for i,x in enumerate(selected) if x==0];mode='both' if len(static)==2 else 'clutch' if static==[0] else 'brake' if static==[1] else 'free'
        if drive.mode!=mode:raise ValueError('Drive and hybrid modes disagree')
    work=raw['projection_work']
    if type(work) not in (int,float) or not np.isfinite(work):raise ValueError('Finite numerical projection ledger')
    if not isinstance(raw['events'],list):raise ValueError('Event collection required')
    events=[];previous=-1.
    for event in raw['events']:
        if not isinstance(event,dict):raise ValueError('Typed event required')
        reason=event.get('reason');expected={'time','bracket_end','reason','before','after'}|({'bracket_start'} if reason in ('capacity','zero_slip') else set())
        if reason not in ('interval_reselection','capacity','zero_slip') or set(event)!=expected:raise ValueError('Exact event fields')
        for k in ('time','bracket_end','bracket_start'):
            if k in event and (type(event[k]) not in (int,float) or not np.isfinite(event[k])):raise ValueError('Finite event times')
        if not previous<=event['time']<=drive.time or not 0<=event.get('bracket_start',event['time'])<=event['time']<=event['bracket_end']<=drive.time+1e-9:raise ValueError('Ordered bounded events')
        for key in ('before','after'):
            if not isinstance(event[key],list) or len(event[key])!=2 or any(type(x) is not int or x not in (-1,0,1,2) for x in event[key]):raise ValueError('Complete event modes')
        if events and tuple(event['before'])!=events[-1]['after']:raise ValueError('Continuous mode history')
        events.append({**event,'before':tuple(event['before']),'after':tuple(event['after'])});previous=event['time']
    if events and events[-1]['after']!=selected:raise ValueError('Final mode history disagrees')
    return h.State(drive,selected,work,tuple(events)),p['schedule'],p['dt'],p['energy_reference']
