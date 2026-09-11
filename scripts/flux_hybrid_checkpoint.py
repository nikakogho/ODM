"""Source-bound independent-rotor/mode/event continuation, no state flattening."""
from dataclasses import asdict,replace
from pathlib import Path
import hashlib,json,math
import numpy as np
from scripts import flux_drive_checkpoint as base,flux_split_hybrid as hybrid

SCOPE='Provisional translating ALE reel with independent clutch/brake; no empirical validity'


def sources():
    paths=(Path(__file__),Path(hybrid.__file__),Path(hybrid.drive.__file__),Path(hybrid.drive.reduced_coulomb.__file__),Path(hybrid.drive.reduced_coulomb.modes.__file__))
    return {**base.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def schedule(rows):
    keys={'time','duty','connected','isolated','dump','clutch_capacity','brake_capacity'}
    if not isinstance(rows,list) or not rows or any(not isinstance(r,dict) or set(r)!=keys for r in rows):raise ValueError('Complete hybrid command schedule')
    for row in rows:
        if any(type(row[k]) not in (int,float) or not math.isfinite(row[k]) or row[k]<0 for k in ('clutch_capacity','brake_capacity')):raise ValueError('Finite nonnegative port capacities')
    base.schedule([{k:v for k,v in r.items() if k not in ('clutch_capacity','brake_capacity')} for r in rows]);return rows


def pack(model,state,energy_reference,rows):
    payload=dict(schema='flux-hybrid-checkpoint-v1',model=asdict(model),state=asdict(state),energy_reference=energy_reference,schedule=rows,sources=sources(),runtime=base.contract.runtime(),scope=SCOPE)
    doc=dict(payload=payload,sha256=base.contract.digest(payload));unpack(base.contract.canonical(doc));return doc


def unpack(text):
    if not isinstance(text,str) or len(text)>2097152:raise ValueError('Bounded hybrid checkpoint')
    doc=json.loads(text,object_pairs_hook=base.contract.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Finite checkpoint JSON')))
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or base.contract.digest(doc['payload'])!=doc['sha256']:raise ValueError('Hybrid checkpoint integrity')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','model','state','energy_reference','schedule','sources','runtime','scope'} or p['schema']!='flux-hybrid-checkpoint-v1' or p['scope']!=SCOPE:raise ValueError('Exact provisional hybrid schema')
    if p['sources']!=sources() or p['runtime']!=base.contract.runtime():raise ValueError('Hybrid source/runtime mismatch')
    if type(p['energy_reference']) not in (int,float) or not math.isfinite(p['energy_reference']):raise ValueError('Persistent finite original energy reference')
    rows=schedule(p['schedule']);template=hybrid.drive.Model()
    if isinstance(p['model'],dict) and isinstance(p['model'].get('mechanical'),dict) and p['model']['mechanical'].get('winding') is not None:template=replace(template,mechanical=replace(template.mechanical,winding=hybrid.drive.rigid.reel.storage.Winding()))
    if isinstance(p['model'],dict) and p['model'].get('environment') is not None:template=replace(template,environment=hybrid.drive.rigid.environment_port.Environment())
    model=base.contract.restore(template,p['model']);raw=p['state']
    if not isinstance(raw,dict) or set(raw)!={'physical','time','modes','numerical_defect','projection_work','events'} or not isinstance(raw['physical'],list) or not isinstance(raw['events'],list):raise ValueError('Complete independent-rotor state and history')
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in raw['physical']):raise ValueError('Finite physical state')
    if raw['modes'] is not None and not isinstance(raw['modes'],list):raise ValueError('Explicit two-port modes')
    events=[]
    for row in raw['events']:
        if not isinstance(row,dict) or any(not isinstance(row.get(k),list) for k in ('before','after')):raise ValueError('Complete event topology')
        events.append({**row,'before':tuple(row['before']),'after':tuple(row['after'])})
    state=hybrid.State(tuple(raw['physical']),raw['time'],None if raw['modes'] is None else tuple(raw['modes']),raw['numerical_defect'],raw['projection_work'],tuple(events));hybrid.validate(model,state)
    if events and events[-1]['after']!=state.modes:raise ValueError('Current mode disagrees with retained history')
    if state.modes is not None:
        size=14+6*model.mechanical.cells;r=hybrid.drive.rigid.reel.geometry(model.mechanical,state.physical[6])['radius'];slip=(state.physical[size+2]-state.physical[7]/r,state.physical[7]/r)
        if any(value==0 and abs(slip[i])>1e-9 for i,value in enumerate(state.modes)):raise ValueError('Static mode with inconsistent rotor velocities')
    return model,state,p['energy_reference'],rows
