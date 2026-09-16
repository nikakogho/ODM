"""Fresh full-stiffness 120+40 kg supported two-segment reference.

Strap rest lengths are adjusted in this NEW scenario to preload the chosen
effective stiffness. No ongoing state, fit measurement or tissue law is reset.
"""
from dataclasses import replace
import numpy as np
from scripts import ideal_supported_inventory as initial_drive,carrier_person_join as join


def initial(cells=8,*,strap_stiffness=20000.,strap_damping=100.):
    if type(strap_stiffness) not in (int,float) or not np.isfinite(strap_stiffness) or strap_stiffness<10000. or type(strap_damping) not in (int,float) or not np.isfinite(strap_damping) or strap_damping<0:
        raise ValueError('Explicit finite strap design parameters')
    drive,y,duty,info=initial_drive.initial(cells)
    drive=replace(drive,mechanical=replace(drive.mechanical,carrier=replace(drive.mechanical.carrier,dry_mass=40.)))
    b=join.legacy.b;gravity=drive.mechanical.carrier.gravity
    person=b.Model((b.Segment(-1,70.,(5.,6.,5.)),b.Segment(0,50.,(3.,4.,3.),(0.,-.2,0.),(0.,.2,0.),20.,1.)),gravity=gravity)
    tension=120.*abs(gravity[1])/2.;extension=tension/strap_stiffness;rest=.4-extension
    straps=tuple(join.legacy.Strap((x,0.,z),0,(x,.1,z),float(rest),float(strap_stiffness),float(strap_damping)) for x,z in ((.12,.05),(-.12,-.05)))
    m=join.Model(drive,person,straps=straps);state=join.initial(m,drive_state=y,person_position=(0.,-.5,0.))
    derivative,row=join.evaluate(m,state,duty,(150.,0.))
    return m,state,duty,dict(info,person_mass_kg=120.,carried_dry_mass_kg=40.,strap_loads=row['strap_loads'],
        strap_stiffness_N_m=strap_stiffness,strap_damping_N_s_m=strap_damping,strap_rest_m=rest,initial_extension_m=extension,
        person_acceleration=derivative[m.drive_size+m.person.size:-1].tolist(),carrier_acceleration=derivative[9:18].tolist(),
        modes=row['modes'],total_mass_kg=row['total_mass'],scope='Fresh ideal-anchor supported two-segment reference with fitted rest lengths and assumed compliance/inertia. No validated anatomical or harness-fit model.')
