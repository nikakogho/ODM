"""Full-weight analytic two-line articulated equilibrium, not dynamic duty."""
from dataclasses import replace
import numpy as np
from scripts import twin_articulated_drive as d
from experiments import variational_winding as w,variational_environment as e
from simulation.src.odm_sim.r30_winding_inputs import reference


def fixture(cells=2,person_mass=120.,carried_mass=40.,ea=2.5e6,length=2.):
    mm=w.Model(cells=cells,person_mass=0.,dry_mass=carried_mass,ea=ea,gravity=(0.,-9.81,0.),outlet=(0.,0.,0.))
    cable=d.body.twin.Model(mm,((-.2,0.,0.),(.2,0.,0.)));p=d.body.body
    person=p.Model((p.Segment(-1,person_mass*2/3,(2.,2.,2.)),p.Segment(0,person_mass/3,(1.,1.,1.),(0.,-.2,0.),(0.,.2,0.),10.,2.)),mm.gravity)
    strap_k=10000.;strap_rest=.5;g=9.81;receiver_k=100000.;height=3.;h=length/cells
    per_line_weight=((person_mass+carried_mass)/2+mm.density*mm.total_length+mm.hook_mass)*g
    tensions=np.array([((person_mass+carried_mass)/2+mm.density*(mm.total_length-length)+mm.density*h*(i+.5))*g for i in range(cells)])
    lengths=h*(1+tensions/ea);hook_y=height-per_line_weight/receiver_k;chassis_y=hook_y-sum(lengths)
    straps=tuple(d.body.harness.Strap((x,0.,0.),0,(x,0.,0.),strap_rest,strap_k,10.) for x in (-.15,.15))
    lines=tuple(e.Environment(cable.component(i),(e.Spring(e.Point('world',(cable.outlets[i][0],height,0.)),e.Point('hook'),0.,receiver_k,10.),)) for i in (0,1))
    mechanics=d.body.Model(cable,person,straps,cable_environment=d.body.environment.Environment(cable,lines),backend='compiled')
    electrical=d.electrical.electrical.from_inputs(reference());m=d.Model(mechanics,(electrical,electrical));s=d.initial(m,modes=('brake','brake'),length=length)
    q=np.array(s.q);q[:3]=(0.,chassis_y,0.)
    for line in (0,1):
        index=cable.indices(line)
        for i in range(cells):q[index[7+3*i:10+3*i]]=(cable.outlets[line][0],chassis_y+sum(lengths[:i+1]),0.)
    q[cable.size:cable.size+3]=(0.,chassis_y-strap_rest-person_mass*g/(2*strap_k),0.)
    s=replace(s,q=tuple(map(float,q)))
    return m,s,dict(person_mass=person_mass,carried_mass=carried_mass,receiver_force_per_line=per_line_weight,strap_force_per_strap=person_mass*g/2,cell_tensions=tensions.tolist(),scope=__doc__)
