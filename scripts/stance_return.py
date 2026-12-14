"""Compare a hindsight stance reference and one simulated observation on return."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import return_stance as stance

checks,ROOT,require,read = stance.checks,stance.ROOT,stance.require,stance.read
replay,floor = checks.replay,checks.floor
OUTPUT = 'project/stance-return.json'


def sources():
    previous = stance.sources()
    require(previous==read(stance.OUTPUT)['sources'],'Changed stance calculation')
    return {**previous,**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            (stance.OUTPUT,'scripts/stance_return.py')}}


def estimate(length,pull,desired,law):
    """At rest and with fixed endpoints, invert the replay's series spring law."""
    ea = law.base.axial_rigidity_ea_n
    k = law.termination_stiffness_n_per_m
    span = length*(1+pull/ea)+pull/k
    return (span-desired/k)/(1+desired/ea)


def finish(t,match,target):
    x = min(1.,max(0.,t-22.))
    return (match+(target-match)*x**3*(10+x*(-15+6*x)),
            (target-match)*30*x*x*(1-x)**2)


def run(job):
    kg,dt,method = job
    baseline = next(r for r in read(checks.OUTPUT)['runs'] if r['kg']==kg and r['dt']==dt)
    schedule,advance = replay.schedule,floor.advance
    tick = 0
    sample = {}
    pause = []
    after = []
    initial_load = None
    target = None
    if method=='hindsight':
        # The original interrupted run supplies the returned sole position.
        row = next(x for x in read(stance.OUTPUT)['cases'] if x['kg']==kg and x['dt']==dt)
        target = row['after']['paidMm']/1000
    else:
        require(method=='sample','Unknown comparison')

    def observe(ctx,m,q,v,paid,speed,step,mu):
        nonlocal tick,target,initial_load
        out,r = advance(ctx,m,q,v,paid,speed,step,mu)
        t = tick*step
        require(step==dt,'Step changed')
        if tick==0:
            initial_load = r['floor']
        if tick==round(22/dt):
            a = ctx[0].i21.a5b
            sample.update(s=t,paidMm=paid*1000,pullN=r['pull'],speed=speed)
            if method=='sample':
                target = float(estimate(paid,r['pull'],a.drive.tail_tension_n,a.cable))
        if t>=22:
            after.append((r['pull'],r['floor'],r['gap']))
        if t>=23:
            pause.append((r['pull'],r['floor'],r['wall'],speed))
        tick += 1
        return out,r

    def command(t,start,match):
        # At the common endpoint the old and new curves have zero velocity.
        # The first use of the sample is strictly after it has been taken.
        if t<=22:
            return schedule(t,start,match)
        require(target is not None,'No observation')
        return finish(t,match,target)

    # Per-process observation and request, preserving the original integrator.
    with patch.object(replay,'schedule',command),patch.object(floor,'advance',observe):
        result = checks.run((kg,'middle',dt))
    require(result['trace'][:221]==baseline['trace'][:221] and
            result['firstTouch']==baseline['firstTouch'],'Changed approach')
    require(result['observation']['impulseNs']==baseline['observation']['impulseNs'],
            'Changed touchdown')
    result.update(method=method,sample=sample,targetMm=target*1000,initialLoadN=initial_load,
                  minimumPullAfter22N=min(x[0] for x in after),minimumFloorAfter22N=min(x[1] for x in after),
                  maximumGapAfter22Mm=max(x[2] for x in after)*1000,pause=None)
    if pause:
        result['pause'] = dict(count=len(pause),minPullN=min(x[0] for x in pause),
            maxPullN=max(x[0] for x in pause),maxLoadErrorN=max(abs(x[1]-initial_load) for x in pause),
            maxSpeed=max(abs(x[3]) for x in pause),minWallN=min(x[2] for x in pause))
    return result


def report():
    identity = sources()
    jobs = [(kg,dt,method) for dt in reversed(replay.timed.STEPS)
            for kg,method in ((90,'hindsight'),(90,'sample'),(60,'sample'),(120,'sample'))]
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        runs = list(pool.map(run,jobs,timeout=600))
    require(identity==sources(),'Changed inputs')
    return dict(sources=identity,runs=runs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
