"""Owned articulated/material/rotor evolution with localized Coulomb events.

One time and one RK stage state feed the joint, storage, material and contact
force solve. This is still separate from the electrical/supported runtime seal.
"""
from dataclasses import dataclass, replace, asdict
from pathlib import Path
import hashlib
import sys
import numpy as np
from . import r13_articulated_material as physical
from . import r13_world_hybrid as world_hybrid
from . import r13_inventory_limits as inventory
from .r13_hybrid_traction import Transition
from .stage12a2_energy_ports import EnergyError, finite
world=physical.world
chain=world.chain


@dataclass(frozen=True)
class Model:
    material: chain.Model
    body: object
    contact: object
    rotors: tuple = ()
    dry_links: tuple = ()
    receiver: physical.boundary.ReceiverSpring | None = None
    pads: tuple = ()
    inventory_limits: inventory.Limits | None = None
    def __post_init__(self):
        if self.receiver is not None and not isinstance(self.receiver,physical.boundary.ReceiverSpring): raise EnergyError('invalid receiver boundary')
        if not isinstance(self.pads,tuple) or any(not isinstance(p,physical.boundary.Pad) for p in self.pads): raise EnergyError('invalid pad boundaries')
        if self.inventory_limits is not None:
            if not isinstance(self.inventory_limits,inventory.Limits) or self.inventory_limits.maximum>=min(self.material.storage.capacity,self.material.cable.length):
                raise EnergyError('inventory reserve stops must stay inside geometric capacity')
        if not isinstance(self.body,physical.Body): object.__setattr__(self,'body',physical.Body.from_scenario(self.body))
        size=chain.coordinate_count(self.material)+6+len(self.rotors)
        if self.contact.order+1+len(self.dry_links)>16: raise EnergyError('too many assembled scalar contacts')
        physical.assembly.dry_incidence(size,self.dry_links)
        owned={14,16,*range(size-len(self.rotors),size)}
        if any(x.first not in owned or x.second not in owned for x in self.dry_links):
            raise EnergyError('assembled dry torque links require owned relative rotor coordinates')
        axes={14:(0.,0.,1.),16:(0.,0.,1.),**{size-len(self.rotors)+i:r.axis_local for i,r in enumerate(self.rotors)}}
        if any(np.linalg.norm(np.array(axes[x.first])-axes[x.second])>1e-12 for x in self.dry_links):
            raise EnergyError('direct dry clutch links require aligned rotor axes')


@dataclass(frozen=True)
class State:
    material: world.State
    lower: physical.LowerState
    rotor_angles: tuple = ()
    rotor_speeds: tuple = ()
    friction_heat: float = 0.
    joint_heat: float = 0.
    static_work: float = 0.
    projection_work: float = 0.
    modes: tuple | None = None
    events: tuple = ()
    boundary_heat: float = 0.
    inventory_mode: str = 'free'


def validate(model,state,*,_stage=False):
    world.local_view(model.material,state.material)
    if len(state.rotor_angles)!=len(model.rotors) or len(state.rotor_speeds)!=len(model.rotors): raise EnergyError('assembled rotor state ownership mismatch')
    for x in (*state.rotor_angles,*state.rotor_speeds,state.friction_heat,state.joint_heat,state.static_work,state.projection_work): finite(x,'assembled hybrid state')
    if state.friction_heat<-1e-12 or state.joint_heat<0: raise EnergyError('negative assembled physical heat')
    finite(state.boundary_heat,'boundary heat',nonnegative=True)
    if state.inventory_mode not in ('free','empty','full'): raise EnergyError('invalid inventory mode')
    if state.inventory_mode!='free':
        if model.inventory_limits is None: raise EnergyError('held inventory lacks configured stop')
        if abs(state.material.q[16]-model.inventory_limits.value(state.inventory_mode))>1e-8 or abs(state.material.v[15])>1e-8:
            raise EnergyError('held inventory position/velocity drift')
    if state.modes is not None and (len(state.modes)!=model.contact.order+1+len(model.dry_links) or any(type(x) is not int or x not in (-1,0,1,2) for x in state.modes)):
        raise EnergyError('invalid assembled mode state')
    # A localized contact bracket can straddle an unfinished internal RK state.
    # Completed entry/return/snapshot states retain the strict history check.
    if _stage: return
    # Reuse event-history validation without reconstructing any saved state.
    lm,ls,_,_=world.local_view(model.material,state.material)
    probe=world_hybrid.hybrid.State(ls,state.friction_heat,state.projection_work,state.static_work,state.modes,state.events)
    world_hybrid.restart.validate(lm,probe,model.contact,model.contact.order+1+len(model.dry_links))


