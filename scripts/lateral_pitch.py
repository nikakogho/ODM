"""Minimum forward position required by two static pitch equations."""
from math import asin,hypot
import numpy as np
from scripts import divided_report as prior

pb,m,V,bounds = prior.pb,prior.m,prior.V,prior.bounds


def necessary(ref,profile,origin,box,steps=160):
    """Relax each angular cell in favour of equilibrium, then take the union.

    With l and u the lower and upper pitches, the two equations require
      spring(u-l) = A*sin(u) + B*cos(u) = -external(l).
    Bound external from above, the spring on both sides, and A*sin(u)
    from above. B is affine in the equipment centre's forward coordinate.
    No monotonicity of gravity minus spring or stable branch is assumed.
    """
    f = pb.frame(ref)
    g = ref['gravity']
    person = .45*f.kg
    if abs(person+box['kg']-ref['upperKg'])>1e-8:
        raise ValueError('Changed mass split')
    shift = V.sub(profile[origin],profile['waist'])
    def moment(k,value):
        return g*(person*f.original[k]+box['kg']*(shift[k]+value)/1000)
    amin,amax = [moment(1,v) for v in box['y']]
    bmax = max(abs(moment(2,v)) for v in box['z'])
    pair, = [r['summary']['row_audit']['local_tips_m'] for r in
             m.read('work/contact-rows-v1/summary.json')['rows'] if r['kg']==90 and r['dt_s']==.0005]
    mid = V.scale(V.add(*pair),.5)
    radius = bounds.PLAN['midpointRadiusM']
    normal = bounds.wall_bound(f,mid,radius)
    neutral = f.neutral+ref['setting']['angle_rad']
    width = .02+asin(2*normal*(1-2*m.jobs.PLAN['minimumShare'])/(f.law.wall_stiffness_n_per_m*f.span))
    if (normal>=f.law.wall_capacity_n/2 or max(abs(t-neutral) for t in f.limits)+.02>=1.57
        or abs(f.span-V.norm(V.sub(*pair)))>1e-9 or V.norm(V.sub(mid,f.mid))>radius):
        raise ValueError('Contact bounds changed')
    lo,hi = max(f.limits[0],neutral-width),min(f.limits[1],neutral+width)
    limit = bounds.PLAN['upperWindowRad']
    if not (lo<hi and 0<amin<=amax and limit<1.57
            and bounds.spring(f,limit-max(abs(lo),abs(hi)))>hypot(amax,bmax)):
        raise ValueError('Upper pitch range not established')
    # Beyond the tested upper window the restoring torque exceeds gravity.
    l = np.linspace(lo,hi,steps+1)
    u = np.linspace(-limit,limit,steps*16+1)
    left,right = l[:-1,None],l[1:,None]
    low,high = u[:-1],u[1:]
    lever = V.sub(f.eye,mid)
    base = V.sub(V.scale(f.joint,f.upper),f.eye)
    arm = lever[1]*np.cos(left)-lever[2]*np.sin(left)+hypot(*lever[1:])*(right-left)+radius+f.span/2
    external = (normal*np.maximum(arm,0)+f.weight*(
        base[1]*np.sin(left)+base[2]*np.cos(left)+hypot(*base[1:])*(right-left)))
    k,t,e = f.jointLaw
    def spring(a):
        return k*a+e*(a-np.clip(a,-t,t))
    required = np.maximum(spring(low-right),-external)-1e-7
    valid = required<=spring(high-left)+1e-7
    # cos is positive. Divide a negative lower bound by the smallest
    # denominator and a positive one by the largest possible denominator.
    numerator = required-np.where(high<0,amin,amax)*np.sin(high)
    lower_b = numerator/np.where(numerator<0,np.minimum(np.cos(low),np.cos(high)),1.)
    z = float((np.min(lower_b[valid])-moment(2,0))*1000/(g*box['kg']))
    floor_mm = round(z-.0001,6)
    return dict(kg=f.kg,origin=origin,minDepthMm=floor_mm,shortfallMm=round(floor_mm-box['z'][1],5))
