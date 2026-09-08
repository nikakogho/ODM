"""R13.a shared-stage articulated body / spatial cable force integration.

This is an integration substep, not the complete R13 drive/storage seal.
Cable material is fixed in this first bridge. Connectors own their elastic
energy, cable nodes own their mass, and the body receives opposite wrenches.
"""
from dataclasses import dataclass, replace
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from . import stage08a_multibody_3d as body
from . import r11_spatial_cable as cable
from . import r12_subcycling as subcycling
from . import r13_rotor_carrier as rotor
from .stage12a2_energy_ports import finite, EnergyError
from . import stage12a_shared_timeline as serialization


@dataclass(frozen=True)
class Connector:
    endpoint: int = 0
    segment: str = 'upper'
    local: tuple = (0.,0.,0.)
    stiffness: float = 1000.
    damping: float = 1.
    rest_length: float = .01

    def __post_init__(self):
        if self.endpoint not in (0,-1) or self.segment not in ('lower','upper'): raise EnergyError('invalid connector ownership')
        if len(self.local)!=3: raise EnergyError('connector requires 3D local point')
        for x in self.local: finite(x,'connector coordinate')
        finite(self.stiffness,'connector stiffness',positive=True)
        finite(self.damping,'connector damping',nonnegative=True)
        finite(self.rest_length,'connector rest length',nonnegative=True)


@dataclass(frozen=True)
class MountedGuide:
    guide: cable.Guide
    segment: str = 'upper'
    def __post_init__(self):
        if self.segment not in ('lower','upper'): raise EnergyError('invalid guide mount')
        if any(self.guide.velocity) or any(self.guide.angular_velocity): raise EnergyError('mounted guide motion must come from body state')


@dataclass(frozen=True)
class Model:
    body: body.Scenario
    cable: cable.Model
    connectors: tuple = ()
    mounted_guides: tuple = ()
    gravity_enabled: bool = True
    rotors: tuple = ()

    def __post_init__(self):
        if type(self.gravity_enabled) is not bool: raise EnergyError('invalid gravity switch')
        if len({c.endpoint for c in self.connectors})!=len(self.connectors): raise EnergyError('duplicate endpoint connector')
        if any(self.cable.pinned[0 if c.endpoint==0 else 1] for c in self.connectors): raise EnergyError('connector endpoint cannot also be pinned')
        expected=(0.,-self.body.gravity_m_per_s2,0.) if self.gravity_enabled else (0.,0.,0.)
        if self.cable.gravity!=expected: raise EnergyError('body and cable gravity disagree')


@dataclass(frozen=True)
class State:
    body: tuple
    cable: cable.State
    connector_heat: float = 0.
    body_heat: float = 0.
    constraint_work: float = 0.
    rotor_angles: tuple = ()
    rotor_speeds: tuple = ()
    rotor_work: float = 0.


def frame(kin,segment,local):
    suffix='l' if segment=='lower' else 'u'
    arm=np.asarray(body.rotate(kin['q'+suffix],local))
    return np.asarray(kin['p'+suffix])+arm,np.asarray(kin['v'+suffix])+np.cross(kin['w'+suffix],arm),arm,suffix


