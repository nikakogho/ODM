"""Direct lifecycle continuation including original origin and event history.

The inner direct checkpoint owns mechanics, environment and controller memory.
This envelope preserves the original diagnostic origin and numerical settings.
It does not rebuild equilibrium or reset the physical energy reference.
"""
from dataclasses import asdict
from pathlib import Path
import hashlib,json,math
from scripts import n09_direct_checkpoint as inner,artifact_json


def sources():
    return {**inner.sources(),'scripts/n09_lifecycle_checkpoint.py':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def pack(context,tolerance):
    c,m,e,s,fixed,report,start,base,control,events=context
    p=artifact_json.normalize(dict(schema='n09-lifecycle-v1',physical=json.loads(inner.pack(c,m,e,s,fixed,base,'direct-lifecycle',control)),
        origin=asdict(start),events=events,tolerance=tolerance,sources=sources()))
    encoded=inner.a.restart.canonical(dict(payload=p,sha256=inner.a.restart.digest(p)))
    unpack(encoded)
    return encoded


def unpack(encoded):
    r=inner.a.restart
    obj=json.loads(encoded,object_pairs_hook=r.unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('Finite JSON required')))
    if set(obj)!={'payload','sha256'} or obj['sha256']!=r.digest(obj['payload']):raise ValueError('Lifecycle checkpoint integrity')
    p=obj['payload']
    if set(p)!={'schema','physical','origin','events','tolerance','sources'} or p['schema']!='n09-lifecycle-v1':raise ValueError('Exact lifecycle schema required')
    if p['sources']!=sources():raise ValueError('Lifecycle sources changed')
    if type(p['tolerance']) not in (int,float) or not math.isfinite(p['tolerance']) or not 1e-8<=p['tolerance']<=1e-6:raise ValueError('Bounded numerical tolerance required')
    c,m,e,s,fixed,base,phase,control,report=inner.unpack(r.canonical(p['physical']))
    if phase!='direct-lifecycle':raise ValueError('Lifecycle phase required')
    start=r.restore(inner.legacy.native_template(s),p['origin']);inner.a.d.validate(m,start.drive)
    if start.drive.time!=0. or start.drive.isolated:raise ValueError('Original energized diagnostic origin required')
    if abs(inner.a.energy(m,e,start)-base)>1e-8:raise ValueError('Original energy reference changed')
    if not isinstance(p['events'],list):raise ValueError('Lifecycle event list required')
    previous=-1.
    for ev in p['events']:
        if not isinstance(ev,dict) or not {'time_s','event'}.issubset(ev) or not isinstance(ev['event'],str):raise ValueError('Typed lifecycle event required')
        t=ev['time_s']
        if type(t) not in (int,float) or not math.isfinite(t) or not previous<=t<=s.drive.time+1e-10:raise ValueError('Ordered bounded event clock required')
        previous=t
    if control['released'] != any(ev['event']=='preload_pass' for ev in p['events']):raise ValueError('Release event history disagrees')
    if control['isolated'] != any(ev['event']=='drive_isolated' for ev in p['events']):raise ValueError('Isolation event history disagrees')
    return (c,m,e,s,fixed,report,start,base,control,p['events']),p['tolerance']
