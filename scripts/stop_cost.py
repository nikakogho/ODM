"""Compare archived virtual stopping work and separate catalogue allowances."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import return_energy as energy, joint_cost as joint

ROOT,read,require = energy.ROOT,energy.READ,energy.require
OUTPUT = 'project/stop-cost.json'
INPUT = 'project/stop-inputs.json'


def sources():
    require(read(energy.OUTPUT)['sources']==energy.sources(),'Changed interruption study')
    require(read(joint.OUTPUT)==joint.report(),'Changed inventory')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            (INPUT,energy.OUTPUT,joint.OUTPUT,'project/budget.json','scripts/stop_cost.py')}


def window(work,angle,dt,ms,comparison=0.):
    """Maximise work above a fixed reference over a contiguous interval."""
    n = round(ms/(1000*dt))
    require(0<n<=len(work) and abs(n*dt*1000-ms)<1e-8,'Bad window')
    sums = np.convolve(work,np.ones(n),'valid')
    angles = np.convolve(np.abs(angle),np.ones(n),'valid')
    gap = sums-comparison*angles
    i = int(np.argmax(np.where(angles>0,gap,-np.inf)))
    distance = float(angles[i])
    require(distance>0,'No recorded motion')
    return dict(ms=ms,startAfterS=i*dt,workJ=float(sums[i]),angleRad=distance,
                effectiveNm=float(sums[i]/distance),meanW=float(sums[i]/(dt*n)),
                comparisonNm=comparison,gapJ=float(gap[i]))


def reduce_run(folder,r):
    dt,kg = r['dt'],r['kg']
    if dt==energy.cases.PLAN['fineStep']:
        folder = folder/'fine'
    path = folder/'loss'/f'{kg}-0-{round(dt*1e6)}.energy.npz'
    with np.load(path,allow_pickle=False) as file:
        values = file['trace']
        require(tuple(file['columns'])==energy.cases.COLUMNS and
                sha256(values.tobytes()).hexdigest()==r['traceHash'],'Changed energy trace')
    period = r['periods']['interrupted']
    start,end = round(period['startS']/dt),round(period['stopS']/dt)
    cols = dict(zip(energy.cases.COLUMNS,values[start:end].T,strict=True))
    require(end==len(values) and np.array_equal(cols['time'],np.arange(start,end)*dt),'Wrong clock')
    rating = read(INPUT)['serviceExample']['dynamicNm']
    sides = {}
    for side in energy.cases.SIDES:
        work = cols[side+'_brake_work_j']
        angle = cols[side+'_angle']
        require(np.all(angle<=0) and np.all(work>=0) and np.all(work[angle==0]==0),'Recheck direction')
        require(abs(work.sum()-period['sides'][side]['brakeJ'])<1e-8,'Different brake work')
        # The coupled model charges motor friction on total travel even when
        # the signed displacement would cancel across a reversal inside a tick.
        friction = cols[side+'_motor_friction_j']
        error = float(np.max(np.abs(friction-1.728*np.abs(angle))))
        require(error<1e-12,'Recheck friction or within-step reversal')
        sides[side] = dict(workJ=float(work.sum()),angleRad=float(-angle.sum()),frictionErrorJ=error,
                           peaks=[window(work,angle,dt,n) for n in (10,25,50)],
                           gaps=[window(work,angle,dt,n,rating) for n in (10,25,50)])
    return dict(kg=kg,dt=dt,traceHash=r['traceHash'],numerical=r['numerical'],sides=sides)


def compare():
    inventory,budget,spec = read(joint.OUTPUT),read('project/budget.json'),read(INPUT)
    rows = {}
    for key in ('staticExample','serviceExample'):
        example = spec[key]
        pair = 2*example['kg']
        prices = None
        if example['unitUsd'] is not None:
            prices = {}
            price = 2*joint.cents(example['unitUsd'])
            for length,row in inventory['rows'].items():
                new = joint.cents(row['newUsd'])+price
                total = new+joint.cents(budget['paid'])
                room = joint.cents(budget['target'])-total
                prices[length] = dict(pairUsd=price/100,newUsd=new/100,withPaidUsd=total/100,
                    roomUsd=room/100,beforeLimiterUsd=(room+joint.cents(inventory['limitersUsd']))/100)
        rows[key] = dict(name=example['name'],pairKg=pair,prices=prices,
                         partialOverKg=round(inventory['partialOverKg']+pair,8),
                         allowanceCaseKg=round(inventory['allowanceCaseKg']+pair,6),
                         installedKg=None,totalUsd=None,additionalUsd=None,compatible=None)
    return rows


def report(folder):
    pin = sources()
    runs = [reduce_run(folder,r) for r in read(energy.OUTPUT)['rows'] if r['mode']=='loss']
    options = compare()
    require(sources()==pin,'Changed data during calculation')
    return dict(sources=pin,runs=runs,options=options)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('folder','output'):
        parser.add_argument('--'+arg,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
