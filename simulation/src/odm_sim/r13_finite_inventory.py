"""Shared-clock reserve-stop localization, coupled impulse, hold and release.

Operating limits lie inside the geometric winding domain. The instantaneous
stop law has no peak-force claim. Root-position work and impulse constraint
defect work are numerical ledgers, not dissipated physical heat.
"""
from dataclasses import dataclass,replace,asdict
import hashlib
from pathlib import Path
import numpy as np
from . import r13_switched_material as base
from . import r13_inventory_contact as impact
from . import r13_inventory_limits as limits
from .stage12a2_energy_ports import finite,EnergyError
Model=base.Model
mechanical=base.base.mechanical


@dataclass(frozen=True)
class State(base.State):
    inventory_loss: float = 0.
    inventory_numerical_work: float = 0.
    inventory_events: tuple = ()


EVENT_FIELDS={'time','bracket_start','kind','side','before_mode','after_mode','inventory_impulse',
              'impact_loss','position_work','constraint_impulse_work','contact_impulses','normal_impulses'}


def validate(model,state):
    base.validate(model,state)
    finite(state.inventory_loss,'unresolved inventory impact loss',nonnegative=True)
    finite(state.inventory_numerical_work,'inventory numerical work')
    if model.inventory_limits is None:
        if state.inventory_mode!='free' or state.inventory_events or state.inventory_loss!=0 or state.inventory_numerical_work!=0: raise EnergyError('inventory state without operating limits')
    else:
        w=state.material.q[16]; tol=0. if state.inventory_mode=='free' else 1e-8
        if not model.inventory_limits.minimum-tol<=w<=model.inventory_limits.maximum+tol: raise EnergyError('accepted inventory outside operating reserve limits')
    previous=0.
    for event in state.inventory_events:
        if set(event)!=EVENT_FIELDS or event['kind'] not in ('impact','release') or event['side'] not in ('empty','full'): raise EnergyError('invalid inventory event schema')
        for key in ('time','bracket_start','inventory_impulse','impact_loss','position_work','constraint_impulse_work'): finite(event[key],'inventory event '+key)
        if not previous<=event['bracket_start']<=event['time']<=state.material.time: raise EnergyError('invalid inventory event clock')
        if event['impact_loss']<0 or event['before_mode'] not in ('free','empty','full') or event['after_mode'] not in ('free','empty','full'): raise EnergyError('invalid inventory event mode/loss')
        if event['kind']=='release' and (event['before_mode']!=event['side'] or event['after_mode']!='free' or event['impact_loss']!=0. or event['inventory_impulse']!=0.): raise EnergyError('invalid inventory release record')
        if event['kind']=='impact' and (event['before_mode']!='free' or event['after_mode'] not in ('free',event['side'])): raise EnergyError('invalid inventory impact record')
        for key in ('contact_impulses','normal_impulses'):
            for value in event[key]: finite(value,'inventory event impulse')
        previous=event['time']
    if state.inventory_events and state.inventory_mode!=state.inventory_events[-1]['after_mode']: raise EnergyError('inventory mode disagrees with event history')
    if abs(sum(e['impact_loss'] for e in state.inventory_events)-state.inventory_loss)>1e-12: raise EnergyError('inventory loss ledger disagrees with events')
    if abs(sum(e['position_work']+e['constraint_impulse_work'] for e in state.inventory_events)-state.inventory_numerical_work)>1e-12: raise EnergyError('inventory numerical ledger disagrees with events')


def accounted(model,state): return base.accounted(model,state)+state.inventory_loss-state.inventory_numerical_work


def at_boundary(model,state,side):
    """Tiny localized coordinate adjustment with explicit numerical work."""
    # Only geometry changes: exclude unchanged large chemical stores from this
    # small work difference, rather than lose it through cancellation.
    before=mechanical.accounted(model,state); lm,ls,r,origin=mechanical.world.local_view(model.material,state.material)
    q=np.array(ls.q); q[15]=model.inventory_limits.value(side)
    point=origin+r@mechanical.chain.storage_point(lm,q)[0]
    world_q=list(state.material.q); world_q[:3]=map(float,point); world_q[16]=model.inventory_limits.value(side)
    state=replace(state,material=replace(state.material,q=tuple(world_q)))
    return state,float(mechanical.accounted(model,state)-before)


def event(state,kind,side,start,before_mode,impulse=0.,loss=0.,position_work=0.,constraint_work=0.,contacts=(),normals=()):
    record={'time':state.material.time,'bracket_start':start,'kind':kind,'side':side,'before_mode':before_mode,'after_mode':state.inventory_mode,
            'inventory_impulse':float(impulse),'impact_loss':float(loss),'position_work':float(position_work),'constraint_impulse_work':float(constraint_work),
            'contact_impulses':tuple(map(float,contacts)),'normal_impulses':tuple(map(float,normals))}
    return replace(state,inventory_loss=float(state.inventory_loss+loss),
                   inventory_numerical_work=float(state.inventory_numerical_work+position_work+constraint_work),
                   inventory_events=(*state.inventory_events,record))


