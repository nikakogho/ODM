"""Instantaneous articulated-body/material common force balance.

The material carrier is the upper body's COM frame. Body base inertias exclude
additional explicit rotors. This is not yet a supported trajectory integrator.
"""
from dataclasses import dataclass, fields
import numpy as np
from . import r13_common_assembly as assembly
from . import r13_support_boundary as boundary
from .stage12a2_energy_ports import finite, EnergyError
world=assembly.world
b=world.body


@dataclass(frozen=True)
class Body:
    """Only force-kernel parameters; no historical scenario-file restrictions."""
    lower_mass_kg: float
    upper_mass_kg: float
    lower_inertia_local_kg_m2: tuple
    upper_inertia_local_kg_m2: tuple
    lower_com_to_joint_local_m: tuple
    joint_to_upper_com_local_m: tuple
    gravity_m_per_s2: float
    joint_stiffness_local_n_m_per_rad: tuple
    joint_damping_local_n_m_s_per_rad: tuple
    joint_limit_local_rad: tuple
    joint_limit_stiffness_local_n_m_per_rad: tuple
    joint_limit_damping_local_n_m_s_per_rad: tuple
    baumgarte_frequency_rad_per_s: float
    baumgarte_damping_ratio: float
    def __post_init__(self):
        for name in ('lower_mass_kg','upper_mass_kg'): finite(getattr(self,name),name,positive=True)
        for name in ('gravity_m_per_s2','baumgarte_frequency_rad_per_s','baumgarte_damping_ratio'): finite(getattr(self,name),name,nonnegative=True)
        for item in fields(self):
            value=getattr(self,item.name)
            if isinstance(value,tuple):
                if len(value)!=3: raise EnergyError('body parameter needs three components')
                positive='inertia' in item.name or item.name=='joint_limit_local_rad'
                nonnegative='stiffness' in item.name or 'damping' in item.name
                for x in value: finite(x,item.name,positive=positive,nonnegative=nonnegative)
            elif item.name not in ('lower_mass_kg','upper_mass_kg','gravity_m_per_s2','baumgarte_frequency_rad_per_s','baumgarte_damping_ratio'):
                raise EnergyError('body vector parameters must be tuples')
    @classmethod
    def from_scenario(cls,scenario): return cls(**{item.name:getattr(scenario,item.name) for item in fields(cls)})


@dataclass(frozen=True)
class LowerState:
    position: tuple
    quaternion: tuple
    velocity: tuple
    omega: tuple
    def __post_init__(self):
        if tuple(map(len,(self.position,self.quaternion,self.velocity,self.omega)))!=(3,4,3,3): raise EnergyError('lower-body state dimensions')
        for x in (*self.position,*self.quaternion,*self.velocity,*self.omega): finite(x,'lower-body state')
        if abs(np.linalg.norm(self.quaternion)-1)>1e-10: raise EnergyError('lower-body quaternion must be unit')


