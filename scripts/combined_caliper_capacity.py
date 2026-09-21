"""Couple nominal brake screening to the existing carried-mass/load screen."""
from dataclasses import replace
from scripts import market_capacity_screen as drive,disc_caliper_screen as brake


def assess(parameters,spec,*,disc_diameter_m,disc_mass_kg,calipers_per_disc,total_pad_wear_m,
           friction_coefficient,brake_demand_multiplier):
    if not isinstance(parameters,drive.Inputs) or not isinstance(spec,brake.Caliper):raise ValueError('Explicit drive and brake inputs required')
    mass=brake.scalar(disc_mass_kg);factor=brake.scalar(brake_demand_multiplier)
    if mass<=0 or factor<1 or type(calipers_per_disc) is not int or not 1<=calipers_per_disc<=16:
        raise ValueError('Positive disc mass, explicit demand multiplier >=1 and bounded caliper count required')
    added=parameters.drives*(mass+calipers_per_disc*spec.mass_kg)
    # Contract: other_kit_kg EXCLUDES the discs and calipers added here.
    updated=replace(parameters,other_kit_kg=parameters.other_kit_kg+added)
    plant=drive.assess(updated)
    caliper=brake.assess(spec,disc_diameter_m=disc_diameter_m,total_pad_wear_m=total_pad_wear_m,
        friction_coefficient=friction_coefficient,required_torque_Nm=factor*plant['drum_torque_Nm'],count=calipers_per_disc)
    checks={**plant['checks'],'nominal_brake_demand':caliper['nominal_demand_met']}
    return dict(checks=checks,necessary_conditions_pass=all(checks.values()),hardware_ready=False,
        total_added_disc_caliper_mass_kg=added,drive=plant,brake=caliper,
        brake_demand_multiplier=factor,scope='Quasistatic nominal screen with brake/disc mass fed back into load. Residual kit allowance excludes these added components. No guaranteed safety factor, packaging, dynamics, thermal or release-system qualification.')
