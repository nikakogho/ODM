"""Dimensioned whole-person checks, not just vertical tracking success."""
import numpy as np


def unpack(case):
    n=case['cells'];drive=36+6*n;y=np.asarray(case['samples'],dtype=float)
    if type(n) is not int or n<2 or y.ndim!=2 or len(y)<2 or not np.all(np.isfinite(y)):
        raise ValueError('Finite complete sampled trajectory')
    width=y.shape[1]-drive-1
    if width<=0 or width%2 or (width//2-3)%3:raise ValueError('Complete articulated q/v state')
    p=width//2;times=np.r_[0.,[r['time'] for r in case['rows']]]
    if len(times)!=len(y) or not np.all(np.isfinite(times)) or np.any(np.diff(times)<=0) or not np.isclose(times[-1],case['duration'],rtol=0,atol=1e-12):
        raise ValueError('One strictly increasing complete sampling clock')
    return times,y[:,drive:drive+p],y[:,drive+p:drive+2*p]


def compare(a,b):
    ta,qa,va=unpack(a);tb,qb,vb=unpack(b)
    if qa.shape!=qb.shape or ta.shape!=tb.shape or not np.allclose(ta,tb,rtol=0,atol=1e-12):
        raise ValueError('Identical articulated layout and comparison clocks')
    errors=dict(position_m=float(np.max(abs(qa[:,:3]-qb[:,:3]))),rotation_rad=float(np.max(abs(qa[:,3:]-qb[:,3:]))),
                speed_m_s=float(np.max(abs(va[:,:3]-vb[:,:3]))),rotation_rate_rad_s=float(np.max(abs(va[:,3:]-vb[:,3:]))))
    limits=dict(position_m=1e-4,rotation_rad=1e-4,speed_m_s=1e-3,rotation_rate_rad_s=1e-3)
    return dict(errors=errors,limits=limits,passed=all(errors[k]<v for k,v in limits.items()))


def motion(case):
    t,q,v=unpack(case)
    return dict(maximum_transverse_displacement_m=float(np.max(np.linalg.norm((q-q[0])[:,[0,2]],axis=1))),
        maximum_person_rotation_rad=float(np.max(np.linalg.norm(q[:,3:].reshape(len(q),-1,3),axis=2))),
        maximum_person_rotation_rate_rad_s=float(np.max(np.linalg.norm(v[:,3:].reshape(len(q),-1,3),axis=2))),
        final_root_speed_m_s=float(np.linalg.norm(v[-1,:3])),
        note='Rotation-vector coordinate rates are reported, not calibrated joint or tissue exposure limits.')
