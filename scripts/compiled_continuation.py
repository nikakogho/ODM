"""Explicit backend-bound continuation, separate from original solver sessions."""
import hashlib,json,math,platform
from pathlib import Path
import numba,llvmlite
from scripts import compiled_interval_backend as backend,flux_continuation_contract as base

contract=base.base.base.base.contract


def sources():
    paths=(Path(__file__),Path(backend.__file__),Path(backend.kernel.__file__))
    return {**base.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def runtime():return dict(numba=numba.__version__,llvmlite=llvmlite.__version__,machine=platform.machine(),implementation=platform.python_implementation())


def pack(model,state,energy,commands,*,method='Radau',tolerance=1e-8,event_tolerance=1e-12):
    # Inner object is the existing physical representation and original equation
    # identity. This outer policy explicitly overrides its evaluation backend.
    p=dict(schema='compiled-flux-continuation-v1',backend='numba-reel-v1',physical=base.pack(model,state,energy,commands,method=method,tolerance=tolerance,event_tolerance=event_tolerance),runtime=runtime(),sources=sources())
    doc=dict(payload=p,sha256=contract.digest(p));unpack(contract.canonical(doc));return doc


def unpack(text):
    if not isinstance(text,str) or len(text)>16777216:raise ValueError('Bounded compiled continuation JSON')
    doc=json.loads(text,object_pairs_hook=contract.unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Finite continuation JSON')))
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or doc['sha256']!=contract.digest(doc['payload']):raise ValueError('Compiled continuation integrity')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','backend','physical','runtime','sources'} or p['schema']!='compiled-flux-continuation-v1' or p['backend']!='numba-reel-v1' or p['runtime']!=runtime() or p['sources']!=sources():raise ValueError('Exact compiled source and runtime policy required')
    return base.unpack(contract.canonical(p['physical']))


def advance(text,duration):
    m,s,energy,commands,numerics,etol=unpack(text)
    if type(duration) not in (int,float) or not math.isfinite(duration) or duration<=0:raise ValueError('Positive finite continuation duration')
    boundary=min((r['time'] for r in commands if r['time']>s.time),default=math.inf)
    if s.time+duration>boundary:raise ValueError('Stop at scheduled command boundary')
    current=next(r for r in reversed(commands) if r['time']<=s.time);settings={k:v for k,v in current.items() if k!='time'}
    end,report=backend.hybrid_advance(m,s,duration,**settings,**numerics,event_tolerance=etol)
    return pack(m,end,energy,commands,**numerics,event_tolerance=etol),report
