"""Dimensioned instantaneous hold residuals; not an equilibrium solver."""
import numpy as np


LIMITS=dict(equipment_translation_rate_m_s=1e-9,equipment_rotation_coordinate_rate_rad_s=1e-9,
    payout_rate_m_s=1e-9,rotor_rate_rad_s=1e-9,terminal_rate_m_s=1e-9,
    person_translation_rate_m_s=1e-9,person_rotation_coordinate_rate_rad_s=1e-9,cable_material_rate_m_s=1e-9,
    equipment_translation_acceleration_m_s2=1e-6,equipment_rotation_coordinate_acceleration_rad_s2=1e-6,
    payout_acceleration_m_s2=1e-6,rotor_acceleration_rad_s2=1e-6,terminal_acceleration_m_s2=1e-6,
    person_translation_acceleration_m_s2=1e-6,person_rotation_coordinate_acceleration_rad_s2=1e-6,
    cable_gradient_derivative_per_s=1e-6,cable_material_acceleration_m_s2=1e-6,
    current_derivative_A_s=1e-6,bus_derivative_V_s=1e-6,closure_m=1e-9,locked_port_slip_rad_s=1e-9)


def assess(model,state,derivative,row,caps):
    y=np.asarray(state,dtype=float);dy=np.asarray(derivative,dtype=float)
    if y.shape!=(model.size,) or dy.shape!=y.shape or not np.all(np.isfinite(y)) or not np.all(np.isfinite(dy)):
        raise ValueError('Complete finite state and derivative required')
    n=model.base.drive.mechanical.cells;d=model.base.drive_size;p=model.base.person.size
    modes=row['modes'];capacity=np.asarray(caps,dtype=float);slip=np.asarray(row['slip'],dtype=float);forces=np.asarray(row['port_forces'],dtype=float);closure=np.asarray(row['closure'],dtype=float)
    if len(modes)!=2 or any(type(x) is not int or x not in (-1,0,1,2) for x in modes) or capacity.shape!=(2,) or slip.shape!=(2,) or forces.shape!=(2,) or closure.shape!=(3,) or not np.all(np.isfinite(np.r_[capacity,slip,forces,closure])) or min(capacity)<0:
        raise ValueError('Explicit finite mode/port/closure diagnostics required')
    values=dict(equipment_translation_rate_m_s=y[9:12],equipment_rotation_coordinate_rate_rad_s=y[12:15],payout_rate_m_s=y[15:16],rotor_rate_rad_s=y[16:18],terminal_rate_m_s=y[21:24],
        person_translation_rate_m_s=y[d+p:d+p+3],person_rotation_coordinate_rate_rad_s=y[d+p+3:d+2*p],cable_material_rate_m_s=y[24+3*n:24+6*n],
        equipment_translation_acceleration_m_s2=dy[9:12],equipment_rotation_coordinate_acceleration_rad_s2=dy[12:15],payout_acceleration_m_s2=dy[15:16],rotor_acceleration_rad_s2=dy[16:18],terminal_acceleration_m_s2=dy[21:24],
        person_translation_acceleration_m_s2=dy[d+p:d+p+3],person_rotation_coordinate_acceleration_rad_s2=dy[d+p+3:d+2*p],
        cable_gradient_derivative_per_s=dy[24:24+3*n],cable_material_acceleration_m_s2=dy[24+3*n:24+6*n],
        current_derivative_A_s=dy[d-12:d-11],bus_derivative_V_s=dy[d-11:d-10],closure_m=closure,
        locked_port_slip_rad_s=slip[np.array(modes)==0])
    maximum={key:float(np.max(abs(value))) if len(value) else 0. for key,value in values.items()}
    checks={key:maximum[key]<=limit for key,limit in LIMITS.items()}
    headroom=capacity-abs(forces);checks['port_capacity']=bool(np.all(headroom>=-1e-9))
    heat=np.r_[dy[d-9:d],dy[-2:]];checks['nonnegative_physical_heat']=bool(np.all(heat>=0.))
    return dict(instantaneous_hold_targets_met=all(checks.values()),checks=checks,limits=LIMITS.copy(),
        maximum_residuals=maximum,residual_vectors={k:v.tolist() for k,v in values.items()},
        failed_targets=[k for k,v in checks.items() if not v],port_capacity_headroom_Nm=headroom.tolist(),modes=list(modes),
        nonstationary_ledgers=dict(physical_heat_rates_W=heat.tolist(),chemical_ocv_derivative_V_s=float(dy[d-10])),
        scope='Explicit development hold targets, not safety tolerances or a fitted equilibrium. Rotation entries are coordinate rates/accelerations, not mislabeled world angular accelerations. Nonzero heat and chemical-state rates are reported, not forced to zero.')