def evaluate(model,state,inputs=None,selected=None,known_zero=(),exclude=(),*,_stage=False,_inventory_probe=False):
    if model.inventory_limits is not None and state.inventory_mode=='free' and not _inventory_probe:
        side=inventory.crossing(model.inventory_limits,state.material.q[16],state.material.v[15])
        if side is not None: raise inventory.Crossing(side)
    supplied={} if inputs is None else (inputs(state) if callable(inputs) else inputs)
    if not isinstance(supplied,dict) or set(supplied)-{'force','lower_force','lower_torque','torques'}:
        raise EnergyError('assembled input must contain physical forces and relative torques only')
    supplied={**supplied}; supplied.setdefault('torques',(0.,)*len(model.rotors))
    row=physical.evaluate(model.material,state.material,state.lower,model.body,model.contact,selected,known_zero,exclude,
                             rotors=model.rotors,speeds=state.rotor_speeds,dry_links=model.dry_links,receiver=model.receiver,pads=model.pads,inventory_mode=state.inventory_mode,**supplied)
    if state.inventory_mode!='free' and not _inventory_probe:
        direction=1. if state.inventory_mode=='empty' else -1.
        if direction*row['inventory_reaction'] < -1e-9: raise inventory.Release(state.inventory_mode)
    return row


def accounted(model,state):
    raw=physical.assemble(model.material,state.material,state.lower,model.body,rotors=model.rotors,speeds=state.rotor_speeds,torques=(0.,)*len(model.rotors),receiver=model.receiver,pads=model.pads,inventory_mode=state.inventory_mode)
    return raw['energy']+state.friction_heat+state.joint_heat+state.boundary_heat-state.material.work-state.material.constraint_work-state.static_work-state.projection_work


def packed(state):
    lower=state.lower
    return np.array((*state.material.q,*state.material.v,*lower.position,*lower.quaternion,*lower.velocity,*lower.omega,
                     *state.rotor_angles,*state.rotor_speeds,state.material.work,state.material.constraint_work,state.friction_heat,state.joint_heat,state.static_work,state.boundary_heat))


def boundary_timestep(model,state,row,dt):
    """Conservative explicit spring/damper guard using unconstrained mobility."""
    if model.receiver is None and not model.pads: return
    inverse=row['inverse']; frequency2=0.; decay=0.
    if model.receiver is not None:
        mobility=float(np.linalg.eigvalsh(inverse[6:9,6:9])[-1])
        frequency2+=model.receiver.stiffness*mobility; decay+=model.receiver.damping*mobility
    n=len(state.material.v)
    for pad,port in zip(model.pads,row['boundary']['pads']):
        arm=np.array(world.body.rotate(state.lower.quaternion,pad.local_point)); normal=np.array(pad.normal)
        j=np.zeros(len(inverse)); j[n:n+3]=normal; j[n+3:n+6]=np.cross(arm,normal)
        mobility=float(j@inverse@j)
        speed=float(-normal@(np.array(state.lower.velocity)+np.cross(state.lower.omega,arm)))
        frequency2+=(pad.stiffness+pad.closing_damping*max(0.,speed))*mobility
        decay+=pad.closing_damping*port['penetration']*mobility
    if dt*np.sqrt(max(0.,frequency2))>.05 or dt*decay>.1: raise EnergyError('unresolved boundary spring/damper timestep')


def unpacked(model,template,z,time):
    nq=len(template.material.q); nv=len(template.material.v); nr=len(model.rotors); k=nq+nv
    q=z[:nq].copy(); q[9:13]=world.body.quat_normalize(tuple(q[9:13])); low=z[k:k+13].copy(); low[3:7]=world.body.quat_normalize(tuple(low[3:7]))
    material=world.State(tuple(map(float,q)),tuple(map(float,z[nq:k])),time,float(z[-6]),float(z[-5]))
    lower=physical.LowerState(tuple(map(float,low[:3])),tuple(map(float,low[3:7])),tuple(map(float,low[7:10])),tuple(map(float,low[10:13])))
    return replace(template,material=material,lower=lower,rotor_angles=tuple(map(float,z[k+13:k+13+nr])),rotor_speeds=tuple(map(float,z[k+13+nr:k+13+2*nr])),
                   friction_heat=float(z[-4]),joint_heat=float(z[-3]),static_work=float(z[-2]),boundary_heat=float(z[-1]))


