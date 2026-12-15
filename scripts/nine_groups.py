"""Evaluate whole equipment groups under the previous full-support balance criterion."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import sin,cos
from pathlib import Path
from scipy.optimize import brentq

from scripts import nine_around as around

b = around.balance
ROOT,read,require = b.ROOT,b.read,b.require
OUTPUT = 'project/nine-groups.json'
WEIGHTS = dict(brake=3.50,limiter=2.48,drive=1.42,controller=.8,other=1.2,power=2.50)
SCENARIOS = ('centred','rear','forward')


def sources():
    require(b.sources()==read(b.OUTPUT)['sources'],'Changed balance ledger')
    return {**around.sources(),'scripts/nine_groups.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def centre(items):
    weights = [WEIGHTS[v['key']] for v in items]
    require(len(items)==9 and abs(sum(weights)-19.3)<1e-9,'Changed inventory')
    return tuple(sum(w*v['centre'][i] for w,v in zip(weights,items))/sum(weights) for i in range(3))


def margin(base,angle):
    return base.limit+b.reference(base,angle)['pitch']/base.spring


def interval(base):
    # Limit the forward side by the existing joint law, keeping the endpoint open.
    lo,hi = b.window(base)
    if margin(base,hi)<=0:
        hi = brentq(lambda a:margin(base,a),lo,hi,xtol=1e-14)-1e-10
    require(lo<base.flat<hi and margin(base,hi)>0,'Invalid angle window')
    return lo,hi


def prepare():
    previous = read(b.OUTPUT)
    info = b.inventory()
    require(previous['inventory']==info,'Changed mass split')
    refs = {(r['kg'],r['profile']):r for r in read(b.path.OUTPUT)['cases']}
    tests = []
    for old in previous['cases']:
        kg,p = old['kg'],old['profile']
        base = b.path.pitch.Model(**refs[kg,p]['model'])
        require(abs(b.share(base.balance(1.))-old['controlShare'])<1e-10,'Changed centred control')
        lo,hi = interval(base)
        for mode in around.MODES:
            height,rear = b.geometry(base,info,p,mode)
            high,low = [b.boundary(base,a,height,info['boxKg']) for a in (lo,hi)]
            prior = old['layouts'][mode]
            require(low<0<high<rear and abs(high-prior['limitRearMm'])<1e-7 and
                    abs(rear-prior['boxRearMm'])<1e-7,'Changed signed window')
            tests.append((mode,p,base,height,lo,hi,low,high))
    return info,tests


def equilibrium(base,height,lo,hi,effective,items):
    def residual(a):
        torque = -b.reference(base,a)['pitch']
        pitch = a+torque/base.spring
        return base.gravity*(base.upperMass*height*sin(pitch)-19.3*effective*.001*cos(pitch))-torque
    angle = brentq(residual,lo,hi,xtol=1e-14)
    actual = b.placed(base,height,effective,19.3)
    q = actual.solve(angle,1.,b.edge(angle,base))
    require(abs(q['pitch'])<1e-7 and b.share(q)>=b.MIN_SHARE-1e-8 and
            abs(q['upper']-angle)<base.limit,'Unbalanced recovered root')
    # Frontmost extent of each torso-aligned box at this static pitch.
    joint = q['z']+b.path.pitch.turn(base.lower,angle)[1]
    s,c = sin(q['upper']),cos(q['upper'])
    wall = (base.wall-joint)*1000
    gap = min(wall-v['centre'][1]*s-v['centre'][2]*c-
              (abs(s)*v['mm'][1]+abs(c)*v['mm'][2])/2 for v in items)
    return dict(weakPct=100*b.share(q),wallMm=gap,lower=angle,upper=q['upper'])


def evaluate(info,tests,data,hits,mode,code):
    layouts = {p:around.arrange(row['layouts'][mode],code) for p,row in data.items()}
    clash = sum(bool(around.overlaps(items)) for items in layouts.values())
    flags = around.blocked(hits,mode,code)
    passed = Counter()
    clearances = []
    shares = []
    errors = Counter()
    details = []
    for key,p,base,height,lo,hi,low,high in tests:
        if key!=mode:
            continue
        items = layouts[p]
        _,y,z = centre(items)
        require(abs(y-info['layouts'][mode]['heightMm'])<1e-7,'Moved vertically')
        delta = info['remainingUpperKg']*info['planesMm'][p]/info['boxKg']
        checks = {}
        for scenario,offset in zip(SCENARIOS,(0,delta,-delta),strict=True):
            effective = -z+offset
            if effective<low or effective>high:
                errors[scenario+('Front' if effective<low else 'Rear')]+=1
                continue
            solution = equilibrium(base,height,lo,hi,effective,items)
            checks[scenario] = solution
            passed[scenario]+=1
            clearances.append(solution['wallMm'])
            shares.append(solution['weakPct'])
        details.append(dict(kg=base.kg,shape=p,rearMm=-z,lowMm=low,highMm=high,
                            sensitivityMm=delta,solutions=checks))
    return dict(mode=mode,code=code,moved=sum(s!='B' for s in code),clash=clash,
                any=flags['any'],standing=flags['standing'],kinds=flags['kinds'],
                passes=[passed[k] for k in SCENARIOS],failed=dict(sorted(errors.items())),
                minWallMm=min(clearances,default=None),weakPct=min(shares,default=None)),details


def report(data=None):
    pin = sources()
    info,tests = prepare()
    if data is None:
        data = around.geometry()
    hits = around.lookup(data)
    rows,selected = [],[]
    for mode in around.MODES:
        for code in around.options():
            row,details = evaluate(info,tests,data,hits,mode,code)
            rows.append(row)
            if row['passes'][0]==9 and not row['clash'] and not row['any'] and row['minWallMm']>0:
                selected.append(dict(mode=mode,code=code,cases=details))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,order=around.ORDER,scenarios=list(SCENARIOS),rows=rows,selected=selected,
                recordedClearance=None,loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(result+'\n')
