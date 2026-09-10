"""Frictionless shortest exterior route around an explicit spherical surface.

The analytical route uses two tangent spans and a great-circle contact arc.
Antipodal ambiguous routing is rejected; no arbitrary winding side is invented.
"""
import numpy as np


def route(a,b,center,radius):
    a=np.asarray(a,dtype=float);b=np.asarray(b,dtype=float);center=np.asarray(center,dtype=float)
    if any(x.shape!=(3,) or not np.all(np.isfinite(x)) for x in (a,b,center)) or type(radius) not in (int,float) or not np.isfinite(radius) or radius<=0:raise ValueError('Finite route points and positive sphere radius')
    aa=a-center;bb=b-center;ra=np.linalg.norm(aa);rb=np.linalg.norm(bb)
    if min(ra,rb)<radius:raise ValueError('Strap endpoint lies inside routing surface')
    chord=b-a;length=np.linalg.norm(chord)
    if length<1e-12:raise ValueError('Coincident strap endpoints')
    closest=a+np.clip((center-a)@chord/(length*length),0.,1.)*chord
    if np.linalg.norm(closest-center)>=radius-1e-13:
        ga=-chord/length;return dict(length=float(length),gradient_a=ga,gradient_b=-ga,gradient_center=np.zeros(3),contact_angle=0.,tangent_a=a.copy(),tangent_b=b.copy())
    ua=aa/ra;ub=bb/rb;cos=float(np.clip(ua@ub,-1.,1.));sine=float(np.linalg.norm(np.cross(ua,ub)))
    if sine<1e-8:raise ValueError('Antipodal routing requires an explicit guide/side')
    direction_a=(ub-cos*ua)/sine;direction_b=(ua-cos*ub)/sine;alpha=np.arccos(radius/ra);beta=np.arccos(radius/rb);theta=np.arccos(cos);angle=float(theta-alpha-beta)
    if angle<=0:raise RuntimeError('Inconsistent interior route classification')
    ta=np.sqrt(max(0.,ra*ra-radius*radius));tb=np.sqrt(max(0.,rb*rb-radius*radius));ga=ta/ra*ua-radius/ra*direction_a;gb=tb/rb*ub-radius/rb*direction_b
    tangent_a=center+radius*(np.cos(alpha)*ua+np.sin(alpha)*direction_a);tangent_b=center+radius*(np.cos(beta)*ub+np.sin(beta)*direction_b)
    return dict(length=float(ta+tb+radius*angle),gradient_a=ga,gradient_b=gb,gradient_center=-(ga+gb),contact_angle=angle,tangent_a=tangent_a,tangent_b=tangent_b)
