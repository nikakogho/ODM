"""Compare a delayed virtual trigger with immediate delivery and no delivery."""
import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

from scripts import nine_delay_cases as cases

base, prior = cases.base, cases.prior
read, require, ROOT = cases.read, cases.require, cases.ROOT
OUTPUT = 'project/nine-delay.json'


def sources():
    return {**cases.sources(), 'scripts/nine_delay.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def comparison(folder, archive, kg, dt, *, sample_tick=None):
    ref = {(r['kg'],r['dt'],r['policy']):r for r in read(prior.OUTPUT)['rows']}
    old = ref[kg,dt,'matched']
    immediate = ref[kg,dt,'slower']
    first = old['trigger']['contactS']
    if sample_tick is None:
        delivered = cases.arrival(first,dt)
        policy = 'delayed'
    else:
        # Separate observation schedules can reuse the same paired checks.
        require(isinstance(sample_tick,int) and sample_tick>=round(first/dt),'Early sample')
        delivered = sample_tick*dt
        policy = 'sampled'
    # The #518 matched branch records force but always supplies None to phase.
    # Its command history therefore represents a fully missed *trigger*.
    require(old['trigger']['actionS'] is old['trigger']['commandS'] is None
            and old['rawHash']==old['pairedRawHash'],'Missing no-action control')
    engine = base.MODELS[kg].cases
    before = engine.filename(base.path(archive,kg,'matched'),'revised',dt).read_bytes()
    require(sha256(before).hexdigest()==old['rawHash'],'Different no-action trace')
    dest = base.path(folder,kg,'slower')
    raw = engine.filename(dest,'revised',dt)
    new = base.light.row(dest,'revised',dt,old['target'],kg=kg)
    for key in ('ascentHash','body','gearKg','order','stepMm','planeMm','matchM','referenceM'):
        require(old[key]==immediate[key]==new[key],'Different comparison '+key)
    measurement = raw.with_suffix('.observation.json').read_bytes()
    obs = json.loads(measurement)
    trigger, loads = obs['trigger'], obs['loadsN']
    sent = trigger['commandS']
    require(trigger['contactS']==new['summary']['firstS']==first and
            trigger['loadN']==old['trigger']['loadN']==loads[0] and
            abs(trigger['actionS']-delivered-dt)<1e-10 and delivered<sent<22,
            'Contact or timing changed')
    # Force is evaluated before the controller request. Include that tick.
    n = round(sent/dt)+1
    ns = n-round(first/dt)
    history = read(raw)['rotationRad']
    require(len(history)>=n and history[:n]==json.loads(before)['rotationRad'][:n] and
            0<ns<=len(old['landingLoadsN']) and loads[:ns]==old['landingLoadsN'][:ns],
            'Motion changed before sampled request')
    envelope = read(prior.GAPS[kg])
    bound, = [r for r in envelope['rows'] if r['rawHash']==old['rawHash']]
    interval = [min(history),max(history)]
    lo,hi = bound['rangeRad']
    space = bound['lowerMm']-envelope['radiusMm'] if lo<=interval[0] and interval[1]<=hi else None

    size = round(.05/dt)
    require(len(loads)<=5*size and all(isfinite(x) and x>=0 for x in loads),'Invalid force window')
    bins = [loads[j*size:(j+1)*size] for j in range(5)]
    totals = [sum(f*dt for f in b) if len(b)==size else None for b in bins]
    longer = sum(f*dt for f in loads) if len(loads)==5*size else None
    landing = new['summary']['landing']
    if landing:
        require(landing['first']['tick']==round(first/dt) and landing['first']['loadN']==loads[0]
                and landing['windowS']==len(bins[0])*dt and max(bins[0])==landing['peakN']
                and abs(landing['impulseNs']-sum(f*dt for f in bins[0]))<1e-10,
                'Inconsistent landing records')
    if new['summary']['stage']=='complete':
        require(landing and longer is not None,'Missing complete landing')
    new.update(kg=kg,policy=policy,arrivalS=delivered,trigger=trigger,
               landingLoadsN=bins[0],binCounts=list(map(len,bins)),impulseBinsNs=totals,
               impulse50Ns=totals[0],impulse250Ns=longer,frameSpaceMm=space,rangeRad=interval,
               observationHash=sha256(measurement).hexdigest(),pairedRawHash=old['rawHash'])
    return [dict(old,policy='missed',arrivalS=None),
            dict(immediate,policy='instant',arrivalS=first),new]


def report(folder, archive):
    pin = sources()
    require(read(folder/'identity.json')==cases.sources(),'Changed delayed inputs')
    rows = [r for kg in base.MODELS for dt in base.STEPS for r in comparison(folder,archive,kg,dt)]
    require(len(rows)==12 and pin==sources(),'Changed or incomplete comparison')
    return dict(sources=pin,shape='short',delayS=cases.DELAY,rows=rows,
                fresh=['delayed'],reused=['instant','missed'],
                pricedDrive=None,physicalFit=None,rangeValidated=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--archive',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder,args.archive)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
