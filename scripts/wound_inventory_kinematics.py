"""Moving-cut inventory audit reusing the existing exact finite helix.

This verifies kinematics, not a new cable/body force law or compact reel design.
"""
import numpy as np
from simulation.src.odm_sim import r13_wound_geometry as winding


def audit(model,length,angle,spool_speed,feed_speed,position,velocity,angular_velocity,offset=(0.,0.,0.)):
    winding.validate_length(model,length)
    values=np.asarray([position,velocity,angular_velocity,offset],dtype=float)
    if values.shape!=(4,3) or not np.all(np.isfinite(values)) or not np.all(np.isfinite([angle,spool_speed,feed_speed])):raise ValueError('Finite complete moving inventory kinematics')
    x,v,omega,offset=values;c=np.cos(angle);s=np.sin(angle);r=np.array(((c,-s,0.),(s,c,0.),(0.,0.,1.)));axis=np.array((0.,0.,1.));mass,first,_=winding.moments(model,length);first=r@first;arm=mass*offset+first;endpoint,tangent=winding.point(model,length);endpoint=r@endpoint;tangent=r@tangent;outlet=x+offset+endpoint;material_velocity=v+np.cross(omega,offset+endpoint)+spool_speed*np.cross(axis,endpoint)
    momentum=mass*v+np.cross(omega,arm)+spool_speed*np.cross(axis,first)
    # Differentiate the exact first moment, including the disappearing end.
    mass_rate=-model.density*feed_speed
    first_rate=mass*v+mass_rate*x+np.cross(omega,arm)+spool_speed*np.cross(axis,first)+mass_rate*(offset+endpoint)
    transport=mass_rate*outlet
    # The uniform ring erases the transverse first moment and consequently
    # erases its spin-induced linear momentum; it is not exactly equivalent.
    averaged_first=np.array((0.,0.,first[2]));averaged_arm=mass*offset+averaged_first;averaged_momentum=mass*v+np.cross(omega,averaged_arm)+spool_speed*np.cross(axis,averaged_first)
    return dict(momentum=momentum,first_moment_rate=first_rate,transport_first_moment_rate=transport,kinematic_residual=first_rate-momentum-transport,averaged_momentum_error=averaged_momentum-momentum,outlet_position=outlet,outlet_velocity=material_velocity-feed_speed*tangent,material_exit_velocity=material_velocity,first_moment=mass*x+arm,mass=mass,scope='Instantaneous exact single-layer helix kinematics in current carrier frame; no force solve, multilayer reel, guide or full rotating-body integration')
