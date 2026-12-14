"""Incremental Coulomb grip and slip in the existing unoccupied sagittal balance model."""
from math import radians

from scipy.optimize import brentq

from scripts import foot_offset as offset

fixed,path = offset.fixed,offset.path
pitch,turn,require = fixed.pitch,fixed.turn,fixed.require
FORCE_TOL = 1e-7
POS_TOL = 1e-10


def location(m,q):
    # Coordinate of the rear edge when flat. Rotation about either edge
    # leaves this coordinate unchanged. Opposite pivots meet through flat.
    j = int(q['mode']=='front')
    return q['z']+turn(m.lower,q['lower'])[1]+turn(m.sole[j],q['lower']-m.flat)[1]-(m.sole[j][1]-m.sole[0][1])


def targets(m,s):
    return [s,s+(m.sole[1][1]-m.sole[0][1])]


def sliding_pose(m,f,a,j,H):
    # Prescribe signed floor force and solve horizontal equilibrium for
    # zero, one or two active wall rows. Vertical floor force is unchanged.
    q = m.solve(a,f,j)
    y = q['y']
    ey,ez = turn(m.eye,a)
    tips = [turn(v,a) for v in m.tips]
    limits = [m.wall-v[1] for v in tips]
    k = m.stiffness
    slope = f*m.weight/(m.anchor[0]-y-ey)
    target = m.anchor[1]-ez
    z = (slope*target+H+k*min(limits))/(slope+k)
    if z<min(limits):
        require(slope>0,'Detached wall without a line force')
        z = target+H/slope
    elif z>max(limits):
        z = (slope*target+H+k*sum(limits))/(slope+2*k)
    return fixed.fixed(m,f,a,j,z+q['contact'])


def slide(m,f,H):
    back,front = [sliding_pose(m,f,m.flat,j,H) for j in (0,1)]
    if back['pitch']>=0>=front['pitch'] and f<1:
        return dict(front,mode='flat',contact=front['contact']+front['pitch']/front['ground'],pitch=0.)
    j = int(front['pitch']>0)
    limit = m.flat+radians(1 if j else -1)
    def sample(a):
        return sliding_pose(m,f,a,j,H)
    a = brentq(lambda x:sample(x)['pitch'],*sorted([m.flat,limit]),xtol=1e-14)
    return dict(sample(a),mode=('rear','front')[j])


def advance(m,f,mu,s):
    require(0<=f<=1 and mu>=0,'Outside model')
    demand = fixed.balance(m,f,targets(m,s))
    limit = mu*demand['ground']
    H = demand['horizontal']
    if abs(H)<=limit+FORCE_TOL:
        q = demand
        direction = 0
    else:
        direction = 1 if H<0 else -1
        q = slide(m,f,-direction*limit)
    current = location(m,q)
    dz = current-s
    require(abs(q['pitch'])<FORCE_TOL and abs(q['normal']+q['horizontal']-sum(q['rows']))<FORCE_TOL,
            'Unbalanced state')
    require(abs(q['horizontal'])<=limit+FORCE_TOL,'Excess friction')
    if direction:
        require(abs(q['horizontal']+direction*limit)<FORCE_TOL,'Off sliding boundary')
        require(direction*dz>=-POS_TOL,'Slip sign conflict')
    else:
        require(abs(dz)<POS_TOL,'Unwanted slip')
        current = s
    return dict(q,s=current,delta=current-s,direction=direction,trialN=H)


def solve(m,mu,steps):
    s = location(m,m.balance(0.))
    for i in range(steps+1):
        q = advance(m,i/steps,mu,s)
        yield q
        s = q['s']