def evaluate(model,state,rotor_torques=None):
    if len(state.body)!=26: raise EnergyError('body requires 26 states')
    if rotor_torques is None: rotor_torques=(0.,)*len(model.rotors)
    port_diagnostics={}
    if callable(rotor_torques):
        supplied=rotor_torques(state)
        if isinstance(supplied,dict):
            rotor_torques=supplied['torques']; port_diagnostics={k:v for k,v in supplied.items() if k!='torques'}
        else: rotor_torques=supplied
    if len(state.rotor_angles)!=len(model.rotors) or len(state.rotor_speeds)!=len(model.rotors): raise EnergyError('rotor state count mismatch')
    for value in (*state.body,*state.rotor_angles,*state.rotor_speeds,*rotor_torques,state.rotor_work,state.connector_heat,state.body_heat,state.constraint_work): finite(value,'coupled state')
    if min(state.connector_heat,state.body_heat)<0: raise EnergyError('negative physical heat')
    kin=body._kinematics(model.body,state.body)
    forces={'l':np.zeros(3),'u':np.zeros(3)}; torques={'l':np.zeros(3),'u':np.zeros(3)}
    endpoints=np.zeros((2,3)); connector_energy=connector_loss=connector_power=0.
    for connector in model.connectors:
        point,velocity,arm,suffix=frame(kin,connector.segment,connector.local)
        node=connector.endpoint; delta=np.asarray(state.cable.positions[node])-point; length=float(np.linalg.norm(delta))
        if length<=1e-12: raise EnergyError('undefined connector direction')
        normal=delta/length; extension=max(0.,length-connector.rest_length)
        rate=float((np.asarray(state.cable.velocities[node])-velocity)@normal)
        spring=connector.stiffness*extension
        tension=max(0.,spring+connector.damping*rate) if extension else 0.
        force=tension*normal; forces[suffix]+=force; torques[suffix]+=np.cross(arm,force)
        endpoints[0 if node==0 else 1]-=force
        connector_energy+=.5*connector.stiffness*extension**2
        connector_loss+=(tension-spring)*rate
        connector_power+=float(force@velocity-force@np.asarray(state.cable.velocities[node]))
    guides=[]
    for guide in model.cable.guides:
        center,axis=guide.pose(state.cable.time)
        guides.append(replace(guide,center=tuple(map(float,center)),axis=tuple(map(float,axis))))
    for mount in model.mounted_guides:
        point,velocity,arm,suffix=frame(kin,mount.segment,mount.guide.center)
        axis=body.rotate(kin['q'+suffix],mount.guide.axis)
        guides.append(replace(mount.guide,center=tuple(map(float,point)),axis=axis,
                              velocity=tuple(map(float,velocity)),angular_velocity=kin['w'+suffix]))
    instantaneous=replace(model.cable,guides=tuple(guides)); instantaneous_state=replace(state.cable,time=0.)
    row=cable.base.evaluate(instantaneous,instantaneous_state,end_forces=tuple(map(tuple,endpoints)))
    extras=instantaneous.additional_terms(instantaneous_state)
    mounted_power=0.
    for mount,wrench in zip(model.mounted_guides,extras['guide_wrenches'][len(model.cable.guides):]):
        point,velocity,arm,suffix=frame(kin,mount.segment,mount.guide.center)
        f=np.asarray(wrench['force_on_guide']); moment=np.asarray(wrench['moment_on_guide'])
        forces[suffix]+=f; torques[suffix]+=moment+np.cross(arm,f)
        mounted_power+=float(f@velocity+moment@kin['w'+suffix])
    result,spin_rates,rotor_energy=rotor.body_derivative(model.body,state.body,model.rotors,state.rotor_speeds,rotor_torques,
                               lower_force_n=tuple(forces['l']),upper_force_n=tuple(forces['u']),
                               lower_torque_n_m=tuple(torques['l']),upper_torque_n_m=tuple(torques['u']),gravity_enabled=model.gravity_enabled)
    body_energy=0.
    for suffix,mass,inertia in (('l',model.body.lower_mass_kg,model.body.lower_inertia_local_kg_m2),('u',model.body.upper_mass_kg,model.body.upper_inertia_local_kg_m2)):
        velocity=kin['v'+suffix]; omega=kin['w'+suffix]
        body_energy+=.5*mass*body.dot(velocity,velocity)+.5*body.dot(omega,body.mat_vec(body.diagonal_world(kin['q'+suffix],inertia),omega))
        if model.gravity_enabled: body_energy+=mass*model.body.gravity_m_per_s2*kin['p'+suffix][1]
    relative=body._relative_rotation(model.body,state.body)
    for i in range(3):
        body_energy+=.5*model.body.joint_stiffness_local_n_m_per_rad[i]*relative[i]**2
        body_energy+=.5*model.body.joint_limit_stiffness_local_n_m_per_rad[i]*max(0.,abs(relative[i])-model.body.joint_limit_local_rad[i])**2
    return {'body':result,'cable':row,'energy':body_energy+row['energy']+connector_energy+rotor_energy,
            'spin_rates':spin_rates,'rotor_power':float(np.dot(rotor_torques,state.rotor_speeds)),
            'port_diagnostics':port_diagnostics,
            'connector_loss':connector_loss,'connector_power':connector_power,'mounted_guide_power':mounted_power,
            'body_forces':forces,'body_torques':torques,'connector_energy':connector_energy}


