"""Pitch bounds using the joint angle and the contact load difference."""
from math import asin,hypot
import numpy as np
from scripts import lateral_pitch as old

pb,m,V,bounds = old.pb,old.m,old.V,old.bounds


def contact(ref):
    f = pb.frame(ref)
    tips, = [r['summary']['row_audit']['local_tips_m'] for r in
        m.read('work/contact-rows-v1/summary.json')['rows'] if r['kg']==90 and r['dt_s']==.0005]
    mid = V.scale(V.add(*tips),.5)
    radius = bounds.PLAN['midpointRadiusM']
    force = bounds.wall_bound(f,mid,radius)
    fraction = 1-2*m.jobs.PLAN['minimumShare']
    neutral = f.neutral+ref['setting']['angle_rad']
    if (not 0<fraction<1 or force>=f.law.wall_capacity_n/2 or
        max(abs(t-neutral) for t in f.limits)+.02>=1.57 or
        abs(f.span-V.norm(V.sub(*tips)))>1e-9 or V.norm(V.sub(mid,f.mid))>radius):
        raise ValueError('Contact bounds changed')
    half = .02+asin(2*force*fraction/(f.law.wall_stiffness_n_per_m*f.span))
    lo,hi = max(neutral-half,f.limits[0]),min(neutral+half,f.limits[1])
    if lo>=hi:
        raise ValueError('Empty lower pitch window')
    return f,mid,radius,force,fraction,neutral,lo,hi


def external(params,left,right):
    f,mid,radius,force,fraction,neutral,_,_ = params
    lever = V.sub(f.eye,mid)
    base = V.sub(V.scale(f.joint,f.upper),f.eye)
    arm = (lever[1]*np.cos(left)-lever[2]*np.sin(left)+radius+
           hypot(*lever[1:])*(right-left))
    # Low minus high contact force. A negative difference cannot help
    # since the projected separation is positive throughout this window.
    diff = np.maximum(0,-f.law.wall_stiffness_n_per_m*f.span/2*np.sin(left-neutral-.02))
    # For 0 <= N <= force, maximise
    # N*arm + min(diff, fraction*N)*span/2 at its endpoints or breakpoint.
    knee = np.minimum(force,diff/fraction)
    wall = np.maximum(0,np.maximum(knee*(arm+fraction*f.span/2),
                      force*arm+np.minimum(diff,fraction*force)*f.span/2))
    return wall+f.weight*(base[1]*np.sin(left)+base[2]*np.cos(left)+hypot(*base[1:])*(right-left))


def necessary(ref,profile,origin,box,steps=160):
    params = contact(ref)
    f,lo,hi = params[0],params[-2],params[-1]
    shift = V.sub(profile[origin],profile['waist'])
    g,kg = ref['gravity'],box['kg']
    if abs(f.kg*.45+kg-ref['upperKg'])>1e-8:
        raise ValueError('Mass split')
    def gravity(k,value):
        return g*(f.kg*.45*f.original[k]+kg*(shift[k]+value)/1000)
    amin,amax = [gravity(1,y) for y in box['y']]
    absb = max(abs(gravity(2,z)) for z in box['z'])
    limit = bounds.PLAN['upperWindowRad']
    if not (0<amin<=amax and limit<1.57 and
            bounds.spring(f,limit-max(abs(lo),abs(hi)))>hypot(amax,absb)):
        raise ValueError('Check angle and gravity bounds')
    angles = np.linspace(lo,hi,steps+1)
    left,right = angles[:-1,None],angles[1:,None]
    # Use relative joint angle as the second independent variable.
    offsets = np.linspace(-limit-hi,limit-lo,16*steps+1)
    spring = np.asarray([bounds.spring(f,a) for a in offsets])
    floor = -external(params,left,right)
    possible = spring[1:]>=floor-1e-7
    lower = np.maximum(-limit,left+offsets[:-1])
    upper = np.minimum(limit,right+offsets[1:])
    possible &= lower<=upper+1e-10
    # Gravity must supply at least the required torque. Relax its vertical
    # component upward, then invert the positive cosine coefficient.
    needed = np.maximum(spring[:-1],floor)-np.where(upper<0,amin,amax)*np.sin(upper)-1e-7
    divisor = np.where(needed<0,np.minimum(np.cos(lower),np.cos(upper)),1.)
    z = float(((needed/divisor)[possible].min()-gravity(2,0))*1000/(g*kg))
    depth = round(z-.0001,6)
    return dict(kg=f.kg,origin=origin,minDepthMm=depth,shortfallMm=round(depth-box['z'][1],5))
