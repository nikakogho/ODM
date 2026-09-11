"""Complete source-bound articulated dual receiver continuation."""
import json,hashlib
from dataclasses import asdict
from pathlib import Path
from scripts import twin_articulated_receiver as c,twin_articulated_restart as nested


def sources():return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path(c.__file__),Path(c.rigid.__file__))}


def pack(m,receivers,s,commands,dt,energy_reference):
    c.validate(m,s)
    payload=dict(schema='articulated-dual-receiver-v1',receivers=[asdict(r) for r in receivers],attachments=[asdict(a) for a in s.attachments],hybrid=nested.pack(m,s.hybrid,commands,dt,energy_reference),sources=sources())
    packet=dict(payload=payload,sha256=nested.common.digest(payload));unpack(m,receivers,nested.common.canonical(packet));return packet


def unpack(m,receivers,encoded):
    if not isinstance(encoded,str) or len(encoded)>3500000:raise ValueError('Bounded articulated dual receiver JSON')
    doc=json.loads(encoded,object_pairs_hook=nested.common.unique)
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or nested.common.digest(doc['payload'])!=doc['sha256']:raise ValueError('Complete integrity envelope')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','receivers','attachments','hybrid','sources'} or p['schema']!='articulated-dual-receiver-v1' or p['sources']!=sources():raise ValueError('Exact receiver schema and sources')
    if nested.common.canonical(p['receivers'])!=nested.common.canonical([asdict(r) for r in receivers]):raise ValueError('Exact receiver parameters')
    hybrid,commands,dt,energy=nested.unpack(m,nested.common.canonical(p['hybrid']));attachments=[]
    if not isinstance(p['attachments'],list) or len(p['attachments'])!=2:raise ValueError('Two complete attachments')
    for row in p['attachments']:
        if not isinstance(row,dict) or set(row)!={'anchor','crossed','failed','fracture_heat','events'} or not isinstance(row['events'],list):raise ValueError('Exact attachment fields')
        anchor=None if row['anchor'] is None else nested.common.restore((0.,0.,0.),row['anchor'])
        attachments.append(c.Attachment(anchor,row['crossed'],row['failed'],row['fracture_heat'],tuple(row['events'])))
    state=c.State(hybrid,tuple(attachments));c.validate(m,state);return state,commands,dt,energy
