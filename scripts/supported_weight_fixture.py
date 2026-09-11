"""Analytic vertical discrete-cable equilibrium under full configured weight.

Single central strap and ideal receiver; no claim of rotational stability.
"""
from dataclasses import replace
import numpy as np
from experiments import variational_winding as w,variational_environment as e,variational_electrical as d,variational_ports as ports
from simulation.src.odm_sim.r30_winding_inputs import reference


def fixture(cells=4,person_mass=120.,carried_mass=40.,ea=2.5e6,length=2.):
    mechanical=w.Model(cells=cells,person_mass=person_mass,dry_mass=carried_mass,ea=ea,gravity=(0.,-9.81,0.),outlet=(0.,0.,0.),drum_center=(0.,0.,0.))
    m=d.Model(mechanical,d.electrical.from_inputs(reference()),'compiled');g=9.81;h=length/cells;total_weight=(person_mass+carried_mass+mechanical.density*mechanical.total_length+mechanical.hook_mass)*g
    strap_k=10000.;strap_rest=.5;receiver_k=100000.;receiver_height=3.
    tension=np.array([(person_mass+carried_mass+mechanical.density*(mechanical.total_length-length)+mechanical.density*h*(i+.5))*g for i in range(cells)])
    hook_y=receiver_height-total_weight/receiver_k;segments=h*(1+tension/ea);chassis_y=hook_y-sum(segments);q,v=w.initial(mechanical,length=length);q[:3]=(0.,chassis_y,0.)
    for i in range(cells):q[7+3*i:10+3*i]=(0.,chassis_y+sum(segments[:i+1]),0.)
    q[mechanical.size-8:mechanical.size-5]=(0.,chassis_y-strap_rest-person_mass*g/strap_k,0.)
    env=e.Environment(mechanical,(e.Spring(e.Point('upper'),e.Point('person'),strap_rest,strap_k,10.,'tension'),e.Spring(e.Point('world',(0.,receiver_height,0.)),e.Point('hook'),0.,receiver_k,10.)))
    state=replace(d.initial(m,length=length,mode='brake'),q=tuple(map(float,q)),v=tuple(v))
    return m,env,state,dict(person_mass=person_mass,carried_mass=carried_mass,receiver_force=total_weight,strap_force=person_mass*g,cell_tension=tension.tolist(),radius=float(ports.radius(mechanical,length)),scope=__doc__)
