"""External wrench balance; internal brakes/straps cannot supply net torque."""
import numpy as np


def external_balance(center_m,mass_kg,gravity_m_s2,attachment_m,attachment_force_N):
    vectors=[np.asarray(x,dtype=float) for x in (center_m,gravity_m_s2,attachment_m,attachment_force_N)]
    if any(v.shape!=(3,) or not np.all(np.isfinite(v)) for v in vectors) or not np.isfinite(mass_kg) or mass_kg<=0:raise ValueError('Finite spatial balance inputs required')
    center,gravity,attachment,force=vectors;weight=mass_kg*gravity
    return dict(net_force_N=force+weight,net_moment_about_com_Nm=np.cross(attachment-center,force),
        required_static_support_force_N=-force-weight,required_static_support_moment_about_com_Nm=-np.cross(attachment-center,force))
