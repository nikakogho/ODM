"""Check simultaneous left and right observables before every free-flight step."""
import numpy as np
from numba import njit

from scripts import nine_descent_replay as prior, nine_spatial_sole as soles

hold = prior.hold


@njit
def readings(y,p,origin,rings,props,paid,speed,dy,dt,radius):
    R = hold.rotate(y[3:7])
    left,right = soles.clearance(y,origin,rings)
    side = np.zeros(2)
    for i in range(4):
        v = R@p.tips[i]
        depth = y[2]+v[2]-p.wallZ
        inward = y[13]+hold.cross(y[14:17],v)[2]
        if depth>0.:
            side[i%2] += min(p.wallCap,p.wallK*depth+p.wallC*max(0.,inward))
    ea,term,cable_c,term_c = props
    k = 1./(paid/ea+1./term)
    c = k*k*(cable_c*(paid/ea)**2+term_c/term**2)
    pull = np.zeros(2)
    x = 0.
    for i in range(2):
        arm = R@p.eyes[i]
        x += .5*(y[0]+arm[0])
        d = p.anchors[i]-y[:3]-arm
        span = np.sqrt(d@d)
        extension = span-paid
        rate = -d@(y[11:14]+hold.cross(y[14:17],arm))/span-speed
        if extension>0.:
            pull[i] = max(0.,k*extension+c*rate)
    # In a semi-implicit step the centre translates with v_next and the
    # rotation follows omega_next. Use the path length, not just endpoint
    # heights, to guard both complete feet over this candidate step.
    w = y[14:17]
    arm = R@p.rL
    accel = dy[11:14]+hold.cross(dy[14:17],arm)+hold.cross(w,hold.cross(w,arm))
    vy = y[12]+hold.cross(w,arm)[1]+dt*accel[1]
    angular = w+dt*dy[14:17]
    bound = dt*(max(0.,-vy)+np.sqrt(angular@angular)*radius)
    return np.array([left*1000,right*1000,side[0],side[1],pull[0],pull[1],x*1000,bound*1000])


@njit(nogil=True,cache=True)
def integrate(y,p,origin,rings,props,commands,dt,radius):
    log = np.empty((len(commands),8))
    min_margin = np.full(5,1.e15)
    count = stop = 0
    for i in range(len(commands)):
        paid,speed = commands[i]
        dy,obs = prior.variable(y,p,props,paid,speed)
        min_margin = np.minimum(min_margin,obs[2:7])
        v = readings(y,p,origin,rings,props,paid,speed,dy,dt,radius)
        log[i] = v
        count = i+1
        if min(min_margin)<=0.:
            stop = 2
            break
        if min(v[0],v[1])<=2*v[7]:
            stop = 1
            break
        if i==len(commands)-1:
            break
        y = prior.matched(y,p,dy,dt)
    return log[:count],min_margin,stop,y
