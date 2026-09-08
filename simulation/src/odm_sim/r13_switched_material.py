"""Localized electrical topology events around the common material integrator.

Controls are constant within one requested interval. Event probes extend the
old smooth topology by at most the retained bracket, never resetting stores
without an explicit numerical ledger. Mechanical contact events remain owned.
"""
from dataclasses import dataclass, field, replace, asdict
import hashlib
from pathlib import Path
from . import r13_powered_material as base
from . import r13_power_topology as topology
from .stage12a2_energy_ports import EnergyError, finite


@dataclass(frozen=True)
class Model(base.Model):
    dump_release_voltage: float = 58.
    def __post_init__(self):
        super().__post_init__()
        finite(self.dump_release_voltage,'dump release voltage',positive=True)
        if self.dump_release_voltage>=self.circuit.dump_voltage: raise EnergyError('dump release must be below engagement')


@dataclass(frozen=True)
class State(base.State):
    branches: topology.Branches = field(default_factory=topology.Branches)
    switch_events: tuple = ()
    electrical_projection_work: float = 0.


def validate(model,state):
    base.validate(model,state); finite(state.electrical_projection_work,'electrical projection work')
    if state.branches.bms_open!=state.electrical.bms_open: raise EnergyError('duplicated BMS metadata disagree')
    previous=0.
    for event in state.switch_events:
        if set(event)!={'time','bracket_start','reason','before','after'}: raise EnergyError('unknown electrical event fields')
        for k in ('time','bracket_start'): finite(event[k],'electrical event time',nonnegative=True)
        if not previous<=event['bracket_start']<=event['time']<=state.material.time: raise EnergyError('invalid electrical event clock')
        if event['reason'] not in ('command_or_initial','bms_discharge','bms_charge','dump_engage','dump_release','diode_zero','diode_conduction'):
            raise EnergyError('unknown electrical event reason')
        for k in ('before','after'): topology.Branches(**event[k])
        previous=event['time']


def command(model,controls,branches,probe=False,inventory_probe=False):
    return base.Command(branches.duty,controls.contactor,branches.dump,branches.motor_mode,
                        None if controls.force_dump else model.dump_release_voltage,probe,inventory_probe)


def update(state,branches,reason,start):
    before=state.branches
    event={'time':state.material.time,'bracket_start':start,'reason':reason,'before':asdict(before),'after':asdict(branches)}
    return replace(state,branches=branches,electrical=replace(state.electrical,bms_open=branches.bms_open),
                   switch_events=(*state.switch_events,event))


def accounted(model,state): return base.accounted(model,state)-state.electrical_projection_work


def evaluate(model,state,controls=topology.Controls()):
    validate(model,state)
    return base.evaluate(model,state,command(model,controls,state.branches))


