"""Sealed single-piston adapter for the common variational mechanics.

One aggregate chamber is not a substitute for independently jammed calipers.
Moving gas flow is rejected until its advected momentum has an explicit owner.
"""
import numpy as np
from scripts import n10_internal_piston_port as piston,n10_internal_condensation as elimination


def reduced(m,q,v,force,pneumatic_state,pneumatic_rates):
    from experiments import variational_winding as w
    if m.numerical_backend=='compiled':
        from experiments import variational_compiled as compiled
        free,M=compiled.evaluate_raw(compiled.parameters(m.mechanical),q,v,force)
    else:
        row=w.evaluate(m.mechanical,q,v,force);M=row['mass'];free=row['acceleration']
    full,F,energy=piston.augment(m.pneumatic_mount,M,M@free,q,v,[pneumatic_state[4]],
        [pneumatic_state[5]],[m.pneumatic.plant.piston_mass*pneumatic_rates[5]],m.mechanical.gravity)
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
