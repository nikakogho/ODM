"""Check the standing tension at the observed sole location across both pivots."""
from hashlib import sha256
from math import degrees,hypot,radians

from scipy.optimize import brentq

from scripts import nine_floor as ref

f,b,p,require = ref.f,ref.b,ref.f.p,ref.require
drive = f.r.drive
slip = drive.slip


def sources():
    pin = ref.sources()
    require(b.read(ref.OUTPUT)['sources']==pin,'Changed floor comparison')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (ref.OUTPUT,'scripts/nine_stance.py')}}


def solve(m,cfg,location,step=.01):
    targets = slip.targets(m,location)
    tail = cfg['drive']['tail_tension_n']
    end = p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0]
    dx = end[0]-cfg['geometry']['left_eye_lower_local_m'][0]
    def test(offset,j):
        # At fixed orientation the floor height and edge location fix the line direction.
        # Impose the starting tension directly, without assuming a unique pitch solution.
        angle = m.flat+radians(offset)
        base = m.solve(angle,0.,j)
        z = targets[j]-base['contact']
        y0,z0 = slip.turn(m.eye,angle)
        dy = m.anchor[0]-base['y']-y0
        chord = hypot(dx,dy,m.anchor[1]-z-z0)
        share = 2*tail*dy/(m.weight*chord)
        q = slip.fixed.fixed(m,share,angle,j,targets[j])
        return dict(q,share=share,mode='front' if j else 'rear')
    back,front = (test(0.,j) for j in (0,1))
    roots = []
    if back['pitch']>=0>=front['pitch']:
        cop = front['contact']+front['pitch']/front['ground']
        roots.append(dict(front,contact=cop,mode='flat',pitch=0.))
    for j in (0,1):
        left = 0.
        previous = test(left,j)['pitch']
        for i in range(1,round(4/step)+1):
            right = (2*j-1)*i*step
            value = test(right,j)['pitch']
            if previous*value<0 or value==0:
                a = brentq(lambda v:test(v,j)['pitch'],*sorted([left,right]),xtol=1e-13)
                roots.append(test(a,j))
            left,previous = right,value
    result = []
    for q in roots:
        length,pull,chord = drive.prior.equal.line.measure(m,q,q['share'],cfg['cable'],dx)
        require(abs(pull-tail)<1e-6 and abs(slip.location(m,q)-location)<1e-9
                and abs(q['pitch'])<1e-7,'Invalid root')
        reasons = []
        if abs(q['horizontal'])>.3*q['ground']:
            reasons.append('friction')
        if abs(q['upper']-q['lower'])>=m.limit:
            reasons.append('joint')
        if sum(q['rows'])<=0:
            reasons.append('off wall')
        result.append(dict(pose=q,tiltDeg=degrees(q['lower']-m.flat),paidMm=1000*length,
                           rowsLoaded=sum(x>0 for x in q['rows']),reasons=reasons))
    return result


def select(roots):
    eligible = [r for r in roots if not r['reasons']]
    require(len(eligible)==1,'No unique wall-supported equilibrium in the sweep')
    return eligible[0]


def case(pair,row):
    branch,kg,name = pair['branch'],pair['kg'],pair['shape']
    return kg,name,row['dt'],branch


def baselines():
    return [(pair,row) for pair in b.read(ref.OUTPUT)['pairs'] if pair['complete']
            and pair['name']!='old' for row in pair['runs']]
