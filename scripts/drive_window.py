"""Compare recorded virtual line loads with hypothetical output ceilings during take-up."""
import argparse
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path

import numpy as np

from scripts import light_gear as gear

ROOT,READ,require = gear.ROOT,gear.READ,gear.require
OUTPUT = 'project/drive-window.json'
PLAN = dict(modes=['reference','proportional','allocated'],kg=[60,120],steps=[.0005,.00025],
            efficiency=[1.,.85,.7],fraction=[1.,.75],
            scope='One constant ratio for both lines and all positive take-up intervals. Line work only.')


def sources():
    current = gear.sources()
    require(current==READ(gear.OUTPUT)['sources'],'Changed ascent evidence')
    return {**current,**{p:sha256((ROOT/p).read_bytes()).hexdigest()
                         for p in [gear.OUTPUT,'scripts/drive_window.py']}}


def interval(torque,rpm,power,unit,spec,efficiency,fraction):
    # Hypothetical common fraction of the torque and speed figures. The power
    # ceiling is independent. A non-rated torque cannot stand in for a rating.
    require(min(torque,rpm,power)>0 and 0<efficiency<=1 and 0<fraction<=1,'Invalid demand or assumption')
    if unit['ratedNm'] is None:
        return None
    lower = torque/(efficiency*fraction*unit['ratedNm'])
    upper = fraction*spec['ratedRPM']/rpm
    by_power = power/spec['powerW']
    minimum = max(by_power,torque*rpm/(unit['ratedNm']*spec['ratedRPM']*fraction**2))
    return dict(minRatio=lower,maxRatio=upper,minimumEfficiency=minimum,
                powerWithin=by_power<=efficiency,overlap=lower<=upper and by_power<=efficiency)


def side_load(t,v,force,cfg,dt):
    radius,tail,cut = cfg['radiusM'],cfg['tailN'],cfg['thresholdMps']
    require(len(t)==len(v)==len(force) and np.array_equal(t,np.arange(len(t))*dt)
            and np.isfinite(v).all() and np.isfinite(force).all() and min(force)>tail,'Bad history')
    v = v[:-1]
    nm = (force[:-1]-tail)*radius
    rpm = v/radius*30/math.pi
    watts = (force[:-1]-tail)*v
    take,out = v>cut,v<-cut
    require(take.any(),'No take-up to compare')
    def peak(signal,mask):
        if not mask.any():
            return None
        i = int(np.argmax(np.where(mask,signal,-np.inf)))
        return dict(t=float(t[i]),nm=float(nm[i]),rpm=float(rpm[i]),watts=float(watts[i]))
    return dict(n=len(v),active=int(take.sum()),torque=peak(nm,take),speed=peak(rpm,take),
                power=peak(watts,take),reverse=peak(-watts,out),
                takeJ=float(watts[take].sum()*dt),reverseJ=float(-watts[out].sum()*dt),
                reverseM=float(-v[out].sum()*dt),reverseS=float(out.sum()*dt),
                netM=float(v.sum()*dt),allPeakNm=float(nm.max()))


def summarize(rows):
    require(rows,'Empty group')
    return dict(n=len(rows),peakNm=max(r['torque']['nm'] for r in rows),
                peakRpm=max(r['speed']['rpm'] for r in rows),
                peakW=max(r['power']['watts'] for r in rows),
                payoutW=max(-r['reverse']['watts'] if r['reverse'] else 0 for r in rows),
                payoutJ=[min(r['reverseJ'] for r in rows),max(r['reverseJ'] for r in rows)],
                payoutM=[min(r['reverseM'] for r in rows),max(r['reverseM'] for r in rows)])


def compare(rows,spec,allocation):
    totals = summarize(rows)
    results = []
    for unit,mass in zip(spec['units'],allocation['rows'],strict=True):
        require(unit['seller']==mass['seller'],'Different examples')
        for fraction,eta in product(PLAN['fraction'],PLAN['efficiency']):
            window = interval(totals['peakNm'],totals['peakRpm'],totals['peakW'],unit,spec,eta,fraction)
            results.append(dict(seller=unit['seller'],efficiency=eta,fraction=fraction,
                                remainingAt25Kg=mass['unassignedKg'],window=window))
    return dict(**totals,examples=results)