def assemble(model,state,lower,scenario,force=None,lower_force=(0.,0.,0.),lower_torque=(0.,0.,0.),rotors=(),speeds=(),torques=(),receiver=None,pads=(),inventory_mode='free'):
    if model.cable.carrier_mass!=scenario.upper_mass_kg or model.cable.carrier_inertia!=scenario.upper_inertia_local_kg_m2:
        raise EnergyError('upper-body mass/base-inertia ownership mismatch')
    if tuple(model.cable.gravity)!=(0.,-scenario.gravity_m_per_s2,0.): raise EnergyError('one common gravity field required')
    for x in (*lower_force,*lower_torque): finite(x,'lower-body external wrench')
    if len(lower_force)!=3 or len(lower_torque)!=3: raise EnergyError('lower-body external wrench dimension')
    raw=world.evaluate(model,state,force,check_contact=False); n=len(state.v)
    tensor=np.asarray(b.diagonal_world(lower.quaternion,scenario.lower_inertia_local_kg_m2)); mass= scenario.lower_mass_kg
    matrix=np.zeros((n+6,n+6)); matrix[:n,:n]=raw['mass']; matrix[n:n+3,n:n+3]=mass*np.eye(3); matrix[n+3:,n+3:]=tensor
    rhs=np.r_[raw['unconstrained_rhs'],mass*np.array(model.cable.gravity)+lower_force,np.asarray(lower_torque)-np.cross(lower.omega,tensor@lower.omega)]
    relative,_,joint_torque,loss=b._joint_rotation(scenario,lower.quaternion,state.q[9:13],lower.omega,state.v[9:12]); joint_torque=np.array(joint_torque)
    rhs[9:12]+=joint_torque; rhs[n+3:]-=joint_torque
    velocity=np.r_[state.v,lower.velocity,lower.omega]
    added=assembly.add_rotors(matrix,rhs,velocity,state.q[9:13],rotors,speeds,torques)
    support=boundary.evaluate(state,lower,receiver,pads)
    added['rhs'][6:9]+=support['endpoint_force']
    added['rhs'][n:n+3]+=support['lower_force']; added['rhs'][n+3:n+6]+=support['lower_torque']
    c=np.pad(raw['constraint'],((0,0),(0,6+len(rotors))))
    first_arm=np.array(b.rotate(lower.quaternion,scenario.lower_com_to_joint_local_m))
    second_arm=np.array(b.rotate(state.q[9:13],tuple(-x for x in scenario.joint_to_upper_com_local_m)))
    gap=np.array(lower.position)+first_arm-np.array(state.q[3:6])-second_arm
    speed=np.array(lower.velocity)+np.cross(lower.omega,first_arm)-np.array(state.v[3:6])-np.cross(state.v[9:12],second_arm)
    joint,target=assembly.ball_joint(len(added['velocity']),n,n+3,3,9,first_arm,second_arm,lower.omega,state.v[9:12],gap,speed,scenario.baumgarte_frequency_rad_per_s,scenario.baumgarte_damping_ratio)
    combined=np.vstack((c,joint)); targets=np.r_[raw['constraint_target'],target]
    if inventory_mode not in ('free','empty','full'): raise EnergyError('invalid assembled inventory mode')
    if inventory_mode!='free':
        stop=np.zeros((1,len(added['velocity']))); stop[0,15]=1.
        combined=np.vstack((combined,stop)); targets=np.r_[targets,0.]
    result=assembly.solve(added['mass'],added['rhs'],combined,targets,added['velocity'])
    joint_energy=0.
    for angle,k,limit,klimit in zip(relative,scenario.joint_stiffness_local_n_m_per_rad,scenario.joint_limit_local_rad,scenario.joint_limit_stiffness_local_n_m_per_rad):
        joint_energy+=.5*k*angle*angle+.5*klimit*max(0.,abs(angle)-limit)**2
    lower_p=mass*np.array(lower.velocity); lower_h=np.cross(lower.position,lower_p)+tensor@lower.omega
    result.update(base=raw,energy=raw['energy']+added['energy']+.5*mass*np.dot(lower.velocity,lower.velocity)+.5*np.array(lower.omega)@tensor@lower.omega-mass*np.dot(model.cable.gravity,lower.position)+joint_energy,
                  momenta=(raw['momenta'][0]+lower_p,raw['momenta'][1]+lower_h+added['angular_momentum']),
                  extra_potential_rate=-mass*np.dot(model.cable.gravity,lower.velocity)-joint_torque@(np.array(state.v[9:12])-lower.omega)-loss,
                  extra_external_power=float(np.dot(lower_force,lower.velocity)+np.dot(lower_torque,lower.omega)+np.dot(speeds,torques)),
                  joint_heat_power=loss,joint_gap=float(np.linalg.norm(gap)),joint_speed=float(np.linalg.norm(speed)))
    result['energy']+=support['energy']; result['extra_potential_rate']+=support['potential_rate']
    result['boundary']=support; result['boundary_heat_power']=support['heat_power']
    result['inventory_held']=inventory_mode!='free'
    return result


def evaluate(model,state,lower,scenario,configuration,selected=None,known_zero=(),exclude=(),dry_links=(),**kwargs):
    raw=assemble(model,state,lower,scenario,**kwargs)
    result=assembly.traction_from_assembly(model,state,configuration,raw,selected,known_zero,exclude,dry_links)
    result['joint_heat_power']=raw['joint_heat_power']; result['joint_gap']=raw['joint_gap']
    result['boundary_heat_power']=raw['boundary_heat_power']; result['boundary']=raw['boundary']
    result['inventory_reaction']=float(result['reactions'][-1]) if raw['inventory_held'] else 0.
    return result
