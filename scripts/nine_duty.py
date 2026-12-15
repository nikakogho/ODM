"""Joint line-side operating points for the contact-clock model at two masses."""
import argparse
from hashlib import sha256
import json
from math import fsum, isfinite, pi
from pathlib import Path

from scripts import nine_duty_cases as runs

read, ROOT, require = runs.read, runs.ROOT, runs.require
OUTPUT = 'project/nine-duty.json'
LOAD_NM = 1.
NEAR_RPM = 1.


def sources():
    return {**runs.sources(),'scripts/nine_duty.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def speed_bands(records,dt):
    """Preserve where high differential torque occurs, including signed low speeds."""
    edges = (-30,-20,-10,-1,1,10,20,30)
    groups = [[] for _ in range(len(edges)+1)]
    for torque,angle,dc,_ in records:
        rpm = angle*30/(pi*dt)
        # The central band includes both boundaries. Otherwise include the
        # larger magnitude endpoint so forward/reverse bins mirror each other.
        index = sum(rpm>x if x>0 else rpm>=x for x in edges)
        groups[index].append((torque,rpm,torque*angle,dc))
    bins = []
    for i,group in enumerate(groups):
        if not group:
            continue
        tau,speed,work,dc = max(group,key=lambda v:abs(v[0]))
        bins.append(dict(lowerRpm=edges[i-1] if i else None,
                         upperRpm=edges[i] if i<len(edges) else None,
                         seconds=dt*len(group),
                         loadedS=dt*sum(abs(v[0])>=LOAD_NM for v in group),
                         netJ=fsum(v[2] for v in group),dcJ=dt*fsum(v[3] for v in group),
                         peakNm=dict(torqueNm=tau,rpm=speed,watts=work/dt,dcW=dc)))
    return bins


def summarize(records,dt):
    """One side. Work uses the signed output angle integrated during each tick."""
    require(records and isfinite(dt) and dt>0,'Missing duty intervals')
    points = []
    for tick,(torque,angle,dc,hold) in enumerate(records):
        require(all(isfinite(x) for x in (torque,angle,dc,hold)) and 0<=hold<=dt,
                'Invalid duty sample')
        points.append(dict(tick=tick,torqueNm=torque,rpm=angle*30/(dt*pi),
                           watts=torque*angle/dt,dcW=dc))
    positive = fsum(max(0.,t*a) for t,a,_,_ in records)
    negative = fsum(max(0.,-t*a) for t,a,_,_ in records)
    # HOLD is the solver's static branch, including any fractional step at rest.
    # Mean speed can also be near zero on a moving or reversing interval.
    loaded = [p for p in points if abs(p['torqueNm'])>=LOAD_NM]
    near = [p for p in loaded if abs(p['rpm'])<=NEAR_RPM]
    torque_peak = max(points,key=lambda p:abs(p['torqueNm']))
    threshold = .90*abs(torque_peak['torqueNm'])
    opposed = [p for p in points if p['watts'] < -1. and p['dcW'] > 1.]
    return dict(steps=len(points), positiveJ=positive, negativeJ=negative, netJ=positive-negative,
                dcJ=dt*fsum(p['dcW'] for p in points),
                dcBackJ=dt*fsum(max(0.,-p['dcW']) for p in points),
                holdS=fsum(h for _,_,_,h in records),
                loadedHoldS=fsum(h for t,_,_,h in records if abs(t)>=LOAD_NM),
                nearLoadedS=dt*len(near),nearLoadedDcJ=dt*fsum(p['dcW'] for p in near),
                nearLoaded90S=dt*sum(abs(p['torqueNm'])>=threshold for p in near),
                nearLoadedMaxNm=max((abs(p['torqueNm']) for p in near),default=None),
                narrowLoadedS=dt*sum(abs(p['rpm'])<=.1 for p in loaded),
                wideLoadedS=dt*sum(abs(p['rpm'])<=5 for p in loaded),
                reverseWhileDrawingS=dt*len(opposed),
                peakNm=torque_peak,
                peakRpm=max(points,key=lambda p:abs(p['rpm'])),
                peakPositiveW=max(points,key=lambda p:p['watts']),
                peakNegativeW=min(points,key=lambda p:p['watts']))


def row(folder,reference):
    kg,dt,policy = (reference[k] for k in ('kg','dt','policy'))
    dest = runs.cases.path(folder,kg,policy)
    raw = runs.cases.MODELS[kg].cases.filename(dest,'revised',dt)
    data = raw.read_bytes()
    require(sha256(data).hexdigest()==reference['rawHash'] and
            sha256(raw.with_suffix('.observation.json').read_bytes()).hexdigest()
            ==reference['observationHash'],'Different simulated return')
    trip = json.loads(data)['result']['trip']
    require(trip['kg']==kg and trip['dt']==dt and trip['gearKg']==reference['gearKg']
            and not trip['stop'] and trip['end']==24 and trip['prefixChecked']==481
            and runs.cases.light.recovery.digest(trip['trace'])==reference['traceHash'],
            'Unmatched trajectory')
    ticks = runs.filename(folder,kg,dt).read_bytes()
    records = json.loads(ticks)
    half = round(12/dt)
    require(len(records)==2*half,'Missing intervals')
    full = summarize(records,dt)
    up,down = summarize(records[:half],dt),summarize(records[half:],dt)
    for k in ('netJ','dcJ','negativeJ','positiveJ','loadedHoldS','nearLoadedS'):
        require(abs(full[k]-up[k]-down[k])<1e-8,'Phase mismatch '+k)
    require(abs(2*full['netJ']-trip['differentialWorkJ'])<1e-7
            and abs(2*full['dcJ']-trip['dcJ'])<1e-7
            and abs(trip['dcJ']-trip['driveLossJ']-trip['rotorJ']-2*full['netJ'])<1e-6,
            'Drive energy did not close')
    require(abs(trip['packJ']-trip['packLossJ']-trip['dcJ'])<1e-6,'Pack energy did not close')
    bands = speed_bands(records,dt)
    require(abs(fsum(b['seconds'] for b in bands)-24)<1e-8 and
            all(abs(fsum(b[k] for b in bands)-full[k])<1e-8 for k in ('netJ','dcJ')),
            'Missing speed intervals')
    identity = {k:reference[k] for k in ('kg','dt','policy','gearKg','traceHash','rawHash',
                                         'observationHash')}
    system = {k:trip[k] for k in ('differentialWorkJ','dcJ','driveLossJ','rotorJ')}
    return dict(**identity,**system,dutyHash=sha256(ticks).hexdigest(),
                full=full,ascent=up,returnPhase=down,speedBands=bands)


def report(folder):
    pins = sources()
    require(read(folder/'identity.json')==runs.sources(),'Different duty generator')
    refs = [r for r in read(runs.contact.OUTPUT)['rows'] if r['policy']=='slower']
    require(sorted((r['kg'],r['dt']) for r in refs)==
            [(kg,t) for kg in (60,120) for t in (.00025,.0005)],'Changed comparison')
    rows = [row(folder,r) for r in refs]
    require(pins==sources(),'Changed source during comparison')
    return dict(sources=pins,shape='short',rows=rows,loadedMinNm=LOAD_NM,nearMaxRpm=NEAR_RPM,
                scope='One side of the symmetric virtual line drive. Peak tick indices are '
                      'relative to each window. Top-level trip energies are for both sides.',
                pricedDrive=None,compatible=None,physicalFit=None,rangeValidated=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
