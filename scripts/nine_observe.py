"""Invert simulated line and floor forces and compare with length-based estimates."""
import argparse
from hashlib import sha256
import json
from math import radians,sqrt
from pathlib import Path
from scipy.optimize import brentq

from scripts import nine_infer_cases as cases

inv,ref,s,b,require = cases.inv,cases.ref,cases.s,cases.b,cases.require
OUTPUT = 'project/nine-observe.json'


def sources():
    k = 'scripts/nine_observe.py'
    return {**cases.sources(),k:sha256((b.ROOT/k).read_bytes()).hexdigest()}


def forces(m,cfg,pull,load,step):
    # Impose vertical force balance first. Each tilt fixes eye height, and
    # the force ratio fixes the two possible horizontal line directions.
    anchor = s.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0]
    dx = anchor[0]-cfg['geometry']['left_eye_lower_local_m'][0]
    share = 1-load/m.weight
    slope2 = (2*pull/(m.weight-load))**2-1
    require(0<share<=1,'Invalid support')
    def test(deg,j,sign):
        a = m.flat+radians(deg)
        base = m.solve(a,0,j)
        ey,ez = s.slip.turn(m.eye,a)
        dy = m.anchor[0]-base['y']-ey
        sq = slope2*dy*dy-dx*dx
        if sq<0:
            return None
        z = m.anchor[1]-ez-sign*sqrt(sq)
        q = s.slip.fixed.fixed(m,share,a,j,z+base['contact'])
        return dict(q,mode='front' if j else 'rear',sign=sign,deg=deg)
    candidates = []
    for sign in (-1,1):
        rear,front = [test(0,j,sign) for j in (0,1)]
        if rear and front and rear['pitch']>=0>=front['pitch']:
            candidates.append(dict(rear,mode='flat',pitch=0.))
        for j in (0,1):
            prev = test(0,j,sign)
            for i in range(1,round(4/step)+1):
                deg = (2*j-1)*step*i
                q = test(deg,j,sign)
                if prev and q and (prev['pitch']*q['pitch']<0 or q['pitch']==0):
                    root = brentq(lambda v:test(v,j,sign)['pitch'],
                                  *sorted((prev['deg'],deg)),xtol=1e-13)
                    candidates.append(test(root,j,sign))
                prev = q
    out = []
    for q in candidates:
        paid,tension,_ = s.drive.prior.equal.line.measure(m,q,share,cfg['cable'],dx)
        require(abs(q['pitch'])<1e-7 and abs(q['ground']-load)<1e-7 and
                abs(tension-pull)<1e-7,'Unbalanced candidate')
        reasons = []
        if abs(q['horizontal'])>.3*load+1e-8:
            reasons.append('friction')
        if abs(q['upper']-q['lower'])>=m.limit:
            reasons.append('joint')
        out.append(dict(positionM=s.slip.location(m,q),deg=q['deg'],mode=q['mode'],sign=q['sign'],
                        paidMm=paid*1000,frictionN=q['horizontal'],wallN=sum(q['rows']),reasons=reasons))
    return out


def check_resolution(a,z):
    def shape(q):
        return q['mode'],q['sign'],q['reasons']
    require([shape(q) for q in a]==[shape(q) for q in z] and
            all(abs(x['positionM']-y['positionM'])<1e-8 for x,y in zip(a,z)),'Grid changed roots')


def survey(m,cfg,obs,dt):
    # Only provide measured fields. The recorded location enters the score below.
    paid,pull,load = (obs[k] for k in ('paidMm','pullN','loadN'))
    def candidates(step):
        return dict(inv.invert(m,cfg,paid,pull,load,step),forces=forces(m,cfg,pull,load,step))
    roots = candidates(.005)
    coarse = candidates(.01)
    for name,rows in roots.items():
        check_resolution(rows,coarse[name])
        for row in rows:
            row['errorMm'] = 1000*(row['positionM']-obs['location'])
    return dict(dt=dt,locationM=obs['location'],pivot=obs['pivot'],paidMm=paid,pullN=pull,loadN=load,roots=roots)


def sensitivity(m,cfg,obs):
    # Deterministic perturbations, not claims about sensor noise.
    rows = []
    for change in (0.,.01,.02):
        load = obs['loadN']+change
        fine = forces(m,cfg,obs['pullN'],load,.005)
        check_resolution(fine,forces(m,cfg,obs['pullN'],load,.01))
        for r in fine:
            r['lineDeltaMm'] = r['paidMm']-obs['paidMm']
            r['errorMm'] = 1000*(r['positionM']-obs['location'])
        rows.append(dict(changeN=change,candidates=fine))
    return rows


def report():
    pin = sources()
    studies = []
    for pair in b.read(ref.bias.recovery.OUTPUT)['pairs']:
        branch = 0. if pair['variant']=='original' else 1.9
        cfg,m,*_ = ref.cases.f.geometry((pair['kg'],pair['shape'],.0005,branch))
        studies.append(dict(kg=m.kg,shape=pair['shape'],variant=pair['variant'],
                       start=survey(m,cfg,inv.start(m,cfg),None),
                       readings=[survey(m,cfg,r['observation'],r['dt']) for r in pair['runs']]))
    cfg,m,*_ = ref.cases.transfer()
    readings = []
    for row in b.read(ref.OUTPUT)['results']:
        obs = row['rows'][1]['motion']['observation']
        readings.append(dict(survey(m,cfg,obs,row['dt']),sensitivity=sensitivity(m,cfg,obs)))
    studies.append(dict(kg=m.kg,shape='short',variant='revised',
                        start=survey(m,cfg,inv.start(m,cfg),None),readings=readings))
    require(sources()==pin,'Changed sources')
    return dict(sources=pin,studies=studies,sensorAccuracy=None,validatedRange=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
