"""Source-bound numerical method, command schedule and complete implicit state."""
from pathlib import Path
import hashlib,json,math
from scripts import flux_hybrid_checkpoint as base,flux_interval_candidate as solver


def sources():
    paths=(Path(__file__),Path(solver.__file__),Path(solver.quadrature.__file__))
    return {**base.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def pack(model,state,energy_reference,commands,*,method='Radau',tolerance=1e-8):
    payload=dict(schema='flux-fixed-mode-implicit-v1',hybrid=base.pack(model,state,energy_reference,commands),numerics=dict(method=method,tolerance=tolerance),sources=sources())
    doc=dict(payload=payload,sha256=base.base.contract.digest(payload));unpack(base.base.contract.canonical(doc));return doc


def unpack(text):
    if not isinstance(text,str) or len(text)>4194304:raise ValueError('Bounded interval checkpoint')
    doc=json.loads(text,object_pairs_hook=base.base.contract.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Finite checkpoint JSON')))
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or doc['sha256']!=base.base.contract.digest(doc['payload']):raise ValueError('Interval checkpoint integrity')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','hybrid','numerics','sources'} or p['schema']!='flux-fixed-mode-implicit-v1' or p['sources']!=sources():raise ValueError('Exact interval schema/source contract')
    n=p['numerics']
    if not isinstance(n,dict) or set(n)!={'method','tolerance'} or n['method'] not in ('Radau','BDF') or type(n['tolerance']) not in (int,float) or not 1e-12<=n['tolerance']<=1e-3:raise ValueError('Explicit bounded numerical controls')
    model,state,energy,commands=base.unpack(base.base.contract.canonical(p['hybrid']))
    if any(row['clutch_capacity']!=0 for row in commands):raise ValueError('This interval adapter supports disconnected clutch only')
    return model,state,energy,commands,n


def advance(text,duration):
    model,state,energy,commands,numerics=unpack(text)
    if type(duration) not in (int,float) or not math.isfinite(duration) or duration<=0:raise ValueError('Finite positive continuation interval')
    boundary=min((row['time'] for row in commands if row['time']>state.time),default=math.inf)
    if state.time+duration>boundary:raise ValueError('Stop exactly at command boundary')
    current=next(row for row in reversed(commands) if row['time']<=state.time);settings={k:v for k,v in current.items() if k not in ('time','clutch_capacity')}
    result,report=solver.advance(model,state,duration,**settings,**numerics)
    return pack(model,result,energy,commands,**numerics),report