def trial(model,state,dt,inputs):
    y=packed(state); nv=len(state.material.v)
    def rhs(z,f):
        current=unpacked(model,state,z,state.material.time+f*dt); row=evaluate(model,current,inputs,selected=state.modes); a=row['acceleration']
        boundary_timestep(model,current,row,dt)
        material_qdot=np.r_[current.material.v[:9],world.body.quat_derivative_world(current.material.q[9:13],current.material.v[9:12]),current.material.v[12:]]
        lower_qdot=(*current.lower.velocity,*world.body.quat_derivative_world(current.lower.quaternion,current.lower.omega))
        return np.r_[material_qdot,a[:nv],lower_qdot,a[nv:nv+6],current.rotor_speeds,a[nv+6:],
                     row['external_power'],row['constraint_power'],row['friction_power_loss'],row['joint_heat_power'],row['static_power'],row['boundary_heat_power']]
    k1=rhs(y,0); k2=rhs(y+dt*k1/2,.5); k3=rhs(y+dt*k2/2,.5); k4=rhs(y+dt*k3,1)
    result=unpacked(model,state,y+dt*(k1+2*k2+2*k3+k4)/6,state.material.time+dt)
    evaluate(model,result,inputs,selected=state.modes)
    return result


def project(model,state,indices):
    if not indices: return state
    raw=physical.assemble(model.material,state.material,state.lower,model.body,rotors=model.rotors,speeds=state.rotor_speeds,torques=(0.,)*len(model.rotors),receiver=model.receiver,pads=model.pads,inventory_mode=state.inventory_mode)
    lm,ls,r,_=world.local_view(model.material,state.material)
    local=world_hybrid.hybrid.incidence(lm,np.array(ls.q),model.contact)
    n=len(state.material.v); j=np.zeros((len(raw['velocity']),local.shape[1])); j[:n]=world.velocity_transform(model.material,r).T@local
    if model.dry_links: j=np.column_stack((j,physical.assembly.dry_incidence(len(raw['velocity']),model.dry_links)))
    columns=j[:,list(indices)]; p=raw['mobility']; v=raw['velocity']; before=.5*v@raw['mass']@v
    v=v-p@columns@np.linalg.lstsq(columns.T@p@columns,columns.T@v,rcond=1e-12)[0]
    lower=replace(state.lower,velocity=tuple(map(float,v[n:n+3])),omega=tuple(map(float,v[n+3:n+6])))
    return replace(state,material=replace(state.material,v=tuple(map(float,v[:n]))),lower=lower,rotor_speeds=tuple(map(float,v[n+6:])),
                   projection_work=state.projection_work+float(.5*v@raw['mass']@v-before))


