"""Single-layer spool -> phased finite guide -> direct axial free span.

Removing the nearby fixed outlet makes the exact guide centre travel on a
straight axial rail with fixed spin axis. No swivelling or shaped carriage
path is required in the supported axial geometry. Free-body/off-axis missions
still require actual groove contact/escape tests; this is not a no-slip law.
"""
import math
import numpy as np
from scripts import n09_finite_redirect as finite,n09_spool_route as spool


def geometry(route,free_span,bend_radius=.0285,tension=1.,*,outward_shift=0.):
    if not math.isfinite(free_span) or free_span<=0 or not math.isfinite(tension) or tension<0:raise ValueError('Positive free span and nonnegative tension')
    if not math.isfinite(outward_shift) or outward_shift<0:raise ValueError('Finite nonnegative incoming-tangent extension')
    # The helix tangent and redirect angle are independent of wound inventory.
    y=route.start_axial+route.k*route.reserve/route.helix_radius
    V=np.array([0.,y+route.tracking_offset,route.guide_radial]);direction=np.array([0.,1.,0.])
    # Choose the branch whose material takeoff agrees with positive shaft
    # rotation about +axis. The opposite branch requires reversing that axis.
    tangent=spool.tangent([0.,0.,0.],direction,route.radius,y,V,branch=-1)
    first=finite.fillet(V+outward_shift*np.asarray(tangent.direction),tangent.direction,direction,bend_radius,tangent.span+outward_shift,free_span+10.)
    internal=tangent.span+outward_shift-first['trim_m']+first['arc_m'];S=route.total_rope-internal-free_span
    if not route.reserve<=S<=route.capacity:raise ValueError('Direct route exceeds reserve or capacity')
    y=route.start_axial+route.k*S/route.helix_radius;V=np.array([0.,y+route.tracking_offset,route.guide_radial])
    tangent=spool.tangent([0.,0.,0.],direction,route.radius,y,V,branch=-1)
    f=finite.fillet(V+outward_shift*np.asarray(tangent.direction),tangent.direction,direction,bend_radius,tangent.span+outward_shift,free_span+first['trim_m'])
    F=tension*(direction-np.array(tangent.direction));bare=tension*abs(tangent.torque_per_tension);cam=-route.k*F[1]
    return dict(wound_m=S,free_span_m=free_span,internal_m=internal,pickup=tangent.pickup,guide_center=f['center'],guide_axis=f['axis'],
        guide_entry=f['entry'],guide_exit=f['exit'],hook_position=f['exit']+direction*free_span,
        guide_force_N=F,carriage_axial_force_N=float(F[1]),bare_drum_torque_Nm=bare,carriage_torque_Nm=cam,
        drive_torque_Nm=bare+cam,vertical_effective_radius_m=route.helix_radius-route.k,
        material_radius_m=route.helix_radius,phase_slope_m_rad=route.k,
        bend_radius_m=bend_radius,wrap_angle_rad=f['turn_rad'],incoming_direction=tangent.direction,rotation_axis=direction,
        takeoff_shift_per_paid_length=-route.k/route.helix_radius*direction,outward_shift_m=outward_shift)
