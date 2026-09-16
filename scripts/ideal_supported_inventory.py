"""New-scenario mapping of the existing preloaded reference to a rotating body.

The anchor is deliberately ideal and fixed. This is not a continuation or an
upgrade of the old compliant-receiver checkpoint, and no state is reset later.
"""
from dataclasses import replace
import numpy as np
from scripts import motor_hold_reference as old,carrier_current_join as current
from scripts.compiled_interval_backend import injected


def initial(cells=8,ratio=25.):
    original_initial=injected(old.initial,fixture=lambda _:old.fixture(cells))
    legacy,state,duty,info=original_initial(ratio=ratio);p=legacy.mechanical;gear=replace(legacy.gear,mesh_stiffness=1e5);raw=np.asarray(state.physical);n=p.cells;old_size=14+6*n
    body=current.cable.carrier.Model(ea=p.material.ea,density=p.material.density,hook_mass=p.hook_mass,dry_mass=p.dry_mass,total_length=p.total_length,core_radius=p.radius,width=p.winding.drum_width,diameter=p.winding.line_diameter,packing=p.winding.packing,drum_axial_inertia=p.dry_inertia,motor_axial_inertia=gear.circuit.inertia,gear_axial_inertia=gear.output_inertia,outlet=(0.,0.,0.),gravity=p.gravity)
    mechanical=current.cable.Model(body,cells=n,flange_radius=p.winding.flange_radius,flux='directional',fixed_hook=tuple(raw[8:11]))
    m=current.Model(mechanical,gear);q=np.zeros(9);v=np.zeros(9);q[:3]=raw[:3];q[6]=raw[6];q[7]=info['required_output_torque_Nm']/gear.mesh_stiffness*gear.ratio
    v[:3]=raw[3:6];v[6]=raw[7];v[7:]=raw[old_size+1:old_size+3]
    y=np.r_[q,v,raw[8:11],np.zeros(3),raw[14:old_size],raw[old_size],raw[old_size+4:old_size+6],np.zeros(9)]
    dy,row=current.evaluate(m,y,duty,(1000.,0.))
    return m,y,duty,dict(info,initial_modes=row['modes'],initial_carrier_acceleration=dy[9:15].tolist(),initial_payout_acceleration=float(dy[15]),scope='Fresh 120 kg person + 40 kg carried-mass reference mapped to rotating inventory and ideal fixed anchor. Assumed inertia/parameters, no live old-state conversion.')