def step(model,state,dt,inputs=None,event_tolerance=1e-10,*,kernel=None):
    engine=sys.modules[__name__] if kernel is None else kernel
    engine.validate(model,state); finite(dt,'assembled timestep',positive=True); finite(event_tolerance,'assembled event tolerance',positive=True)
    _,local,_,_=world.local_view(model.material,state.material)
    if (kernel is None or getattr(model,'adaptive',None) is None) and dt*np.sqrt(model.material.cable.ea/model.material.cable.density)>.05*chain.minimum_interval(model.material,local.q): raise EnergyError('unresolved assembled material wave timestep')
    zeros=() if state.modes is None else tuple(k for k,mode in enumerate(state.modes) if mode==0)
    chosen=engine.evaluate(model,state,inputs,known_zero=zeros)['modes']
    if state.modes is not None and chosen!=state.modes:
        event={'time':state.material.time,'bracket_end':state.material.time,'reason':'interval_reselection','before':state.modes,'after':chosen}
        state=replace(state,events=(*state.events,event))
    state=replace(state,modes=chosen); end=state.material.time+dt
    for _ in range(64):
        remaining=end-state.material.time
        if remaining<=0: return state
        try:
            accepted=engine.trial(model,state,remaining,inputs)
            return engine.project(model,accepted,tuple(k for k,mode in enumerate(state.modes) if mode==0))
        except Transition as failure:
            low=0.; high=remaining; accepted=state; last=failure
            for _ in range(60):
                if high-low<=min(event_tolerance,dt*1e-5): break
                middle=(low+high)/2
                try: accepted=engine.trial(model,state,middle,inputs); low=middle
                except Transition as found: high=middle; last=found
            old=state.modes; zeros=set(k for k,mode in enumerate(old) if mode==0)
            if last.reason=='zero_slip': zeros.update(last.indices)
            accepted=engine.project(model,accepted,tuple(sorted(zeros)))
            chosen=engine.evaluate(model,accepted,inputs,known_zero=tuple(sorted(zeros)),exclude=(old,) if last.reason!='zero_slip' else (),_stage=True)['modes']
            if chosen==old and low<=event_tolerance: raise EnergyError('unresolved zero-time assembled contact transition')
            event={'time':accepted.material.time,'bracket_end':state.material.time+high,'reason':last.reason,'before':old,'after':chosen}
            state=replace(accepted,modes=chosen,events=(*state.events,event))
    raise EnergyError('assembled hybrid transition budget exhausted')


BODY_FIELDS=('lower_mass_kg','upper_mass_kg','lower_inertia_local_kg_m2','upper_inertia_local_kg_m2','lower_com_to_joint_local_m','joint_to_upper_com_local_m',
             'gravity_m_per_s2','joint_stiffness_local_n_m_per_rad','joint_damping_local_n_m_s_per_rad','joint_limit_local_rad',
             'joint_limit_stiffness_local_n_m_per_rad','joint_limit_damping_local_n_m_s_per_rad','baumgarte_frequency_rad_per_s','baumgarte_damping_ratio')


def configuration(model):
    return {'material':asdict(model.material),'body':{k:getattr(model.body,k) for k in BODY_FIELDS},'contact':asdict(model.contact),'rotors':[asdict(r) for r in model.rotors],'dry_links':[asdict(x) for x in model.dry_links],
            'receiver':None if model.receiver is None else asdict(model.receiver),'pads':[asdict(p) for p in model.pads],
            'inventory_limits':None if model.inventory_limits is None else asdict(model.inventory_limits)}


def sources():
    result=world_hybrid.sources()
    for name in ('r13_articulated_hybrid.py','r13_articulated_material.py','r13_common_assembly.py','r13_support_boundary.py','r13_inventory_limits.py'):
        result['files'][name]=hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
    return result


def snapshot(model,state):
    validate(model,state)
    raw={'version':1,'configuration':world_hybrid.restart.digest(configuration(model)),'sources':sources(),'state':asdict(state)}
    return {**raw,'integrity':world_hybrid.restart.digest(raw)}


def restore(model,payload):
    if not isinstance(payload,dict) or set(payload)!=set(('version','configuration','sources','state','integrity')): raise EnergyError('invalid assembled snapshot envelope')
    raw={k:v for k,v in payload.items() if k!='integrity'}
    try: integrity=world_hybrid.restart.digest(raw)
    except (TypeError,ValueError) as exc: raise EnergyError('invalid assembled snapshot encoding') from exc
    if payload['version']!=1 or payload['integrity']!=integrity or payload['configuration']!=world_hybrid.restart.digest(configuration(model)) or payload['sources']!=sources():
        raise EnergyError('assembled snapshot integrity/configuration/source mismatch')
    try:
        data=dict(payload['state']); material=dict(data.pop('material')); material['q']=tuple(material['q']); material['v']=tuple(material['v'])
        lower={k:tuple(v) for k,v in data.pop('lower').items()}
        for key in ('rotor_angles','rotor_speeds'): data[key]=tuple(data[key])
        data['modes']=None if data['modes'] is None else tuple(data['modes'])
        data['events']=tuple({**e,'before':tuple(e['before']),'after':tuple(e['after'])} for e in data['events'])
        result=State(world.State(**material),physical.LowerState(**lower),**data); validate(model,result)
    except (TypeError,ValueError,KeyError) as exc: raise EnergyError('invalid assembled snapshot state') from exc
    return result
