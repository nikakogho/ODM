"""Catalogue-force-matched LOCAL fixed-wear plant, not a wear-rate model.

Coordinates/volume/travel refer to contact at the selected wear. The table
does not identify their geometry. Never change these parameters mid-run.
"""
from dataclasses import asdict,replace
from scripts import disc_caliper_screen as catalogue,n10_pneumatic as pneumatic


def reference(spec,plant,*,wear_m,friction_coefficient,braking_radius_m,count=1):
    if not isinstance(plant,pneumatic.Parameters):raise ValueError('Explicit local pneumatic geometry required')
    if plant.piston_gravity!=0:raise ValueError('Fit nominal wear force before applying housing gravity')
    if type(count) is not int or not 1<=count<=4:raise ValueError('One to four identical calipers required')
    # Reuse the already checked interpolation and nominal friction convention.
    row=catalogue.assess(spec,disc_diameter_m=2*(braking_radius_m+spec.braking_radius_offset_m),
        total_pad_wear_m=wear_m,friction_coefficient=spec.reference_friction,required_torque_Nm=1.)
    force=row['tangential_force_per_caliper_N']/spec.reference_friction
    # Fpad = preload * Kpad / (Kpad + Kspring) at zero gauge pressure.
    # At zero nominal force remove the local return spring, rather than assign
    # an artificial minimum torque or a tensile spring across pad contact.
    stiffness=plant.spring_stiffness if force else 0.
    local=replace(plant,spring_stiffness=stiffness,spring_preload=force*(1+stiffness/plant.pad_stiffness))
    brake=pneumatic.Brake(plant=pneumatic.aggregate(local,count),friction_coefficient=friction_coefficient,braking_radius_m=braking_radius_m)
    return brake,dict(wear_m=wear_m,calipers=count,normal_force_per_caliper_N=force,
        nominal_torque_Nm=count*force*friction_coefficient*braking_radius_m,local_plant=asdict(local),
        scope='Frozen wear, local contact datum, catalogue-force-matched preload. Assumed volume, travel and stiffness; no measured actuation or wear-rate prediction.')
