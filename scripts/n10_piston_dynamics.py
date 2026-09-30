"""Sealed independently owned piston adapter for common variational mechanics.

One aggregate chamber is not a substitute for independently jammed calipers.
Moving gas flow is rejected until its advected momentum has an explicit owner.
"""
import numpy as np
from scripts import n10_internal_piston_port as piston,n10_internal_condensation as elimination


def coordinates(m,state):
    """Positions/velocities in the sole actuator owner, not cable q."""
    if m.caliper_bank is None:return np.array([state[4]]),np.array([state[5]]),np.array([5])
    indices=8+8*np.arange(m.caliper_bank.supply.count)
    y=np.asarray(state);return y[indices-1],y[indices],indices


def state_and_rates(m,s):
    from experiments import variational_electrical as d
    if m.caliper_bank is None:
        return s.pneumatic_state,d.pneumatic_law.evaluate(d.pneumatic_plant(m,s.q),s.pneumatic_state,s.pneumatic_control)[0]
    return s.bank_state,d.bank_law.evaluate(m.caliper_bank,s.bank_state,s.bank_controls,s.circuit[1],np.zeros(m.caliper_bank.supply.count),s.bank_regulator_fault,s.bank_relief_fault)[0]


def reduced(m,q,v,force,pneumatic_state,pneumatic_rates):
    from experiments import variational_winding as w
    if m.numerical_backend=='compiled':
        from experiments import variational_compiled as compiled
        free,M=compiled.evaluate_raw(compiled.parameters(m.mechanical),q,v,force)
    else:
        row=w.evaluate(m.mechanical,q,v,force);M=row['mass'];free=row['acceleration']
    x,pv,indices=coordinates(m,pneumatic_state)
    forces=np.asarray(m.pneumatic_mount.masses)*np.asarray(pneumatic_rates)[indices]
    full,F,energy=piston.augment(m.pneumatic_mount,M,M@free,q,v,x,pv,forces,m.mechanical.gravity)
    return elimination.condense(full,F,len(q)),full,energy


def constrained(port,locked,z,u):
    from experiments import variational_ports as ports,variational_winding as w
    P=locked.mapping(z);q=locked.expand(z);v=P@u;bias=np.zeros(len(q))
    if locked.clutch and not locked.brake:
        r=ports.radius(locked.m,q[6]);bias[-1]=w.radius_alpha(locked.m)/(2*r**3)*v[6]**2
    reduced=np.linalg.solve(P.T@port.mass@P,P.T@(port.load-port.mass@bias))
    full=P@reduced+bias;residual=port.mass@full-port.load
    G=np.array([ports.incidence(locked.m,q,k) for k in locked.kinds]+[np.eye(len(q))[i] for i in locked.fixed])
    reaction=np.linalg.lstsq(G.T,residual,rcond=None)[0]
    if np.linalg.norm(G.T@reaction-residual)>1e-7:raise ValueError('Mounted piston reaction residual')
    return reduced,full,dict(zip(locked.kinds,map(float,reaction)))
