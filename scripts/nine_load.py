"""Rebalance the retained frame with added mass at the two existing upper boxes."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import json
from math import hypot
from pathlib import Path

from scripts import nine_expand_cases as study, nine_power as previous

b,require,d = study.b,study.require,study.cases.d
p = d.p
OUTPUT = 'project/nine-load.json'


def sources():
    pin = previous.sources()
    require(pin==b.read(previous.OUTPUT)['sources'],'Changed evidence')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest() for k in
                     (previous.OUTPUT,'scripts/nine_load.py','scripts/nine_load_check.py')}}


@dataclass
class Loaded(p.pitch.Model):
    gearKg: float

    @property
    def weight(self):
        return (self.kg+self.gearKg)*self.gravity

    def solve(self,a,f,edge,*,upper=None):
        # The archived solver uses self.weight for forces but divides the first
        # moment by kg + 30. Correct the centre before testing either sole edge.
        q = super().solve(a,f,edge,upper=upper)
        if self.gearKg!=30:
            z = p.pitch.turn(self.lower,a)[1]+p.pitch.turn(self.upper,q['upper'])[1]
            centre = z*self.upperMass/(self.kg+self.gearKg)
            shift = centre-q['centre']
            q['pitch'] += self.weight*shift
            q['centre'] = centre
            if q['ground']:
                q['required'] += self.weight*shift/q['ground']
        return q


def brake_position(shape):
    layout = b.read('project/nine-boxes.json')['layouts']['flat']['items']
    left,right = [x['centre'] for x in layout if x['key']=='brake']
    plane = b.inventory()['planesMm'][shape]
    require(left[0]==-right[0] and left[1:]==right[1:],'Asymmetric comparison')
    return left[1]/1000,(left[2]-plane)/1000


def with_mass(base,position,extra):
    require(extra>=0,'Unexpected credit')
    upper = base.upperMass+extra
    centre = tuple((base.upperMass*x+extra*y)/upper for x,y in zip(base.upper,position,strict=True))
    require(upper*base.gravity*hypot(*centre)<base.spring,'Recheck torso uniqueness')
    return Loaded(**dict(vars(base),upperMass=upper,upper=centre if extra else base.upper,
                         gearKg=30+extra))


def sweep(base,m,check):
    heel = d.n.start(m)
    summary = dict(heelMm=heel,checked=0,stop=None,fullShare=None,trace=None)
    if heel<=0:
        return dict(summary,stop='flat start',stopAt=0)
    rows,checks = [],[]
    for i in range(p.STEPS+1):
        share = i/p.STEPS
        try:
            q = m.balance(share,span=.08)
        except ValueError as exc:
            if 'different signs' not in str(exc):
                raise
            return dict(summary,checked=i,stop='angle bracket',stopAt=share)
        if m.gearKg==30:
            require(q==base.balance(share,span=.08),'Changed control pose')
        if abs(q['upper']-q['lower'])>=m.limit or abs(q['pitch'])>1e-7:
            return dict(summary,checked=i,stop='joint or moment',stopAt=share)
        if i==p.STEPS and (sum(q['rows'])<=0 or b.share(q)<b.MIN_SHARE):
            return dict(summary,checked=i,stop='wall share',stopAt=share)
        if check:
            checks.append(check(q,share))
        rows.append(p.record(m,q,i))
    require(abs(q['lower']-d.n.endpoint(m,0.)['lower'])<1e-8,'Endpoint disagrees')
    summary.update(checked=len(rows),trace=p.summarize(rows),fullShare=b.share(q),
                   start=rows[0],quarter=rows[50],end=rows[-1])
    if checks:
        summary['maxima'] = dict(zip(('linear','angular','torqueNm','wallUtilization'),
                                     map(max,zip(*checks)),strict=True))
    return summary


@lru_cache(maxsize=1)
def reference():
    # The archived simulation wraps a delegated object that cannot be unpickled.
    # Reconstruct it once per worker and send only primitive job data.
    from scripts import nine_load_check
    return nine_load_check.original()


def solve_case(job):
    original,kg,shape,pairs,control = job
    if original is True:
        original = reference()
    cfg,base,tips,_ = study.transfer(kg,shape)
    position = brake_position(shape)
    lower = kg+30-base.upperMass
    results = []
    for pair in pairs:
        model = with_mass(base,position,pair-pairs[0])
        require(abs(kg+model.gearKg-model.upperMass-lower)<1e-9,'Changed lower mass')
        check = None
        if original is not None:
            from scripts import nine_load_check
            check = nine_load_check.make_checker(original,cfg,model,tips,shape)
        trial = sweep(base,model,check)
        if pair==pairs[0]:
            require(not trial['stop'] and abs(trial['heelMm']-control['heelMm'])<1e-9 and
                    abs(trial['fullShare']-control['fullShare'])<1e-8,'Archive mismatch')
        results.append(dict(trial,kg=kg,shape=shape,gearKg=model.gearKg,pairKg=pair,
                            position=position,upper=model.upper,upperKg=model.upperMass,lowerKg=lower))
    return results


def jobs(original):
    weights = b.read('project/nine-weights.json')['scenarios']
    pairs = [r['pairKg'] for r in weights['maker']+weights['technical']]
    require(pairs==[7,8.46,8.56] and p.STEPS==200,'Changed inputs')
    previous_rows = b.read('project/nine-spans-replay.json')['reports']['sameJunction']['results']
    require({(r['kg'],r['shape']) for r in previous_rows}==
            {(k,n) for k in (60,90,120) for n in ('short','middle','tall')} and
            len(previous_rows)==9,'Incomplete controls')
    return [(original,r['kg'],r['shape'],pairs,r['geometry']) for r in previous_rows]


def report():
    pin = sources()
    work = jobs(True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = [r for batch in pool.map(solve_case,work,timeout=480) for r in batch]
    require(pin==sources() and len(rows)==27,'Incomplete comparison')
    return dict(sources=pin,rows=rows,steps=p.STEPS,checks=sum(r['checked'] for r in rows),
                loadedMotion=None,physicalFit=None,installedMass=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(data,fp,indent=2,allow_nan=False)
        fp.write('\n')
