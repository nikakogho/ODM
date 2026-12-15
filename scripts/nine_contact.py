"""Compare a paired virtual landing with feedback delayed until after contact."""
import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

from scripts import nine_contact_cases as cases

read, ROOT, require = cases.read, cases.ROOT, cases.require
OUTPUT = 'project/nine-contact.json'
GAPS = {60:'project/nine-row-gap.json',120:'project/nine-row-heavy-gap.json'}


def sources():
    return {**cases.sources(), **{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (*GAPS.values(),'scripts/nine_contact.py')}}


def paired(folder,kg,dt):
    engine = cases.MODELS[kg]
    old, = [r for r in read(engine.OUTPUT)['rows'] if r['case']=='revised' and r['dt']==dt]
    envelope = read(GAPS[kg])
    bound, = [r for r in envelope['rows'] if r['rawHash']==old['rawHash']]
    rows, angles = [], []
    for policy in cases.POLICIES:
        dest = cases.path(folder,kg,policy)
        raw = engine.cases.filename(dest,'revised',dt)
        r = cases.light.row(dest,'revised',dt,old['target'],kg=kg)
        if policy=='matched':
            require(r['rawHash']==old['rawHash'] and r['summary']==old['summary'],
                    'Fresh matched control did not reproduce')
        for key in ('body','ascentHash','gearKg','order','stepMm','planeMm','matchM','referenceM'):
            require(r[key]==old[key],'Different comparison '+key)
        history = read(raw)['rotationRad']
        angles.append(history)
        interval = [min(history),max(history)]
        lo,hi = bound['rangeRad']
        if policy=='matched':
            require(interval==[lo,hi],'Changed frame angles')
        space = bound['lowerMm']-envelope['radiusMm'] if lo<=interval[0] and interval[1]<=hi else None
        measurement = raw.with_suffix('.observation.json').read_bytes()
        obs = json.loads(measurement)
        trigger, loads = obs['trigger'],obs['loadsN']
        s = r['summary']
        first = trigger['contactS']
        require(first==s['firstS']==old['summary']['firstS'] and loads[0]==trigger['loadN']
                and all(isfinite(f) and f>=0 for f in loads),'Changed arrival or invalid force')
        size = round(.05/dt)
        window = loads[:size]
        require(len(loads)<=5*size,'Oversized landing history')
        bins = [loads[j*size:(j+1)*size] for j in range(5)]
        counts = [len(b) for b in bins]
        totals = [sum(f*dt for f in b) if len(b)==size else None for b in bins]
        impulse = totals[0]
        longer = sum(f*dt for f in loads) if len(loads)==round(.25/dt) else None
        if s['landing']:
            land = s['landing']
            require(land['first']['tick']==round(first/dt) and land['first']['loadN']==loads[0],
                    'Different landing threshold')
            require(land['windowS']==len(window)*dt and land['peakN']==max(window)
                    and abs(land['impulseNs']-sum(f*dt for f in window))<1e-10,
                    'Inconsistent landing observation')
        if s['stage']=='complete':
            require(s['landing'] and longer is not None,'Missing completed landing window')
        r.update(kg=kg,policy=policy,trigger=trigger,landingLoadsN=window,
                 impulseBinsNs=totals,binCounts=counts,
                 impulse50Ns=impulse,impulse250Ns=longer,rangeRad=interval,frameSpaceMm=space,
                 observationHash=sha256(measurement).hexdigest(),pairedRawHash=old['rawHash'])
        rows.append(r)
    baseline,changed = rows
    trigger = changed['trigger']
    touch, action, sent = (trigger[k] for k in ('contactS','actionS','commandS'))
    require(touch<action<=sent and abs(action-touch-dt)<1e-10,'Noncausal change')
    count = round(sent/dt)+1
    samples = count-round(touch/dt)
    require(angles[0][:count]==angles[1][:count] and len(angles[1])>=count
            and baseline['landingLoadsN'][:samples]==changed['landingLoadsN'][:samples],
            'Different state through the first changed command')
    return rows


def report(folder):
    pin = sources()
    require(read(folder/'identity.json')==cases.sources(),'Different simulation inputs')
    rows = [r for kg in cases.MODELS for dt in cases.STEPS for r in paired(folder,kg,dt)]
    require(len(rows)==8 and pin==sources(),'Incomplete or changed comparison')
    return dict(sources=pin,shape='short',rows=rows,pricedDrive=None,physicalFit=None,rangeValidated=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
