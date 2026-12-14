"""Bound the 60 kg stress case over a whole interval of equipment masses."""
from functools import lru_cache
from math import hypot
import numpy as np
from scripts import weight_cases as cases

pitch = cases.pitch
pb,V = pitch.pb,pitch.V


def wall(params,left,right,divisions,weight_low):
    """Use the same midpoint for available wall force and its lever arm."""
    f,mid,radius,force,fraction,neutral,_,_ = params
    lever = V.sub(f.eye,mid)
    pad = hypot(*lever[1:])*(right-left)
    # Project the midpoint disk into vertical and wall-normal coordinates.
    # For a height interval, the nearest point to zero allows the most
    # forward travel. The lowest point allows the largest vertical arm.
    edges = np.linspace(-radius,radius,divisions+1)
    down = edges[:-1,None]
    offset = np.maximum(0,np.maximum(down,-edges[1:,None]))
    reach = np.sqrt(radius**2-offset**2)
    depth = (f.end[2]-f.law.wall_plane_z_m-lever[1]*np.sin(left)
             -lever[2]*np.cos(left)+pad+reach)
    # From support(), D <= depth, and a tensioned chord is longer than
    # its rest length. Thus H has this lower bound. W/(H+W/K) increases
    # with W, so use the high end of the mass interval throughout.
    square = f.rest**2-(f.end[0]-f.eye[0])**2-depth**2
    if np.min(square)<=0 or np.min(depth)<=0:
        raise ValueError('Line bound not established')
    K = f.law.wall_stiffness_n_per_m
    maximum = np.minimum(force,f.weight*depth/(np.sqrt(square)+f.weight/K))
    arm = lever[1]*np.cos(left)-lever[2]*np.sin(left)-down+pad
    diff = np.maximum(0,-K*f.span/2*np.sin(left-neutral-.02))
    # H <= rest + W/(2*k) since chord length >= H. This also bounds N
    # from below. At some angles zero force would be more favourable
    # than any actual two-contact equilibrium.
    depth_low = f.end[2]-f.law.wall_plane_z_m-lever[1]*np.sin(left)-lever[2]*np.cos(left)-pad-reach
    if np.min(depth_low)<=0:
        raise ValueError('No lower normal bound')
    minimum = weight_low*depth_low/(f.rest+weight_low/(2*f.k)+weight_low/K)
    if np.any(minimum>maximum):
        raise ValueError('Inconsistent normal interval')
    knee = np.clip(diff/fraction,minimum,maximum)
    def moment(normal):
        return normal*arm+np.minimum(diff,fraction*normal)*f.span/2
    torque = np.maximum.reduce([moment(knee),moment(minimum),moment(maximum)])
    return torque.max(axis=0)


@lru_cache(maxsize=512)
def window(mass_low,mass_high,steps,divisions):
    ref = control()
    contact = pitch.contact(cases.reference(ref,mass_high))
    f,lo,hi = contact[0],contact[-2],contact[-1]
    angles = np.linspace(lo,hi,steps+1)
    l,r = angles[:-1],angles[1:]
    support = wall(contact,l,r,divisions,ref['gravity']*(ref['lowerKg']+.45*f.kg+mass_low))
    # Gravity contribution outside the upper segment is affine in
    # equipment mass. Use the favourable endpoint in every pitch cell.
    def torque(kg):
        base = V.sub(V.scale(f.joint,(.45*f.kg+kg)*ref['gravity']),V.scale(f.eye,
                     (ref['lowerKg']+.45*f.kg+kg)*ref['gravity']))
        return base[1]*np.sin(l)+base[2]*np.cos(l)+hypot(*base[1:])*(r-l)
    minimum = -support-np.maximum(torque(mass_low),torque(mass_high))-1e-7
    # Invert the piecewise linear spring law. Any balancing joint must
    # have relative pitch at least this large.
    k,t,e = f.jointLaw
    delta = np.clip(minimum/k,-t,t)+(minimum-np.clip(minimum,-k*t,k*t))/(k+e)
    return f,l+delta,r+delta,minimum


@lru_cache(maxsize=1)
def control():
    ref = pb.references()[0]
    if ref['kg']!=60:
        raise ValueError('Expected the lower endpoint')
    return ref


def evaluate(profile,origin,boxes,steps=960,divisions=16):
    """Conservative necessary extra forward travel in mm.

    For one varying category, each candidate placement has first moments
    affine in its mass. The relaxed upper bound on the z moment is also
    convex: the shared-point deduction is a minimum of linear losses.
    Taking the better of two battery regions preserves convexity.
    """
    small,big = min(v['kg'] for v in boxes),max(v['kg'] for v in boxes)
    f,low,high,required = window(small,big,steps,divisions)
    g = control()['gravity']
    shift = V.sub(profile[origin],profile['waist'])
    def moments(k,key,i):
        return [g*(f.kg*.45*f.original[k]+v['kg']*(shift[k]+v[key][i])/1000) for v in boxes]
    amin,amax = min(moments(1,'y',0)),max(moments(1,'y',1))
    bmin,bmax = min(moments(2,'z',0)),max(moments(2,'z',1))
    limit = pitch.bounds.PLAN['upperWindowRad']
    if not (0<amin<=amax and bmin<=bmax<0 and limit<1.57 and
            low.min()>-limit and high.max()<limit and
            pitch.bounds.spring(f,limit-max(map(abs,f.limits)))>hypot(amax,bmin) and
            hypot(amax,bmax)<f.jointLaw[0]):
        raise ValueError('Gravity or pitch window no longer monotone')
    # On the primary pitch window cos(u)>0. Bound gravity from above
    # using bmax and the favourable height on each side of zero.
    # Its slope is strictly below spring stiffness. The greatest residual
    # therefore occurs at the minimum relative angle allowed by support.
    ceiling = (np.where(high<0,amin,amax)*np.sin(high)+
               bmax*np.minimum(np.cos(low),np.cos(high))-required)
    residual = float(ceiling.max())+1e-6
    # An extra mm could add at most g * big / 1000 to this residual.
    # Nonpositive distances indicate an inconclusive bound.
    return round(-1000*residual/(g*big)-1e-6,6)
