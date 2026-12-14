"""Compare full contact dynamics with a fixed-pose replay of the same travel change."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import equal_motion_cases as cases, drive_prices as prices

prior,ROOT,READ = cases.prior,cases.ROOT,cases.READ
require,low = prior.require,prior.base.low
OUTPUT = 'project/equal-motion.json'
SCENE = 'simulation/scenarios/integration_i2_supported_ascent_3d.json'


def sources():
    require(prices.report()==READ(prices.OUTPUT),'Changed prices')
    return {**cases.sources(),**{p:sha256((ROOT/p).read_bytes()).hexdigest()
            for p in ('scripts/equal_motion.py',SCENE,'scripts/pulse_cases.py',
                      'project/traction-inputs.json',prices.OUTPUT,'scripts/drive_prices.py')}}


def cost():
    d = READ(prices.OUTPUT)
    item = min(d['stock'],key=lambda r:r['newListedUsd'])
    gears = READ('project/traction-inputs.json')['gears']
    gear, = [g for g in gears if g['name']=='PLE080']
    spec = READ('project/price-inputs.json')['gear']
    credit = prices.cents(spec['unitUsd'])
    require(spec['model'].startswith(gear['name']+'-') and credit*2==prices.cents(d['gearPairUsd']),
            'Changed gearbox comparison')
    extra = prices.cents(item['newListedUsd'])-credit
    total = extra+prices.cents(d['paidUsd'])
    return dict(harness=item['harness'],stock=item['count'],missed=item['outside'],
                originalUsd=item['withPaidUsd'],paidUsd=d['paidUsd'],gearUsd=credit/100,
                gearRangeKg=gear['unitKg'],reducedNewUsd=extra/100,reducedPartialUsd=total/100,
                overUsd=(total-prices.cents(d['historicalUsd']))/100,benchmarkUsd=d['historicalUsd'],
                actualSavingsUsd=None,completeUsd=None,installedKg=None)


def pose_shift(original,changed):
    earlier = {f['elapsed_s']:f for f in original['frames']}
    rows = []
    for f in changed['frames']:
        t = f['elapsed_s']
        if t not in earlier:
            continue
        old = earlier[t]
        q,p = np.array(f['body_state_26'][3:7]),np.array(old['body_state_26'][3:7])
        angle = 2*np.arccos(np.clip(abs(q@p)/(np.linalg.norm(q)*np.linalg.norm(p)),0,1))
        rows.append([t,angle,1000*np.linalg.norm(np.subtract(f['com_m'],old['com_m']))])
    return dict(matches=len(rows),peakLowerDeg=np.rad2deg(max(r[1] for r in rows)),
                peakCentreMm=max(r[2] for r in rows))


def tensions(length,chord,radial,payout,cable):
    return np.array([cases.drive.e.cable_energy_port(float(l),float(d),float(v),float(u),
        cable['ea_n'],cable['termination_stiffness_n_per_m'],cable['damping_n_s_per_m'],
        cable['termination_damping_n_s_per_m'])['tension_n']
        for l,d,v,u in zip(length,chord,radial,payout,strict=True)])


def replay(raw,kg,limit):
    cfg = raw['inputs']
    ends = np.array(prior.base.trial.reference(kg)['ends'])
    cable,radius = cfg['cable'],cfg['drive']['capstan_radius_m']
    frames = raw['frames']
    initial = np.array([frames[0]['paid_length_m'][s] for s in cases.SIDES])
    rows = []
    for f in frames:
        lines = [f['lines'][s] for s in cases.SIDES]
        y = f['body_state_26']
        eyes = np.array([line['eye_m'] for line in lines])
        velocities = np.array(y[7:10])+np.cross(y[10:13],eyes-y[:3])
        delta = ends-eyes
        chord = np.linalg.norm(delta,axis=1)
        radial = -(velocities*delta).sum(axis=1)/chord
        length = np.array([line['paid_m'] for line in lines])
        payout = -radius*np.array([line['output_rad_s'] for line in lines])
        measured = np.array([line['tension_n'] for line in lines])
        T = tensions(length,chord,radial,payout,cable)
        travel = initial-length
        # Replace changes from each side's own starting length, preserving any initial offset.
        alt = tensions(initial-travel.mean(),chord,radial,np.full(2,payout.mean()),cable)
        rows.append([f['elapsed_s'],1000*(travel[0]-travel[1]),T[0]-T[1],min(alt),max(alt),
                     max(abs(T-measured)),*T])
    arr = np.array(rows)
    t,gap,diff,small,big,error,left,right = arr.T
    require(max(error)<1e-7 and t[0]==0 and np.all(np.diff(t)>0) and max(np.diff(t))<.020001,
            'Incomplete or inconsistent line reconstruction')
    peak = int(np.argmax(abs(gap)))
    bad = (small==0)|(big>limit)
    k = int(np.argmax(abs(diff)))
    return dict(frames=len(rows),maxForceErrorN=float(max(error)),peakGapMm=float(abs(gap[peak])),
                equalErrorMm=float(abs(gap[peak])/2),gapAtS=float(t[peak]),endGapMm=float(gap[-1]),
                tensionGapN=float(abs(diff[k])),tensionAtS=float(t[k]),atGapN=[left[peak],right[peak]],
                frozenAtGapN=[small[peak],big[peak]],frozenSlack=int(sum(small==0)),
                frozenOver=int(sum(big>limit)),frozenEither=int(sum(bad)),
                firstFrozenS=float(t[bad][0]) if any(bad) else None),arr


def probe(path,data,trace):
    coupled = READ(path.with_suffix('.coupled'))
    audit = READ(path.with_suffix('.audit'))
    points = audit['probe']
    require(audit['raw']==sha256(path.read_bytes()).hexdigest()
            and points['calls']==data['calls'],'Missing contact readings')
    require(coupled['calls']>=2*(len(trace['time_s'])-1)
            and coupled['maxAngleMismatch']==coupled['maxSpeedMismatch']==0
            and coupled['maxTravelMismatchM']<1e-12 and coupled['totalAbsNetWorkJ']<1e-8,
            'Nonideal constraint')
    require(np.array_equal(trace['speed_left'],trace['speed_right']),'Independent speed mismatch')
    return coupled,points


def report(folder,previous):
    identity = sources()
    hashes,grid,_ = cases.wide.cases.r.runs.inputs()
    old = READ(prior.OUTPUT)
    limit = READ(SCENE)['fault_detection']['maximum_line_tension']['value']
    rows,groups,quiet,plots = [],{},{},{}
    for task in sorted(grid,key=lambda j:abs(j[1][1][1])):
        kg,sign,dt = task[1][1][:3]
        name = cases.wide.cases.r.runs.name(task)
        ref, = [r for r in old['rows'] if (r['kg'],r['sign'],r['dt'])==(kg,sign,dt)]
        start, = [s for s in old['starts'] if (s['kg'],s['dt'])==(kg,dt)]
        original = READ(previous/'shared'/name)['raw']
        require(ref['passed'] and ref['continuous'] and ref['maxSentGapA']==0 and
                all(low.DIGEST(original[k])==ref[key] for k,key in
                    [('frames','framesHash'),('samples','sensorsHash'),('inputs','inputHash')]),
                'Changed baseline')
        before,series = replay(original,kg,limit)
        data,trace = low.pulse.load(folder,'shared',task,hashes,cases.sources())
        raw = data['raw']
        coupled,points = probe(folder/'shared'/name,data,trace)
        if not sign:
            quiet[kg,dt] = dict(prefix=cases.wide.cases.r.runs.a.b.prefix(raw))
        check,outcome,_ = low.analyze(data,trace,dict(mode='shared',kg=kg,sign=sign,dt=dt),
                                      quiet[kg,dt],start,None)
        require(check['appliedImpulseNms']==ref['appliedImpulseNms'] and check['maxSentGapA']==0,
                'Changed disturbance or control')
        after,new = replay(raw,kg,limit)
        require(after['peakGapMm']<1e-7,'Different travel')
        row = dict(kg=kg,sign=sign,dt=dt,sourceHash=ref['framesHash'],before=before,after=after,
                   oldTilt=ref['peakRad'],oldEndS=ref['endS'],coupled=coupled,points=points,
                   poseChange=pose_shift(original,raw),
                   result=check,passed=check['passed'] and points['missingAny']==0)
        rows.append(row)
        groups.setdefault((kg,sign),{})[dt] = (row,outcome)
        if dt==min(cases.PLAN['steps']) and sign>=0:
            def thin(arr):
                keep = {int(np.argmax(abs(arr[:,j]))) for j in (1,2)}
                return [[round(float(v),6) for v in x[:3]] for i,x in enumerate(arr)
                        if i%5==0 or i in keep or i==len(arr)-1]
            plots.setdefault(str(kg),{})[str(sign)] = dict(before=thin(series),after=thin(new))
    pairs = []
    for (kg,sign),values in groups.items():
        (a,x),(b,y) = [values[dt] for dt in cases.PLAN['steps']]
        pair = low.nominal.baseline.pair(x,y)
        pairs.append(dict(kg=kg,sign=sign,comparison=pair,passed=a['passed'] and b['passed'] and pair['agreement']))
    require(len(rows)==12 and len(pairs)==6 and identity==sources()
            and hashes==cases.wide.cases.r.runs.inputs()[0],'Incomplete or changed comparison')
    return dict(sources=identity,plan=cases.PLAN,modelLimitN=limit,price=cost(),rows=rows,pairs=pairs,plots=plots)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['folder','previous','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder,args.previous)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
