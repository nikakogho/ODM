"""Instantaneous partial-stick/slip force kernel on the closed material chain.

The finite brake is another dry contact, not an infinite kinematic lock.
Time-localized mode transitions and full-state restart are separate work.
"""
from dataclasses import dataclass, replace
import numpy as np
from . import r13_sliding_traction as sliding
from . import r13_static_traction as static
from . import r13_coulomb_modes as modes
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Contact:
    mu_static: float = .3
    mu_kinetic: float = .2
    brake_torque: float = .1
    order: int = 4
    def __post_init__(self):
        for name in ('mu_static','mu_kinetic','brake_torque'): finite(getattr(self,name),name,nonnegative=True)
        if self.mu_kinetic>self.mu_static or type(self.order) is not int or self.order not in (4,8): raise EnergyError('invalid Coulomb traction configuration')


def system(model,state,contact=Contact(),force=None):
    if contact.order<model.arc_degree+1: raise EnergyError('underresolved Coulomb contact field')
    base=sliding.chain.evaluate(model,state,force,check_contact=False); q=np.array(state.q); v=np.array(state.v)
    matrix=base['mass']; inverse=np.linalg.inv(matrix); _,constraint=sliding.chain.constraint(model,q)
    invc=inverse@constraint.T; gram=constraint@invc; mobility=inverse-invc@np.linalg.solve(gram,constraint@inverse)
    return {'base':base,'mobility':mobility,'velocity':v,'constraint':constraint,'inverse':inverse,'gram':gram,
            **kinematics(model,state,contact)}


def kinematics(model,state,contact=Contact()):
    """Contact maps only; the common assembly owns its material force solve."""
    if contact.order<model.arc_degree+1: raise EnergyError('underresolved Coulomb contact field')
    q=np.array(state.q); v=np.array(state.v)
    sampled=replace(model,cable=replace(model.cable,quadrature_order=contact.order))
    ports=sliding.ports(sampled,state); incidence=np.column_stack([p['incidence'] for p in ports]+[np.eye(len(q))[:,14]])
    normal=np.r_[[p['normal_constant'] for p in ports],1.]
    normal_acceleration=np.vstack(([p['normal_acceleration'] for p in ports],np.zeros(len(q))))
    weights=np.array([p['length_weight'] for p in ports]); static_caps=np.r_[contact.mu_static*weights,contact.brake_torque]
    kinetic_caps=np.r_[contact.mu_kinetic*weights,contact.brake_torque]
    epsilon=1e-25; nodes=sliding.chain.spatial.quadrature(contact.order)[0]
    target=np.r_[[-float((static.incidence(model,q.astype(complex)+1j*epsilon*v,u).imag/epsilon)@v) for u in nodes],0.]
    return {'incidence':incidence,'normal_constant':normal,'normal_acceleration':normal_acceleration,
            'static':static_caps,'kinetic':kinetic_caps,'target':target}


def evaluate(model,state,contact=Contact(),force=None):
    data=system(model,state,contact,force); base=data['base']
    row=modes.choose(data['mobility'],data['velocity'],base['acceleration'],data['incidence'],data['normal_constant'],data['normal_acceleration'],data['static'],data['kinetic'],data['target'])
    generalized=data['incidence']@row['forces']; reaction_change=-np.linalg.solve(data['gram'],data['constraint']@data['inverse']@generalized)
    constraint_power=base['constraint_power']+float((data['constraint']@data['velocity'])@reaction_change)
    energy_rate=base['energy_rate']+float(data['velocity']@base['mass']@(row['acceleration']-base['acceleration']))
    # Check the finer mechanical quadrature as well as friction force points.
    normal=[p['normal_constant']+p['normal_acceleration']@row['acceleration'] for p in sliding.ports(model,state)]
    if min(normal)<-1e-7: raise EnergyError('finite guide loses unilateral contact between traction points')
    return {**base,'acceleration':row['acceleration'],'modes':row['modes'],'contact_forces':row['forces'],
            'normal':row['normal'][:-1],'minimum_normal_per_length':float(min(normal)),
            'brake_torque':float(row['forces'][-1]),'friction_power_loss':row['power_loss'],
            'constraint_power':constraint_power,'energy_rate':energy_rate,'modes_tested':row['modes_tested'],
            'force_residual':row['force_residual'],'relative_acceleration':row['relative_acceleration']}
