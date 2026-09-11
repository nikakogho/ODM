"""World-frame body motion and a local cable-traction moment diagnostic."""
import numpy as np
from experiments import variational_winding as w


def observe(m,q,v,tension):
    q=np.asarray(q);v=np.asarray(v);w.validate(m,q,v)
    if type(tension) not in (float,int) or not np.isfinite(tension) or tension<0:raise ValueError('Finite nonnegative traction')
    rotation,j=w.rotation(q[3:6]);outlet=q[:3]+rotation@np.asarray(m.outlet);points=w.kinematics(m,q)[3];edge=points[1]-points[0];direction=edge/np.linalg.norm(edge);linear=[float(np.linalg.norm(v[:3]))];angular=[float(np.linalg.norm(j@v[3:6]))];reference=q[:3]
    if m.person_mass:
        _,omega,reference,velocity=w.person_kinematics(m,q);linear.append(float(np.linalg.norm(velocity@v)));angular.append(float(np.linalg.norm(omega@v)))
    moment=np.cross(outlet-reference,tension*direction)
    return dict(body_linear_speeds_m_s=linear,body_angular_speeds_rad_s=angular,traction_moment_about_person_nm=moment.tolist(),scope='Local cable traction moment, not complete angular momentum balance or a sensor reaction')
