"""Fail-closed, source-bound controller-boundary restart for powered motion.

Not a migration tool or brake-supervisor checkpoint. A digest detects accidental
corruption, not malicious authorship. Physical and policy provenance are separate.
"""
import hashlib
import json
import math
from pathlib import Path
from scripts import flux_continuation_contract as cp, body_motion_controller as controller

contract=cp.base.base.base.contract


def sources():
    paths=[Path(__file__),Path(controller.__file__),Path(__file__).with_name('body_retrieval_reference.py'),Path(__file__).with_name('motor_hold_reference.py'),Path(__file__).with_name('run_supported_flux_reference.py')]
    return {**cp.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def number(x):
    return type(x) in (int,float) and math.isfinite(x)


def pack(physical,policy,maximum):
    payload=dict(schema='powered-motion-session-v2',physical=physical,policy=policy,max_energy_error=float(maximum),sources=sources())
    doc=dict(payload=payload,sha256=contract.digest(payload))
    unpack(contract.canonical(doc))
    return doc


def unpack(text):
    if not isinstance(text,str) or len(text)>8388608:raise ValueError('Bounded motion session JSON')
    doc=json.loads(text,object_pairs_hook=contract.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Finite session JSON')))
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or doc['sha256']!=contract.digest(doc['payload']):raise ValueError('Motion session integrity')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','physical','policy','max_energy_error','sources'} or p['schema']!='powered-motion-session-v2' or p['sources']!=sources():raise ValueError('Exact motion schema and sources required')
    m,s,energy,commands,numerics,etol=cp.unpack(contract.canonical(p['physical']))
    q=p['policy'];maximum=p['max_energy_error']
    if not isinstance(q,dict) or set(q)!={'duration','dt','stop_at','parameters','gain','support','origin_time','origin_paid','origin_height','initial_commands'}:raise ValueError('Complete motion policy required')
    if any(not number(q[k]) for k in ('origin_time','origin_paid','origin_height')) or not 0<=q['origin_time']<s.time or not 0<q['origin_paid']<m.mechanical.total_length or type(q['initial_commands']) is not int or not 0<=q['initial_commands']<len(commands):raise ValueError('Explicit bounded phase origins and prior command count')
    if not number(q['dt']) or not 0<q['dt']<=.0002 or not number(q['duration']) or not 0<q['duration']<=(.5 if q['stop_at'] is None else .8) or s.time>q['origin_time']+q['duration']:raise ValueError('Bounded motion horizon and grid')
    if q['stop_at'] is not None and (not number(q['stop_at']) or not .2<=q['stop_at']<=q['duration']-.2):raise ValueError('Complete stopping profile')
    if not isinstance(q['parameters'],dict) or set(q['parameters'])!=set(controller.Parameters.__dataclass_fields__):raise ValueError('Exact controller parameter fields')
    parameters=controller.Parameters(**q['parameters'])
    if parameters.ramp!=.2 or parameters.speed!=.1:raise ValueError('Only qualified reference profile supported')
    if not isinstance(q['gain'],list) or len(q['gain'])!=4 or not all(number(x) for x in q['gain']) or not number(q['support']) or q['support']<=0:raise ValueError('Finite saved control coefficients')
    if not number(maximum) or maximum<0:raise ValueError('Persistent nonnegative energy-error maximum')
    if numerics['method']!='Radau' or etol!=1e-12:raise ValueError('Supported motion numerical policy')
    if not commands or len(commands)-q['initial_commands']>9000 or s.time<=0:raise ValueError('Nonempty bounded controller history')
    dt=q['dt']
    if s.time!=min(q['origin_time']+(len(commands)-q['initial_commands'])*dt,q['origin_time']+q['duration']):raise ValueError('Physical clock must agree with controller tick count')
    for i,row in enumerate(commands[q['initial_commands']:]):
        if row['time']!=q['origin_time']+i*dt or row['clutch_capacity']!=1000. or row['brake_capacity']!=0. or (row['connected'],row['isolated'],row['dump'])!=(True,False,False):raise ValueError('Uninterrupted powered-motion command history required')
    return m,s,energy,commands,numerics,etol,q,maximum