def apply_impact(model,state,side,start):
    before=state.inventory_mode; state,position_work=at_boundary(model,state,side)
    result=impact.assembled(model,state,impact.prior.Boundary(15,side,model.inventory_limits.restitution))
    if not result['active']: raise EnergyError('localized inventory crossing lacks outward velocity')
    v=result['velocity']; n=len(state.material.v)
    state=replace(state,material=replace(state.material,v=tuple(map(float,v[:n]))),
                  lower=replace(state.lower,velocity=tuple(map(float,v[n:n+3])),omega=tuple(map(float,v[n+3:n+6]))),
                  rotor_speeds=tuple(map(float,v[n+6:])),modes=None,
                  inventory_mode=side if model.inventory_limits.restitution==0. else 'free')
    return event(state,'impact',side,start,before,result['inventory_impulse'],result['unresolved_impact_loss'],position_work,
                 result['constraint_work'],result['contact_impulses'],result['normal_impulses'])


def release(model,state,side,start):
    before=state.inventory_mode; state,work=at_boundary(model,state,side)
    state=replace(state,inventory_mode='free',modes=None)
    return event(state,'release',side,start,before,position_work=work)


def step(model,state,dt,controls=base.topology.Controls(),event_tolerance=1e-10):
    validate(model,state); finite(dt,'finite inventory interval',positive=True); finite(event_tolerance,'inventory event tolerance',positive=True)
    if model.inventory_limits is None: return base.step(model,state,dt,controls,event_tolerance)
    end=state.material.time+dt
    for _ in range(64):
        remaining=end-state.material.time
        if remaining<=0: validate(model,state); return state
        try:
            # Resolve zero-time outward contact and a nonadhesive release first.
            base.base.evaluate(model,state,base.command(model,controls,state.branches))
        except limits.Crossing as found:
            state=apply_impact(model,state,found.side,state.material.time); continue
        except limits.Release as found:
            state=release(model,state,found.side,state.material.time); continue
        try:
            result=base.step(model,state,remaining,controls,event_tolerance)
            validate(model,result); return result
        except (limits.Crossing,limits.Release) as found:
            low=0.; high=remaining; last=found
            for _ in range(60):
                if high-low<=min(event_tolerance,dt*1e-5): break
                middle=(low+high)/2
                try: base.step(model,state,middle,controls,event_tolerance); low=middle
                except (limits.Crossing,limits.Release) as probe: high=middle; last=probe
            advanced=base.step(model,state,high,controls,event_tolerance,_inventory_probe=True)
            start=state.material.time+low
            if any(e['time']>start for e in advanced.switch_events[len(state.switch_events):]) or any(e['time']>start for e in advanced.events[len(state.events):]):
                raise EnergyError('unresolved simultaneous inventory/contact/electrical event bracket')
            if isinstance(last,limits.Crossing): state=apply_impact(model,advanced,last.side,start)
            else: state=release(model,advanced,last.side,start)
    raise EnergyError('inventory transition budget exhausted')


def sources():
    result=base.sources()
    for name in ('r13_finite_inventory.py','r13_inventory_contact.py','r13_inventory_impact.py'):
        result['files'][name]=hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
    return result


def snapshot(model,state):
    validate(model,state); digest=mechanical.world_hybrid.restart.digest
    raw={'version':1,'configuration':digest(asdict(model)),'sources':sources(),'state':asdict(state)}
    return {**raw,'integrity':digest(raw)}


def restore(model,payload):
    if not isinstance(payload,dict) or set(payload)!={'version','configuration','sources','state','integrity'}: raise EnergyError('invalid inventory snapshot envelope')
    digest=mechanical.world_hybrid.restart.digest; raw={k:v for k,v in payload.items() if k!='integrity'}
    if payload['version']!=1 or payload['integrity']!=digest(raw) or payload['sources']!=sources() or payload['configuration']!=digest(asdict(model)):
        raise EnergyError('inventory snapshot source/configuration/integrity mismatch')
    try:
        data=dict(payload['state']); material=dict(data.pop('material')); material['q']=tuple(material['q']); material['v']=tuple(material['v'])
        lower={k:tuple(v) for k,v in data.pop('lower').items()}; electric=base.base.electrical.State(**data.pop('electrical'))
        branches=base.topology.Branches(**data.pop('branches')); data['switch_events']=tuple(data['switch_events'])
        for key in ('rotor_angles','rotor_speeds'): data[key]=tuple(data[key])
        if data.get('limiter_trip_bracket') is not None: data['limiter_trip_bracket']=tuple(data['limiter_trip_bracket'])
        data['modes']=None if data['modes'] is None else tuple(data['modes'])
        data['events']=tuple({**x,'before':tuple(x['before']),'after':tuple(x['after'])} for x in data['events'])
        data['inventory_events']=tuple({**x,'contact_impulses':tuple(x['contact_impulses']),'normal_impulses':tuple(x['normal_impulses'])} for x in data['inventory_events'])
        state=State(mechanical.world.State(**material),mechanical.physical.LowerState(**lower),electrical=electric,branches=branches,**data)
        validate(model,state)
    except (TypeError,ValueError,KeyError) as exc: raise EnergyError('invalid inventory snapshot state') from exc
    return state