def step(model,state,dt,controls=topology.Controls(),event_tolerance=1e-10,*,_inventory_probe=False):
    validate(model,state); finite(dt,'switched interval',positive=True); finite(event_tolerance,'switch event tolerance',positive=True)
    if not isinstance(controls,topology.Controls): raise EnergyError('controls must be constant explicit topology controls within an interval')
    selected=topology.resolve(model.circuit,state.electrical,state.rotor_speeds[0],controls,state.branches,model.dump_release_voltage)
    if selected!=state.branches: state=update(state,selected,'command_or_initial',state.material.time)
    # Initial mismatch/overload opens at the current time, without an impulse.
    if model.limiter_link is not None and not state.limiter_tripped:
        try: base.evaluate(model,state,command(model,controls,state.branches,inventory_probe=_inventory_probe))
        except base.LimiterBoundary:
            state=replace(state,limiter_tripped=True,limiter_trip_bracket=(state.material.time,state.material.time))
    end=state.material.time+dt
    for _ in range(64):
        remaining=end-state.material.time
        if remaining<=0: validate(model,state); return state
        fixed=command(model,controls,state.branches,inventory_probe=_inventory_probe)
        try: return base.step(model,state,remaining,fixed,event_tolerance,_localization_probe=_inventory_probe)
        except (base.TopologyBoundary,base.LimiterBoundary) as failure:
            low=0.; high=remaining; last=failure
            for _ in range(60):
                if high-low<=min(event_tolerance,dt*1e-5): break
                middle=(low+high)/2
                try: base.step(model,state,middle,fixed,event_tolerance,_localization_probe=_inventory_probe); low=middle
                except (base.TopologyBoundary,base.LimiterBoundary) as found: high=middle; last=found
            # Smooth extension to the upper bracket selects the post-event side.
            # All stores are retained; only diode extinction projects tiny I.
            advanced=base.step(model,state,high,command(model,controls,state.branches,True,_inventory_probe),event_tolerance,_localization_probe=True)
            margins=topology.margins(model.circuit,advanced.electrical,advanced.rotor_speeds[0],controls,state.branches,model.dump_release_voltage)
            primary=None if isinstance(last,base.LimiterBoundary) else last.boundary
            if any(value<0 and name!=primary for name,value in margins.items()):
                raise EnergyError('unresolved simultaneous electrical/mechanical boundaries within event bracket')
            if isinstance(last,base.LimiterBoundary):
                state=replace(advanced,limiter_tripped=True,limiter_trip_bracket=(state.material.time+low,advanced.material.time))
                continue
            branches=topology.apply_boundary(state.branches,last.boundary)
            if last.boundary=='diode_zero':
                removed=.5*model.circuit.inductance*advanced.electrical.current**2
                advanced=replace(advanced,electrical=replace(advanced.electrical,current=0.),
                                 electrical_projection_work=advanced.electrical_projection_work-removed)
            advanced=replace(advanced,electrical=replace(advanced.electrical,bms_open=branches.bms_open))
            branches=topology.resolve(model.circuit,advanced.electrical,advanced.rotor_speeds[0],controls,branches,model.dump_release_voltage)
            if branches==state.branches and last.boundary!='diode_zero': raise EnergyError('electrical boundary did not resolve its topology')
            state=update(advanced,branches,last.boundary,state.material.time+low)
    raise EnergyError('electrical transition budget exhausted')


def sources():
    result=base.sources()
    for name in ('r13_switched_material.py','r13_power_topology.py'):
        result['files'][name]=hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
    return result


def snapshot(model,state):
    validate(model,state)
    digest=base.mechanical.world_hybrid.restart.digest
    raw={'version':1,'configuration':digest(asdict(model)),'sources':sources(),'state':asdict(state)}
    return {**raw,'integrity':digest(raw)}


def restore(model,payload):
    if not isinstance(payload,dict) or set(payload)!={'version','configuration','sources','state','integrity'}: raise EnergyError('invalid switched snapshot envelope')
    digest=base.mechanical.world_hybrid.restart.digest; raw={k:v for k,v in payload.items() if k!='integrity'}
    try: integrity=digest(raw)
    except (TypeError,ValueError) as exc: raise EnergyError('invalid switched snapshot encoding') from exc
    if payload['version']!=1 or payload['integrity']!=integrity or payload['sources']!=sources() or payload['configuration']!=digest(asdict(model)):
        raise EnergyError('switched snapshot configuration/source/integrity mismatch')
    try:
        data=dict(payload['state']); material=dict(data.pop('material')); material['q']=tuple(material['q']); material['v']=tuple(material['v'])
        lower={k:tuple(v) for k,v in data.pop('lower').items()}; electric=base.electrical.State(**data.pop('electrical'))
        branches=topology.Branches(**data.pop('branches')); data['switch_events']=tuple(data['switch_events'])
        for key in ('rotor_angles','rotor_speeds'): data[key]=tuple(data[key])
        if data.get('limiter_trip_bracket') is not None: data['limiter_trip_bracket']=tuple(data['limiter_trip_bracket'])
        data['modes']=None if data['modes'] is None else tuple(data['modes'])
        data['events']=tuple({**x,'before':tuple(x['before']),'after':tuple(x['after'])} for x in data['events'])
        result=State(base.mechanical.world.State(**material),base.mechanical.physical.LowerState(**lower),electrical=electric,branches=branches,**data)
        validate(model,result)
    except (TypeError,ValueError,KeyError) as exc: raise EnergyError('invalid switched snapshot state') from exc
    return result
