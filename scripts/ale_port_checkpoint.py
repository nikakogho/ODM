"""Source-bound rotating hybrid restart with one explicitly held command.

Not compatible with translating, compiled-inventory or historical controller
snapshots. No scheduled command changes or sensor/controller memory implied.
"""
from dataclasses import asdict,fields
import hashlib,json,platform
from pathlib import Path
import numpy as np
import scipy
from scripts import ale_port_hybrid as h,compiled_continuation as cp

contract=cp.contract


def sources():
    modules=(h,h.interval,h.interval.phase,h.sync,h.interval.static,h.interval.phase.current,h.interval.phase.current.cable,h.interval.phase.current.cable.carrier,h.interval.phase.current.cable.carrier.reference)
    files=[Path(__file__),Path(h.interval.increment_jacobian.__file__),*[Path(module.__file__) for module in modules]]
    return {**cp.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}


def runtime():return dict(**cp.runtime(),python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__)


def model_from(data):
    c=h.interval.phase.current
    def exact(value,cls):
        if not isinstance(value,dict) or set(value)!={f.name for f in fields(cls)}:raise ValueError('Complete explicit model fields required')
        return dict(value)
    root=exact(data,c.Model);mechanical=exact(root['mechanical'],c.cable.Model);body=exact(mechanical['carrier'],c.cable.carrier.Model);gear=exact(root['gear'],c.geared.Model);circuit=exact(gear['circuit'],c.geared.Circuit)
    for field in fields(c.cable.carrier.Model):
        if isinstance(field.default,tuple):
            if not isinstance(body[field.name],list):raise ValueError('Spatial model arrays required')
            body[field.name]=tuple(body[field.name])
    if mechanical['fixed_hook'] is not None:
        if not isinstance(mechanical['fixed_hook'],list):raise ValueError('Fixed anchor array required')
        mechanical['fixed_hook']=tuple(mechanical['fixed_hook'])
    mechanical['carrier']=c.cable.carrier.Model(**body);gear['circuit']=c.geared.Circuit(**circuit)
    return c.Model(c.cable.Model(**mechanical),c.geared.Model(**gear))


def state_from(data):
    if not isinstance(data,dict) or set(data)!={f.name for f in fields(h.State)} or not isinstance(data['physical'],list) or not isinstance(data['events'],list):raise ValueError('Complete hybrid state required')
    data=dict(data);data['physical']=tuple(data['physical']);events=[]
    for event in data['events']:
        if not isinstance(event,dict) or any(not isinstance(event.get(k),list) for k in ('ports','before','after')):raise ValueError('Typed event arrays')
        events.append({**event,**{k:tuple(event[k]) for k in ('ports','before','after')}})
    data['events']=tuple(events)
    for key in ('modes','controls'):
        if data[key] is not None:
            if not isinstance(data[key],list):raise ValueError('Typed mode/control arrays')
            data[key]=tuple(data[key])
    return h.State(**data)


def pack(m,s,*,settings,energy_reference=None):
    h.validate(m,s)
    if energy_reference is None:energy_reference=h.accounted(m,s)
    payload=dict(schema='rotating-ale-held-command-v1',backend='reference-inventory-v1',model=asdict(m),state=asdict(s),settings=settings,energy_reference=energy_reference,sources=sources(),runtime=runtime())
    doc=dict(payload=payload,sha256=contract.digest(payload));unpack(contract.canonical(doc));return doc


def unpack(text):
    if not isinstance(text,str) or len(text)>16777216:raise ValueError('Bounded checkpoint JSON')
    doc=json.loads(text,object_pairs_hook=contract.unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('Finite JSON')))
    if not isinstance(doc,dict) or set(doc)!={'payload','sha256'} or doc['sha256']!=contract.digest(doc['payload']):raise ValueError('Checkpoint integrity')
    p=doc['payload']
    if not isinstance(p,dict) or set(p)!={'schema','backend','model','state','settings','energy_reference','sources','runtime'} or p['schema']!='rotating-ale-held-command-v1' or p['backend']!='reference-inventory-v1' or p['sources']!=sources() or p['runtime']!=runtime():raise ValueError('Exact source/runtime/backend required')
    m=model_from(p['model']);s=state_from(p['state']);h.validate(m,s);settings=p['settings']
    if not isinstance(settings,dict) or set(settings)!={'duty','caps','connected','isolated','dump','maximum_step','tolerance','method'}:raise ValueError('Complete held command and numerical policy')
    if not isinstance(settings['caps'],list):raise ValueError('Two capacity values')
    for k,lo,hi in [('maximum_step',0.,.05),('tolerance',0.,1e-6)]:
        if type(settings[k]) not in (int,float) or not np.isfinite(settings[k]) or not lo<settings[k]<=hi:raise ValueError('Bounded numerical policy')
    if settings['tolerance']<1e-12 or settings['method'] not in ('DOP853','RK45','Radau'):raise ValueError('Supported numerical policy')
    switches={k:settings[k] for k in ('connected','isolated','dump')};h.interval.phase.current.evaluate(m,s.physical,settings['duty'],settings['caps'],**switches)
    held=(settings['duty'],*settings['caps'],settings['connected'],settings['isolated'],settings['dump'])
    if s.controls is not None and s.controls!=held:raise ValueError('Held-command checkpoint cannot change prior controls')
    if s.time>0 and (s.controls is None or s.modes is None):raise ValueError('Running state requires prior controls and modes')
    if s.events and (s.events[-1]['after']!=s.modes or any(a['after']!=b['before'] for a,b in zip(s.events,s.events[1:]))):raise ValueError('Continuous mode history required')
    if abs(sum(e['projection_work'] for e in s.events)-s.projection_work)>1e-18:raise ValueError('Projection ledger must match retained events')
    if type(p['energy_reference']) not in (int,float) or not np.isfinite(p['energy_reference']):raise ValueError('Finite original energy reference')
    if s.modes is not None:h.interval.phase.evaluate(m,s.physical,settings['duty'],settings['caps'],modes=s.modes,**switches)
    return m,s,settings,p['energy_reference']


def advance(text,duration):
    m,s,settings,energy=unpack(text);end,row=h.advance(m,s,duration,**settings)
    row=dict(row,total_energy_error=h.accounted(m,end)-energy)
    return pack(m,end,settings=settings,energy_reference=energy),row
