"""Check the returning sole motion, integrated floor loads and final support."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import floor_return as replay

ROOT,require,read,floor = replay.ROOT,replay.require,replay.read,replay.floor
OUTPUT = 'project/landing-check.json'


def sources():
    return {**replay.sources(),'scripts/landing_check.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def run(job):
    kg,profile,dt = job
    advance = floor.advance
    tick = 0
    first = None
    count = round(.05/dt)
    impulses = []
    loss = 0.
    peak = 0.
    separation = 0.
    in_air = 0
    start_feet = None
    last_feet = None
    def observe(ctx,m,q,v,paid,speed,step,mu):
        nonlocal tick,first,loss,peak,separation,in_air,start_feet,last_feet
        out,r = advance(ctx,m,q,v,paid,speed,step,mu)
        require(step==dt,'Step changed')
        if not tick or tick*dt>=12:
            # Evaluate both sole edges in world coordinates before the step.
            joint = floor.turn(m.lower,q[2])
            arms = [floor.turn(p,q[2]-m.flat) for p in m.sole]
            last_feet = [float(q[1]+joint[1]+a[1]) for a in arms]
            if tick==0:
                start_feet = last_feet
            elif first is None and r['floor']>1e-7:
                edge = int(r['front']>r['rear'])
                first = dict(tick=tick,edge=['rear','front'][edge],
                             verticalMps=float(v[0]-(joint[1]+arms[edge][1])*v[2]),
                             gapMm=1000*r['gap'],loadN=r['floor'])
            if first is not None:
                if tick-first['tick']<count:
                    impulses.append(r['floor']*dt)
                    loss += r['work']
                    peak = max(peak,r['floor'])
                elif r['mode']=='free':
                    in_air += 1
                    separation = max(separation,r['gap']*1000)
        tick += 1
        return out,r
    # Each process owns one model. Observe the existing step without editing it.
    with patch.object(floor,'advance',observe):
        result = replay.run(job)
    trace = result.pop('trace')
    if first:
        require(abs(first['tick']*dt-result['firstTouch']['s'])<1e-9,'Different contact time')
    result['observation'] = dict(first=first,windowS=len(impulses)*dt,impulseNs=sum(impulses),
        peakN=peak,windowFloorWorkJ=loss,freeAfterWindowS=in_air*dt,maxGapAfterWindowMm=separation,
        edgeShiftMm=[(x-y)*1000 for x,y in zip(last_feet,start_feet,strict=True)])
    result['trace'] = [{k:x[k] for k in ('s','riseMm','gapMm','loadN','wallN','pullN','actualMm','packJ')}
                       for i,x in enumerate(trace) if i%4==0 or i==len(trace)-1]
    return result


def report():
    identity = sources()
    jobs = [(kg,'middle',dt) for dt in reversed(replay.timed.STEPS) for kg in (60,120,90)]
    with ProcessPoolExecutor(max_workers=6) as pool:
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