def measure(folder,mode,stamp,refs,loads,hashes,grid,cfg):
    rows = []
    for task in grid:
        kg,sign,dt = key = task[1][1][:3]
        ref = refs[key]
        data,tr = gear.low.pulse.load(folder,'shared',task,hashes,stamp)
        raw = data['raw']
        require(ref['passed'] and ref['continuous'] and raw['dt_s']==dt and raw['execution_completed']
                and gear.low.DIGEST(raw['frames'])==ref['framesHash']
                and gear.low.DIGEST(raw['samples'])==ref['sensorsHash']
                and gear.low.DIGEST(raw['inputs'])==ref['inputHash'],'Changed motion')
        name = gear.runs.name(task)
        audit = READ((folder/'shared'/name).with_suffix('.audit'))
        require(audit['raw']==sha256((folder/'shared'/name).read_bytes()).hexdigest()
                and audit['probe']['calls']==data['calls'],'Motion archive mismatch')
        trace_hash = sha256(b''.join(tr[k].astype('<f8').tobytes() for k in
                            ('time_s','left_n','right_n','speed_left','speed_right'))).hexdigest()
        for side in ['left','right']:
            old = loads[key][side]['before' if mode=='reference' else 'after']
            matched = gear.demand(raw,tr,cfg,side)
            require(all(abs(matched[k]-old[k])<1e-9 for k in old),'Changed torque record')
            result = side_load(tr['time_s'],tr['speed_'+side],tr[side+'_n'],cfg,dt)
            lines = [f['lines'][side] for f in raw['frames']]
            delta = lines[0]['paid_m']-lines[-1]['paid_m']
            require(abs(result['netM']-delta)<1e-7 and abs(result['torque']['nm']-old['peakNm'])<1e-8
                    and abs(result['active']*dt-old['seconds'])<1e-8,'Inconsistent travel or load')
            rows.append(dict(mode=mode,kg=kg,sign=sign,dt=dt,side=side,framesHash=ref['framesHash'],
                             traceHash=trace_hash,**result))
    return rows


def report(reference,proportional,allocated):
    identity = sources()
    hashes,grid,_ = gear.runs.inputs()
    light = READ(gear.OUTPUT)
    cfg = READ(gear.screen.OUTPUT)['loads']
    spec = READ(gear.screen.INPUT)
    rows,groups = [],{}
    def keyed(data):
        return {(r['kg'],r['sign'],r['dt']):r for r in data['rows']}
    for mode,folder,stamp in zip(PLAN['modes'],[reference,proportional,allocated],
                                [gear.prior.wide.sources(),gear.cases.sources(),gear.allocated_cases.sources()],strict=True):
        ref = keyed(READ(gear.prior.OUTPUT) if mode=='reference' else light[mode])
        matching = keyed(light['proportional' if mode=='reference' else mode])
        loads = {k:r['loads'] for k,r in matching.items()}
        block = measure(folder,mode,stamp,ref,loads,hashes,grid,cfg)
        require(len(block)==24 and {(r['kg'],r['sign'],r['dt'],r['side']) for r in block}==
                set(product(PLAN['kg'],[-1,0,1],PLAN['steps'],['left','right'])),'Incomplete grid')
        rows.extend(block)
        groups[mode] = {str(kg):summarize([r for r in block if r['kg']==kg]) for kg in PLAN['kg']}
    lighter = [r for r in rows if r['mode']!='reference']
    require(hashes==gear.runs.inputs()[0] and identity==sources(),'Changed inputs')
    return dict(plan=PLAN,sources=identity,groups=groups,
                light=compare(lighter,spec,light['allocation']),all=compare(rows,spec,light['allocation']),rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['reference','proportional','allocated','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.reference,args.proportional,args.allocated)
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write('\n')
