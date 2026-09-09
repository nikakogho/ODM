"""Opt-in supported-motion control. No prescribed motion or new force law.

Two tensions can control vertical force and one moment, not an arbitrary 6D
wrench. Here the selected moment is world Z (left/right body roll).
"""
from copy import deepcopy
import math
from . import e04_split_drive as split

e=split.e


def allocate(vertical, moment, force_n, moment_nm, maximum_n):
    """Solve a bounded two-cable wrench allocation, exposing infeasibility.

    Exact vertical force is prioritized. Minimize selected moment error on
    the resulting feasible interval; no negative tension is permitted.
    """
    values=(*vertical,*moment,force_n,moment_nm,maximum_n)
    if len(vertical)!=2 or len(moment)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in values):
        raise ValueError('Finite two-line allocation required')
    a,b=vertical; c,d=moment
    if min(a,b)<=1e-6 or maximum_n<=0 or force_n<0:
        raise ValueError('Unsupported upward-line allocation geometry or load')
    lo=max(0.,(force_n-b*maximum_n)/a); hi=min(maximum_n,force_n/a)
    if lo>hi+1e-9: raise ValueError('Vertical force outside available tension envelope')
    hi=max(lo,hi)
    slope=c-d*a/b; intercept=d*force_n/b
    left=(moment_nm-intercept)/slope if abs(slope)>1e-12 else force_n/(a+b)
    left=min(hi,max(lo,left)); right=(force_n-a*left)/b
    residual=c*left+d*right-moment_nm
    return dict(left=left,right=right,force_residual_n=a*left+b*right-force_n,
                moment_residual_nm=residual,moment_feasible=abs(residual)<=1e-7)


class ControlPhysics(split.SplitPhysics):
    def full_support_tension(self,s,state,desired_accel_y=0.):
        w=self.owner
        if w.phase in ('ASCENT','TARGET_SETTLE'):
            # Position-shaped velocity reference decelerates before crossing
            # the target. Unlike sqrt(2*a*x), this remains smooth near zero.
            error=w.target_y-w.kin['com'][1]
            velocity=max(-s.cruise_speed_m_per_s,min(s.cruise_speed_m_per_s,1.5*error))
            acceleration=max(-s.deceleration_limit_m_per_s2,min(s.acceleration_limit_m_per_s2,4.*(velocity-w.kin['com_v'][1])))
            w.desired_vy=velocity; w.desired_ay=acceleration
            desired_accel_y=acceleration
        return super().full_support_tension(s,state,desired_accel_y)

    def requested_line_tension(self,w,side):
        lines=w.lines; kin=w.kin; body=e.prior.body
        vertical=[lines[s]['direction'][1] for s in e.prior.SIDES]
        moment=[body.cross(body.sub(lines[s]['fairlead'],kin['com']),lines[s]['direction'])[2] for s in e.prior.SIDES]
        # Damping only: no unvalidated quaternion-to-Euler convention and no
        # attempt to command all rotational degrees of freedom with two lines.
        desired_moment=-30.*kin['wl'][2]
        result=allocate(vertical,moment,w.requested_tension*sum(vertical),desired_moment,w.s.maximum_line_tension_n)
        return result[side]


class ControlWorld(split.SplitWorld):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.physics=ControlPhysics(self.eyes,self.split_rotors,self.split_load_inertia,self)

    def snapshot(self):
        doc=dict(kind='R24_SUPPORTED_CONTROL_V1',base=super().snapshot())
        doc['integrity_sha256']=e.prior.integrity(doc)
        return doc

    @classmethod
    def restore(cls,dynamic,case,eyes,document,**kwargs):
        if set(document)!={'kind','base','integrity_sha256'} or document['kind']!='R24_SUPPORTED_CONTROL_V1' or e.prior.integrity(document)!=document['integrity_sha256']:
            raise ValueError('Invalid R24 controller snapshot')
        obj=split.SplitWorld.restore(dynamic,case,eyes,deepcopy(document['base']),**kwargs)
        obj.__class__=cls
        obj.physics=ControlPhysics(eyes,obj.split_rotors,obj.split_load_inertia,obj)
        if obj.snapshot()!=document: raise ValueError('Noncanonical controller snapshot')
        return obj
