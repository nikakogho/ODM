"""Complete source-bound continuation including the implicit/explicit event policy."""
import hashlib,json,math
from pathlib import Path
from scripts import flux_interval_checkpoint as base,flux_event_candidate as hybrid


def sources():
    paths=(Path(__file__),Path(hybrid.__file__))
    return {**base.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def pack(model,state,energy,commands,*,method='Radau',tolerance=1e-8,event_tolerance=1e-12):
    payload=dict(schema='flux-hybrid-continuation-v1',interval=base.pack(model,state,energy,commands,method=method,tolerance=tolerance),event_tolerance=event_tolerance,sources=sources())
    doc=dict(payload=payload,sha256=base.base.base.contract.digest(payload));unpack(base.base.base.contract.canonical(doc));return doc


def unpack(text):
    contract=base.base.base.contract
    if not isinstance(text,str) or len(text)>8388608:raise ValueError('Bounded hybrid continuation')
    doc=json.loads(text,object_pairs_hook=contract.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Finite checkpoint JSON')))
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or doc['sha256']!=contract.digest(doc['payload']):raise ValueError('Continuation integrity')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','interval','event_tolerance','sources'} or p['schema']!='flux-hybrid-continuation-v1' or p['sources']!=sources():raise ValueError('Exact hybrid continuation schema/source contract')
    if type(p['event_tolerance']) not in (int,float) or not 0<p['event_tolerance']<=1e-9:raise ValueError('Bounded event tolerance')
    return (*base.unpack(contract.canonical(p['interval'])),p['event_tolerance'])


def advance(text,duration):
    model,state,energy,commands,numerics,event_tolerance=unpack(text)
    if type(duration) not in (int,float) or not math.isfinite(duration) or duration<=0:raise ValueError('Positive continuation duration')
    boundary=min((row['time'] for row in commands if row['time']>state.time),default=math.inf)
    if state.time+duration>boundary:raise ValueError('Continuation must stop at scheduled command')
    current=next(row for row in reversed(commands) if row['time']<=state.time);settings={k:v for k,v in current.items() if k!='time'}
    result,report=hybrid.advance(model,state,duration,**settings,**numerics,event_tolerance=event_tolerance)
    return pack(model,result,energy,commands,**numerics,event_tolerance=event_tolerance),report
