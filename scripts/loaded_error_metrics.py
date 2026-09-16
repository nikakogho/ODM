"""Separate SI error channels instead of equating metres and rotor radians."""
import numpy as np

FIELDS={'body_position_m':slice(0,3),'body_rotation_rad':slice(3,6),
        'paid_length_m':slice(6,7),'motor_angle_rad':slice(7,8),
        'gear_angle_rad':slice(8,9),'body_velocity_m_s':slice(9,12),
        'body_rotation_rate_rad_s':slice(12,15),'payout_rate_m_s':slice(15,16),
        'motor_rate_rad_s':slice(16,17),'gear_rate_rad_s':slice(17,18)}


def compare(first,second):
    a=np.asarray(first['samples']);b=np.asarray(second['samples'])
    if a.ndim!=2 or b.ndim!=2 or len(a)!=len(b) or a.shape[1]!=36+6*first['cells'] or b.shape[1]!=36+6*second['cells'] or not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
        raise ValueError('Matching complete finite saved state samples')
    error=abs(a[:,:24]-b[:,:24]);where=np.unravel_index(np.argmax(error),error.shape)
    return dict(**{name:float(np.max(error[:,index])) for name,index in FIELDS.items()},
        current_A=float(np.max(abs(a[:,24+6*first['cells']]-b[:,24+6*second['cells']]))),
        legacy_mixed_max=float(error[where]),legacy_mixed_sample=int(where[0]),legacy_mixed_coordinate=int(where[1]))


# Diagnostic numerical budgets, not component ratings or safety margins.
LIMITS=dict(body_position_m=1e-6,body_rotation_rad=1e-6,paid_length_m=1e-6,
    motor_angle_rad=1e-4,gear_angle_rad=1e-5,body_velocity_m_s=1e-5,
    body_rotation_rate_rad_s=1e-5,payout_rate_m_s=1e-5,motor_rate_rad_s=1e-3,
    gear_rate_rad_s=1e-4,current_A=1e-3)
