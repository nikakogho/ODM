"""Source-bound sparse backend; never masquerades as a dense saved session."""
import hashlib,json,math
from pathlib import Path
from types import SimpleNamespace
from scripts import compiled_continuation as dense, sparse_interval_backend as sparse

contract=dense.contract
implicit=SimpleNamespace(**{**vars(sparse.compiled.implicit),'advance':sparse.advance})
hybrid_advance=sparse.compiled.injected(sparse.compiled.events.advance,implicit=implicit)

def sources():
    return {**dense.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path(sparse.__file__))}}

def pack(model,state,energy,commands,*,method='Radau',tolerance=1e-8,event_tolerance=1e-12):
    p=dict(schema='sparse-flux-continuation-v1',backend='numba-colored-reel-v1',physical=dense.base.pack(model,state,energy,commands,method=method,tolerance=tolerance,event_tolerance=event_tolerance),runtime=dense.runtime(),sources=sources())
    doc=dict(payload=p,sha256=contract.digest(p));unpack(contract.canonical(doc));return doc

def unpack(text):
    if not isinstance(text,str) or len(text)>16777216:raise ValueError('Bounded sparse continuation JSON')
    doc=json.loads(text,object_pairs_hook=contract.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Finite continuation JSON')))
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or doc['sha256']!=contract.digest(doc['payload']):raise ValueError('Sparse continuation integrity')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','backend','physical','runtime','sources'} or p['schema']!='sparse-flux-continuation-v1' or p['backend']!='numba-colored-reel-v1' or p['runtime']!=dense.runtime() or p['sources']!=sources():raise ValueError('Exact sparse source and runtime policy required')
    return dense.base.unpack(contract.canonical(p['physical']))

def advance(text,duration):
    m,s,energy,commands,numerics,etol=unpack(text)
    if type(duration) not in (int,float) or not math.isfinite(duration) or duration<=0:raise ValueError('Positive finite continuation duration')
    boundary=min((r['time'] for r in commands if r['time']>s.time),default=math.inf)
    if s.time+duration>boundary:raise ValueError('Stop at scheduled command boundary')
    current=next(r for r in reversed(commands) if r['time']<=s.time);settings={k:v for k,v in current.items() if k!='time'}
    end,report=hybrid_advance(m,s,duration,**settings,**numerics,event_tolerance=etol)
    return pack(m,end,energy,commands,**numerics,event_tolerance=etol),report
