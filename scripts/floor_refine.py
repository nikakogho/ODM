"""Check the half-step replay, retaining failed events and separating energy contributions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import floor_refine_cases as fine

read,require,ROOT,PLAN = fine.read,fine.require,fine.ROOT,fine.PLAN
OUTPUT = 'project/floor-refine.json'


def sources():
    return {**fine.sources(),'scripts/floor_refine.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def diagnose(folder,r):
    event = r['eventS']
    dt = PLAN['step']
    start = round(event/dt)
    with np.load(folder/(str(event)+'-work.npz'),allow_pickle=False) as archive:
        terms = archive['values']
        require(tuple(archive['fields'])==fine.FIELDS and len(terms)==round(r['endS']/dt)+1
                and np.isfinite(terms).all(),'Incomplete work data')
    np.testing.assert_allclose(terms[:,1],terms[:,3:].sum(axis=1),rtol=0,atol=1e-9)
    np.testing.assert_allclose(terms[:,0],terms[:,1]+terms[:,2],rtol=0,atol=1e-10)
    error = abs(terms[:,0])
    peak = int(error.argmax())
    excess = np.flatnonzero(error>=fine.prior.audit.LIMIT)
    require(abs(float(error[peak])-r['bodyErrorJ'])<1e-7 and
            (len(excess)==0)==r['checks']['body'],'Unmatched numerical check')

    def observation(i):
        return dict(afterS=float((i-start)*dt),**dict(zip(fine.FIELDS,terms[i],strict=True)))

    contact = window = None
    if r['first']:
        j = start+round(r['first']['afterS']/dt)
        contact = observation(j)
        window = dict(zip(fine.FIELDS,terms[-1]-terms[j],strict=True))
    return dict(ledgerHash=sha256(terms.tobytes()).hexdigest(),atEvent=observation(start),
                maxBeforeJ=float(max(error[:start+1])),peak=observation(peak),
                firstExcess=observation(excess[0]) if len(excess) else None,
                atContact=contact,afterContact=window,end=observation(len(terms)-1))


def impulse(folder,row,dt,window):
    with np.load(folder/(str(row['eventS'])+'.npz'),allow_pickle=False) as blob:
        data = blob['trace']
        require(sha256(data.tobytes()).hexdigest()==row['traceHash'] and
                tuple(blob['columns'])==fine.cases.COLUMNS,'Changed trace')
    j = round(row['first']['afterS']/dt)
    n = round(window/dt)
    require(0<n and abs(n*dt-window)<1e-12 and j+n<=len(data)-1,'Unobserved impulse')
    return float(sum(data[j:j+n,fine.cases.COLUMNS.index('floorN')])*dt)


def report(folder,original):
    pin = sources()
    require(read(folder/'manifest.json')==fine.sources(),'Changed case inputs')
    old = read(fine.prior.OUTPUT)
    up,control = fine.inputs(folder)
    coarse, = [r for r in read(fine.cases.active.OUTPUT)['runs']
               if r['dt']==old['plan']['step'] and r['kg']==PLAN['kg']]
    require(dict(old['plan'],step=old['plan']['step']/2)==PLAN,'Unmatched plan')
    rows = []
    # Resolve archived source hashes against the unmodified ascent, outside the
    # temporary substitution used by the solver for the fine reference.
    with fine.references(folder),patch.object(fine.control.replay,'read',read):
        for base in old['rows']:
            event = base['eventS']
            r = fine.prior.measure(folder,event)
            audit = diagnose(folder,r)
            differences = {}
            for k in ('gapMm','riseMm','pullN','wallN','loadN'):
                differences[k] = max(abs(a[k]-b[k]) for a,b in
                                     zip(control['trace'][:r['matchedSamples']],
                                         coarse['trace'][:r['matchedSamples']],strict=True))
            compare = dict(maxApproachDifferences=differences,firstGridErrorJ=base['bodyErrorJ'],
                           errorRatio=r['bodyErrorJ']/base['bodyErrorJ'],firstGridStop=base['stop'],
                           durationChangeS=r['endS']-base['endS'],contactTimeChangeS=None,
                           earlyImpulseNs=None,firstGridEarlyImpulseNs=None,commonWindowS=None)
            if r['first'] and base['first']:
                compare['contactTimeChangeS'] = r['first']['afterS']-base['first']['afterS']
                # Largest whole number of first-grid steps observed on both grids.
                dt = old['plan']['step']
                duration = min(r['first']['windowS'],base['first']['windowS'])
                window = int(duration/dt+1e-9)*dt
                compare.update(commonWindowS=window,earlyImpulseNs=impulse(folder,r,PLAN['step'],window),
                               firstGridEarlyImpulseNs=impulse(original,base,dt,window))
            r.update(audit=audit,comparison=compare)
            rows.append(r)
    require(pin==sources(),'Source drift')
    def active_touch(x):
        obs = x['observation']
        require(obs['windowS']==.05,'Missing control impulse')
        return dict(firstS=x['firstTouch']['s'],peakN=obs['peakN'],impulseNs=obs['impulseNs'])
    return dict(sources=pin,plan=PLAN,bodyLimitJ=fine.prior.audit.LIMIT,rows=rows,
                activeTouch=[active_touch(x) for x in (coarse,control)],
                controls=read(folder/'control.json')['hashes'],controlErrorJ=control['stats']['maxResidualJ'],
                ascentErrorJ=up['stats']['maxResidualJ'],gridAgreement=None,hardwareVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('folder','original','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder,args.original)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
