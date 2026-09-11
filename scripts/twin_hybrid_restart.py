"""Strict complete four-port twin restart, with physical and event validation."""
import json,hashlib
from dataclasses import asdict
from pathlib import Path
import numpy as np
from scripts import twin_hybrid as h,two_drive_circuit as d,variational_restart as common

ROOT=Path(__file__).resolve().parents[1]


def sources():
    paths=list((ROOT/'experiments').glob('*.py'))+list((ROOT/'simulation/src/odm_sim').rglob('*.py'))
    for pattern in ('twin*.py','two_drive*.py','reduced_coulomb.py','variational*.py','cable_bending.py','cable_self_contact.py','arrow_mass_solve.py','sparse_winding_mass.py'):paths+=list((ROOT/'scripts').glob(pattern))
    paths.append(ROOT/'work/r11_self_contact.py');return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths))}


def schedule(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=10000:raise ValueError('Bounded complete twin command schedule')
    previous=-1.
    for row in rows:
        if not isinstance(row,dict) or set(row)!=set(('time','requests','clutch_capacities','brake_capacities','isolated')):raise ValueError('Exact twin command fields')
        if type(row['time']) not in (int,float) or not np.isfinite(row['time']) or row['time']<0 or row['time']<=previous or type(row['isolated']) is not bool:raise ValueError('Ordered typed command clock and isolation')
        for key in ('requests','clutch_capacities','brake_capacities'):
            values=row[key]
            if not isinstance(values,list) or len(values)!=2 or any(type(v) not in (int,float) or not np.isfinite(v) for v in values) or (key!='requests' and min(values)<0):raise ValueError('Two finite typed commands')
        previous=row['time']
    if rows[0]['time']!=0:raise ValueError('Initial twin command at zero')
    return rows


def pack(m,s,commands,dt,energy_reference):
    payload=dict(schema='twin-hybrid-v1',model=asdict(m),state=asdict(s),schedule=commands,dt=dt,energy_reference=energy_reference,sources=sources(),runtime=common.runtime());packet=dict(payload=payload,sha256=common.digest(payload));unpack(m,common.canonical(packet));return packet


def unpack(m,encoded):
    if not isinstance(encoded,str) or len(encoded)>2000000:raise ValueError('Bounded JSON restart')
    doc=json.loads(encoded,object_pairs_hook=common.unique)
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or common.digest(doc['payload'])!=doc['sha256']:raise ValueError('Complete integrity envelope')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','model','state','schedule','dt','energy_reference','sources','runtime'} or p['schema']!='twin-hybrid-v1':raise ValueError('Exact restart schema')
    if common.canonical(p['model'])!=common.canonical(asdict(m)) or p['sources']!=sources() or p['runtime']!=common.runtime():raise ValueError('Exact model/source/runtime required')
    schedule(p['schedule'])
    if type(p['dt']) not in (int,float) or not np.isfinite(p['dt']) or not 0<p['dt']<=min(x.transfer.dt for x in m.drives):raise ValueError('Bounded timestep')
    if type(p['energy_reference']) not in (int,float) or not np.isfinite(p['energy_reference']):raise ValueError('Finite original energy reference')
    raw=p['state']
    if not isinstance(raw,dict) or set(raw)!={'drive','modes','projection_work','events'}:raise ValueError('Complete twin hybrid state')
    state=common.restore(d.initial(m),raw['drive']);d.validate(m,state)
    def modes(value):
        if not isinstance(value,list) or len(value)!=4 or any(type(v) is not int or v not in (-1,0,1,2) for v in value):raise ValueError('Four typed port modes')
        return tuple(value)
    selected=None if raw['modes'] is None else modes(raw['modes'])
    if selected is not None:
        expected=tuple('both' if a==b==0 else 'clutch' if a==0 else 'brake' if b==0 else 'free' for a,b in (selected[:2],selected[2:]))
        if state.modes!=expected:raise ValueError('Hybrid and holonomic modes disagree')
        g=h.incidence(m.mechanical,np.asarray(state.q));zero=[i for i,v in enumerate(selected) if v==0]
        if zero and np.max(abs(g[:,zero].T@state.v))>1e-10:raise ValueError('Unsynchronized static ports')
    if type(raw['projection_work']) not in (int,float) or not np.isfinite(raw['projection_work']):raise ValueError('Finite numerical work')
    if not isinstance(raw['events'],list):raise ValueError('Complete events')
    events=[];previous=-1.
    for event in raw['events']:
        if not isinstance(event,dict):raise ValueError('Typed event')
        reason=event.get('reason');keys={'time','bracket_end','reason','before','after'}|({'bracket_start'} if reason in ('capacity','zero_slip') else set())
        if reason not in ('capacity','zero_slip','interval_reselection') or set(event)!=keys:raise ValueError('Exact event fields')
        if any(type(event[k]) not in (int,float) or not np.isfinite(event[k]) for k in keys&{'time','bracket_start','bracket_end'}):raise ValueError('Finite event clocks')
        if not previous<=event['time']<=state.time or not 0<=event.get('bracket_start',event['time'])<=event['time']<=event['bracket_end']<=state.time+1e-9:raise ValueError('Bounded ordered event clocks')
        before,after=modes(event['before']),modes(event['after'])
        if events and before!=events[-1]['after']:raise ValueError('Continuous mode history')
        events.append({**event,'before':before,'after':after});previous=event['time']
    if events and events[-1]['after']!=selected:raise ValueError('Final event modes disagree')
    return h.State(state,selected,raw['projection_work'],tuple(events)),p['schedule'],p['dt'],p['energy_reference']
