"""Explicit, narrowly whitelisted numerical-policy transition; no hash rewriting.

The unchanged inner checkpoint validates the physical model, state and history.
The historical outer policy remains immutable and is cited in the result.
"""
import hashlib
from pathlib import Path
from scripts import flux_continuation_contract as cp

OLD='9dbad9ea163763474d3021ec46adebf9e1b832276dc54abac62d45f46c806150'
NEW='1dea305df58070a44bed91d5f160e8083a4e3e890d64b3ffc0cef8933c1a8a3a'
ARCHIVE=Path('work/r12-event-scalar-witness-v1/event-policy-before.py')


def transition(document):
    contract=cp.base.base.base.contract
    text=contract.canonical(document)
    try:
        cp.unpack(text)
        return document,dict(kind='unchanged-current-policy',parent_sha256=document['sha256'])
    except ValueError:pass
    if not isinstance(document,dict) or set(document)!={'payload','sha256'} or document['sha256']!=contract.digest(document['payload']):raise ValueError('Historical outer integrity required')
    p=document['payload']
    if set(p)!={'schema','interval','event_tolerance','sources'} or p['schema']!='flux-hybrid-continuation-v1':raise ValueError('Known historical outer schema required')
    current=cp.sources();key=str(Path(cp.hybrid.__file__).resolve());legacy={**current,key:OLD}
    if current[key]!=NEW or p['sources']!=legacy:raise ValueError('Only the declared scalar-normalization policy transition is allowed')
    old=ARCHIVE.read_bytes()
    if hashlib.sha256(old).hexdigest()!=OLD:raise ValueError('Exact historical policy archive required')
    expected=old.decode().replace('limit=min(', 'limit=float(min(').replace('implicit.h.drive.rigid.environment_step_limit(model))','implicit.h.drive.rigid.environment_step_limit(model)))')
    if expected!=Path(cp.hybrid.__file__).read_text():raise ValueError('Only the reviewed native-scalar conversion is allowed')
    # Validate the inner seal against UNCHANGED current physical/interval sources.
    m,s,energy,commands,numerics=cp.base.unpack(contract.canonical(p['interval']))
    new=cp.pack(m,s,energy,commands,**numerics,event_tolerance=p['event_tolerance'])
    if contract.canonical(new['payload']['interval'])!=contract.canonical(p['interval']):raise ValueError('Physical checkpoint must remain byte-equivalent canonically')
    return new,dict(kind='explicit-event-policy-handoff-v1',time=s.time,parent_sha256=document['sha256'],new_sha256=new['sha256'],old_event_source=OLD,new_event_source=NEW,inner_checkpoint_unchanged=True,historical_commit='b500c70',scope='Reuse validated identical physical state under a corrected internal scalar conversion; historical motion is not relabeled as rerun under the new policy.')