def step(model,state,dt,*,rotor_torques=None,return_stages=False):
    finite(dt,'coupled timestep',positive=True)
    if dt>evaluate(model,state)['cable']['extra_dt_limit']: raise EnergyError('unresolved mounted-guide timestep')
    if dt>subcycling.limit(model.cable,state.cable): raise EnergyError('unresolved cable timestep')
    h=(state.cable.b-state.cable.a)/model.cable.cells; endpoint_mass=model.cable.rho*h/2
    for connector in model.connectors:
        limit=min(.1*math.sqrt(endpoint_mass/connector.stiffness),.1*endpoint_mass/max(connector.damping,1e-30))
        if dt>limit: raise EnergyError('unresolved connector timestep')
    dim=3*(model.cable.cells+1); count=len(model.rotors); offset=26+2*count
    y=np.concatenate((state.body,state.rotor_angles,state.rotor_speeds,np.asarray(state.cable.positions).ravel(),np.asarray(state.cable.velocities).ravel(),
                      (state.cable.heat,state.cable.work,*state.cable.impulse,*state.cable.angular_impulse,state.connector_heat,state.body_heat,state.constraint_work,state.rotor_work)))
    def unpack(z,fraction):
        c=replace(state.cable,time=state.cable.time+dt*fraction,
                  positions=tuple(tuple(map(float,p)) for p in z[offset:offset+dim].reshape(-1,3)),
                  velocities=tuple(tuple(map(float,v)) for v in z[offset+dim:offset+2*dim].reshape(-1,3)),
                  heat=float(z[-12]),work=float(z[-11]),impulse=tuple(map(float,z[-10:-7])),angular_impulse=tuple(map(float,z[-7:-4])))
        return State(tuple(map(float,z[:26])),c,float(z[-4]),float(z[-3]),float(z[-2]),
                     tuple(map(float,z[26:26+count])),tuple(map(float,z[26+count:offset])),float(z[-1]))
    stages=[]
    def derivative(z,fraction):
        temporary=unpack(z,fraction); r=evaluate(model,temporary,rotor_torques); c=r['cable']; b=r['body']
        stages.append(r)
        return np.concatenate((b.derivative,temporary.rotor_speeds,r['spin_rates'],c['position_rate'].ravel(),c['acceleration'].ravel(),
                               (c['loss'],c['work'],*c['impulse_rate'],*c['angular_impulse_rate'],r['connector_loss'],b.joint_damping_power_w,b.constraint_power_w,r['rotor_power'])))
    k1=derivative(y,0.); k2=derivative(y+dt*k1/2,.5); k3=derivative(y+dt*k2/2,.5); k4=derivative(y+dt*k3,1.)
    result=unpack(y+dt*(k1+2*k2+2*k3+k4)/6,1.)
    result=replace(result,body=body._normalize_state(result.body)); evaluate(model,result)
    return (result,stages) if return_stages else result


def source_manifest():
    root=Path(__file__).parent
    return {name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in
            ('r13_body_cable.py','r13_rotor_carrier.py','r11_spatial_cable.py','r10_planar_cable.py','r12_subcycling.py','stage08a_multibody_3d.py','stage12a_shared_timeline.py')}


def snapshot(model,state):
    evaluate(model,state)
    doc={'kind':'R13A_BODY_CABLE','version':2,'hardware_predictive':False,'motion_authorized':False,
         'configuration':serialization.digest(serialization.plain(model)),
         'sources':source_manifest(),'state':serialization.plain(state)}
    doc['integrity']=serialization.digest(doc)
    return doc


def restore(model,document):
    doc=json.loads(json.dumps(document,allow_nan=False))
    integrity=doc.pop('integrity',None)
    if serialization.digest(doc)!=integrity: raise EnergyError('snapshot integrity mismatch')
    if set(doc)!={'kind','version','hardware_predictive','motion_authorized','configuration','sources','state'}: raise EnergyError('snapshot schema mismatch')
    if doc['kind']!='R13A_BODY_CABLE' or doc['version']!=2 or doc['hardware_predictive'] is not False or doc['motion_authorized'] is not False:
        raise EnergyError('invalid simulation-only snapshot')
    if doc['configuration']!=serialization.digest(serialization.plain(model)) or doc['sources']!=source_manifest(): raise EnergyError('stale configuration or source')
    try:
        values=doc['state']; c=dict(values['cable'])
        for key in ('positions','velocities'): c[key]=tuple(tuple(row) for row in c[key])
        for key in ('impulse','angular_impulse'): c[key]=tuple(c[key])
        state=State(tuple(values['body']),cable.State(**c),values['connector_heat'],values['body_heat'],values['constraint_work'],
                    tuple(values['rotor_angles']),tuple(values['rotor_speeds']),values['rotor_work'])
    except (KeyError,TypeError,ValueError) as exc: raise EnergyError('incomplete coupled state') from exc
    if snapshot(model,state)!=document: raise EnergyError('noncanonical or extra coupled state')
    return state
