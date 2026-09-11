"""Complete source-bound restart for the rigidly connected ALE-current candidate."""
from dataclasses import asdict,replace
from pathlib import Path
import json,hashlib,math
import numpy as np
from scripts import ale_reel_drive as drive,variational_restart as contract

SCOPE='Provisional translating reel with rigid gear connection; no empirical validity'


def sources():
    paths=(Path(__file__),Path(drive.__file__),Path(drive.reel.__file__),Path(drive.reel.f.__file__),Path(drive.reel.storage.__file__),Path(drive.geared.__file__),Path(contract.__file__),Path('simulation/src/odm_sim/r08_circuit.py'),Path('simulation/src/odm_sim/stage12a2_energy_ports.py'))
    return {str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (*paths,Path(drive.environment_port.__file__))}


def schedule(rows):
    if not isinstance(rows,list) or not rows or len(rows)>10000:raise ValueError('Complete bounded switch schedule')
    previous=-1.
    for row in rows:
        if not isinstance(row,dict) or set(row)!={'time','duty','connected','isolated','dump'}:raise ValueError('Exact scheduled command fields')
        if any(type(row[k]) not in (int,float) or not math.isfinite(row[k]) for k in ('time','duty')) or not previous<row['time'] or not -1<=row['duty']<=1 or any(type(row[k]) is not bool for k in ('connected','isolated','dump')):raise ValueError('Ordered finite physical switch commands')
        previous=row['time']
    if rows[0]['time']!=0:raise ValueError('Initial command at zero')
    return rows


def command(rows,time):
    return {k:v for k,v in next(r for r in reversed(rows) if r['time']<=time).items() if k!='time'}


def pack(m,state,time,numerical_defect,energy_reference,rows):
    payload=dict(schema='ale-current-checkpoint-v1',model=asdict(m),state=list(map(float,state)),time=time,numerical_defect=numerical_defect,energy_reference=energy_reference,schedule=rows,sources=sources(),runtime=contract.runtime(),scope=SCOPE)
    envelope=dict(payload=payload,sha256=contract.digest(payload));unpack(contract.canonical(envelope));return envelope


def unpack(text):
    if not isinstance(text,str) or len(text)>2097152:raise ValueError('Bounded restart document')
    doc=json.loads(text,object_pairs_hook=contract.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Nonfinite restart')))
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or contract.digest(doc['payload'])!=doc['sha256']:raise ValueError('Restart integrity mismatch')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','model','state','time','numerical_defect','energy_reference','schedule','sources','runtime','scope'} or p['schema']!='ale-current-checkpoint-v1':raise ValueError('Exact checkpoint schema')
    if p['sources']!=sources() or p['runtime']!=contract.runtime() or p['scope']!=SCOPE:raise ValueError('Restart source/runtime/scope mismatch')
    if any(type(p[k]) not in (int,float) or not math.isfinite(p[k]) for k in ('time','numerical_defect','energy_reference')) or p['time']<0:raise ValueError('Finite time and persistent ledgers')
    rows=schedule(p['schedule']);template=drive.Model()
    if isinstance(p['model'],dict) and isinstance(p['model'].get('mechanical'),dict) and p['model']['mechanical'].get('winding') is not None:template=replace(template,mechanical=replace(template.mechanical,winding=drive.reel.storage.Winding()))
    if isinstance(p['model'],dict) and p['model'].get('environment') is not None:template=replace(template,environment=drive.environment_port.Environment())
    m=contract.restore(template,p['model'])
    if not isinstance(p['state'],list) or any(type(v) not in (int,float) or not math.isfinite(v) for v in p['state']):raise ValueError('Finite complete physical coordinates')
    state=np.asarray(p['state']);drive.evaluate(m,state,**command(rows,p['time']))
    return m,state,p['time'],p['numerical_defect'],p['energy_reference'],rows


def advance(m,state,time,numerical_defect,rows,dt):
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in (time,numerical_defect)) or time<0:raise ValueError('Finite current clock and numerical ledger')
    schedule(rows);settings=command(rows,time);drive.evaluate(m,state,**settings)
    if type(dt) not in (int,float) or not math.isfinite(dt) or dt<=0:raise ValueError('Positive finite interval')
    next_time=min((r['time'] for r in rows if r['time']>time),default=math.inf)
    c=m.gear.circuit;wave=np.sqrt(m.mechanical.material.ea/m.mechanical.material.density)
    if dt>min(1e-5,drive.environment_step_limit(m),.1*state[6]/m.mechanical.cells/(wave+abs(state[7])),c.inductance/(c.motor_resistance+c.esc_resistance+c.snubber_resistance)/10) or time+dt>next_time+64*math.ulp(max(1.,time+dt)):raise ValueError('Resolved step must stop at command boundary')
    def rhs(z):
        dy,row=drive.evaluate(m,z[:-1],**settings);return np.r_[dy,row['numerical_energy_defect_rate']]
    y=np.r_[state,numerical_defect];a=rhs(y);b=rhs(y+dt*a/2);c=rhs(y+dt*b/2);d=rhs(y+dt*c);z=y+dt*(a+2*b+2*c+d)/6
    return z[:-1],time+dt,float(z[-1])
