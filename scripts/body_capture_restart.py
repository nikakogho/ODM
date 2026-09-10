"""Source-bound articulated receiver restart, including event and fracture state."""
from dataclasses import asdict
import json
import numpy as np
from scripts import body_capture_join as c,body_hybrid_restart as r


def pack(model,target,state,schedule,dt,energy_reference):
    payload=dict(schema='articulated-capture-v1',receiver=asdict(target),capture={k:v for k,v in asdict(state).items() if k!='hybrid'},hybrid=r.pack(model,state.hybrid,schedule,dt,energy_reference))
    doc=dict(payload=payload,sha256=r.common.digest(payload));unpack(model,target,r.common.canonical(doc));return doc


def unpack(model,target,encoded):
    doc=json.loads(encoded,object_pairs_hook=r.common.unique)
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or r.common.digest(doc['payload'])!=doc['sha256']:raise ValueError('Complete integrity envelope required')
    p=doc['payload']
    if set(p)!={'schema','receiver','capture','hybrid'} or p['schema']!='articulated-capture-v1' or r.common.canonical(p['receiver'])!=r.common.canonical(asdict(target)):raise ValueError('Exact receiver schema required')
    hybrid,schedule,dt,energy=r.unpack(model,r.common.canonical(p['hybrid']));raw=p['capture']
    if not isinstance(raw,dict) or set(raw)!={'anchor','crossed','failed','fracture_heat','events'}:raise ValueError('Complete capture state required')
    if type(raw['crossed']) is not bool or type(raw['failed']) is not bool:raise ValueError('Boolean event state')
    anchor=raw['anchor']
    if anchor is not None and (not isinstance(anchor,list) or len(anchor)!=3 or any(type(x) not in (float,int) or not np.isfinite(x) for x in anchor)):raise ValueError('Finite anchor')
    heat=raw['fracture_heat']
    if type(heat) not in (float,int) or not np.isfinite(heat) or heat<0:raise ValueError('Passive fracture ledger')
    events=raw['events']
    if not isinstance(events,list):raise ValueError('Receiver event list required')
    kinds=[];last=-1.;released=0.
    for row in events:
        if not isinstance(row,dict):raise ValueError('Typed event')
        kind=row.get('kind');fields={'kind','time','bracket_start','bracket_end'}|({'radial_error'} if kind in ('capture','miss') else {'load','released_energy'})
        if kind not in ('capture','miss','receiver_failure') or set(row)!=fields:raise ValueError('Exact receiver event fields')
        if any(type(v) not in (int,float) or not np.isfinite(v) for k,v in row.items() if k!='kind'):raise ValueError('Finite event values')
        if not 0<=row['bracket_start']<=row['time']<=row['bracket_end']<=hybrid.drive.time+1e-9 or row['time']<last:raise ValueError('Ordered receiver events')
        if kind in ('capture','miss'):
            if row['radial_error']<0 or (row['radial_error']<=target.aperture)!=(kind=='capture'):raise ValueError('Aperture event mismatch')
        else:
            if row['load']<=target.capacity or row['released_energy']<0:raise ValueError('Failure threshold mismatch')
            released+=row['released_energy']
        kinds.append(kind);last=row['time']
    if kinds not in ([],['capture'],['miss'],['capture','receiver_failure']):raise ValueError('Impossible event history')
    if raw['crossed']!=bool(kinds) or raw['failed']!=('receiver_failure' in kinds) or (anchor is not None)!=('capture' in kinds) or abs(heat-released)>1e-12:raise ValueError('State disagrees with receiver history')
    return c.State(hybrid,None if anchor is None else tuple(anchor),raw['crossed'],raw['failed'],heat,tuple(events)),schedule,dt,energy
