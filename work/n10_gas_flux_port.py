"""Coincident translating gas-store/nozzle port: explicit mass, momentum, energy.

Independent reference only. No rotating or spatially separated gas inventory,
pipe transport, pressure thrust, muffler or actual nozzle is represented.
Outgoing relative velocity denotes a fully expanded effective exhaust whose
kinetic energy comes from the supplied stagnation-enthalpy export. Ambient
intake carries its own inertial-frame velocity and dissipative mixing heat.
"""
import numpy as np


def evaluate(velocity,*,outflow=0.,outgoing_relative=(0.,0.,0.),outgoing_enthalpy=0.,inflow=0.,incoming_velocity=(0.,0.,0.),incoming_enthalpy=0.):
    v,u,vi=map(lambda x:np.asarray(x,dtype=float),(velocity,outgoing_relative,incoming_velocity))
    scalars=np.asarray([outflow,outgoing_enthalpy,inflow,incoming_enthalpy],dtype=float)
    if any(x.shape!=(3,) or not np.all(np.isfinite(x)) for x in (v,u,vi)) or not np.all(np.isfinite(scalars)) or min(scalars)<0:raise ValueError('Finite 3D velocities and nonnegative rates required')
    if (outflow==0 and outgoing_enthalpy!=0) or (inflow==0 and incoming_enthalpy!=0):raise ValueError('Enthalpy requires its mass flux')
    if outgoing_enthalpy<.5*outflow*(u@u):raise ValueError('Exhaust kinetic energy exceeds available stagnation enthalpy')
    force=-outflow*u+inflow*(vi-v)
    mixing=.5*inflow*((vi-v)@(vi-v))
    momentum=outflow*(v+u)-inflow*vi
    energy=outgoing_enthalpy+outflow*(.5*(v@v)+v@u)-incoming_enthalpy-.5*inflow*(vi@vi)
    return dict(mass_rate_kg_s=inflow-outflow,reaction_N=force,mixing_heat_W=mixing,
        exported_momentum_N=momentum,exported_energy_W=float(energy),
        gas_internal_energy_rate_W=incoming_enthalpy-outgoing_enthalpy+mixing)
