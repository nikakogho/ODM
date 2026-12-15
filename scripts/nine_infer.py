"""Compare two static inversions without giving either the recorded sole position."""
from math import radians,sqrt
from scipy.optimize import brentq
from scripts import nine_revised as ref

s,b,require = ref.cases.s,ref.b,ref.require
METHODS = ('pitch','floor')


def invert(m,cfg,paid_mm,pull,load,step=.01):
    # Invert the static extension law. Dynamic line damping is deliberately absent.
    cable = cfg['cable']
    length = paid_mm*.001*(1+pull/cable['ea_n'])+pull/cable['termination_stiffness_n_per_m']
    anchor = s.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0]
    dx = anchor[0]-cfg['geometry']['left_eye_lower_local_m'][0]
    roots = {name:[] for name in METHODS}
    def sample(deg,edge,sign):
        a = m.flat+radians(deg)
        zero = m.solve(a,0,edge)
        ey,ez = s.slip.turn(m.eye,a)
        dy = m.anchor[0]-zero['y']-ey
        sq = length*length-dx*dx-dy*dy
        share = 2*pull*dy/(m.weight*length)
        if sq<0 or not 0<=share<=1:
            return None
        z = m.anchor[1]-ez-sign*sqrt(sq)
        pose = s.slip.fixed.fixed(m,share,a,edge,z+zero['contact'])
        return dict(pose,share=share,mode='front' if edge else 'rear',
                    floor=pose['ground']-load,deg=deg,sign=sign)
    def save(name,q):
        paid,tension,_ = s.drive.prior.equal.line.measure(m,q,q['share'],cable,dx)
        require(abs(paid*1000-paid_mm)<1e-7 and abs(tension-pull)<1e-7,'Line mismatch')
        reasons = []
        if abs(q['horizontal'])>.3*q['ground']+1e-8:
            reasons.append('friction')
        # A flat start with no wall pressure remains a valid comparison.
        if abs(q['upper']-q['lower'])>=m.limit:
            reasons.append('joint')
        require(abs(q[name])<1e-7,'Root residual')
        roots[name].append(dict(mode=q['mode'],deg=q['deg'],sign=q['sign'],
            positionM=s.slip.location(m,q),floorErrorN=q['floor'],pitchNm=q['pitch'],
            frictionN=q['horizontal'],groundN=q['ground'],wallN=sum(q['rows']),reasons=reasons))
    for sign in (-1,1):
        rear,front = [sample(0,j,sign) for j in (0,1)]
        if rear and front and rear['pitch']>=0>=front['pitch']:
            flat = dict(rear,mode='flat',pitch=0.)
            save('pitch',flat)
            if abs(flat['floor'])<1e-8:
                save('floor',flat)
        for edge in (0,1):
            prev = sample(0,edge,sign)
            for i in range(1,round(4/step)+1):
                deg = (2*edge-1)*i*step
                cur = sample(deg,edge,sign)
                if cur and prev:
                    for k in METHODS:
                        if cur[k]==0:
                            save(k,cur)
                        elif prev[k]*cur[k]<0:
                            a = brentq(lambda x:sample(x,edge,sign)[k],
                                       *sorted((prev['deg'],deg)),xtol=1e-13)
                            if abs(a)>1e-8:
                                save(k,sample(a,edge,sign))
                prev = cur
    return roots


def feasible(roots):
    return [x for x in roots if not x['reasons']]


def estimate(m,cfg,reading,step=.01):
    return invert(m,cfg,reading['paidMm'],reading['pullN'],reading['loadN'],step)


def start(m,cfg):
    tail = cfg['drive']['tail_tension_n']
    q,length = s.drive.standing(m,cfg,tail)
    return dict(paidMm=1000*length,pullN=tail,loadN=q['ground'],
                location=s.slip.location(m,q),pivot=q['mode'])
