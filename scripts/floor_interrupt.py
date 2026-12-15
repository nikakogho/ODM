"""Audit on-grid interruptions with floor contact against uninterrupted virtual returns."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import floor_interrupt_cases as cases, floor_interrupt_audit as audit

ROOT,read,require,PLAN = cases.ROOT,cases.read,cases.require,cases.PLAN
OUTPUT = 'project/floor-interrupt.json'


def sources():
    return {**cases.sources(),**{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in
            ('scripts/floor_interrupt.py','scripts/floor_interrupt_audit.py','scripts/test_floor_return.py')}}


def measure(folder,event):
    with np.load(folder/(str(event)+'.npz'),allow_pickle=False) as a:
        run,trace = json.loads(str(a['record'])),a['trace']
        require(tuple(a['columns'])==cases.COLUMNS and sha256(trace.tobytes()).hexdigest()==run['traceHash']
                and run['sources']==cases.sources() and run['plan']==PLAN and run['event']==event,
                'Changed case')
    r,dt = run['result'],PLAN['step']
    ref, = [x for x in read(cases.active.OUTPUT)['runs'] if x['kg']==r['kg'] and x['dt']==dt]
    n = len(trace)-1
    d = dict(zip(cases.COLUMNS,trace.T,strict=True))
    t = d['s']
    require(np.array_equal(t,(round(event/dt)+np.arange(n+1))*dt) and t[-1]==r['end']
            and run['prefix']==event*10+1 and r['prefixChecked']==481 and r['top']==ref['top'],
            'Different approach or incomplete history')
    require(r['profile']==ref['profile']==PLAN['profile'] and r['gearKg']==ref['gearKg']==30
            and r['kg']==120 and r['dt']==dt and r['mu']==ref['mu'],'Changed scope')
    # Work and reactions are for the step starting at that state. Do not count
    # the terminal observation as a further step or use its padded drive fields.
    steps = slice(0,n)
    period = round(PLAN['period']/dt)
    elapsed = (np.arange(n)//period)*PLAN['period']
    x = np.clip(elapsed/PLAN['ramp'],0.,1.)
    cap = np.minimum(144.256*x*x*(3-2*x),PLAN['capNm'])
    np.testing.assert_allclose(cap,d['appliedNm'][steps],rtol=0,atol=1e-10)
    np.testing.assert_allclose(np.sum(d['brakeJ'][steps]),run['brakeJ'],rtol=0,atol=1e-8)
    require(np.all(d['brakeJ'][steps]>=0) and np.max(abs(d['rotorErrorJ'][steps]))<1e-9,
            'Brake or rotor error')
    # Total travel can exceed absolute net angle on a reversal. Check all
    # nonreversing steps and record any resolved excess in the step work.
    diff = d['brakeJ'][steps]-2*cap*np.abs(d['travelRad'][steps])
    require(np.min(diff)>-1e-10,'Unexplained brake work deficit')
    stats = r['stats']
    body = r['deltaJ']-r['workJ']+r['lossJ']-r['floorWorkJ']
    drive = r['dcJ']-r['driveLossJ']-r['rotorJ']-r['differentialWorkJ']
    pack = r['packJ']-r['packLossJ']-r['dcJ']
    require(abs(body-r['residualJ'])<1e-8 and abs(drive)<1e-7 and abs(pack)<1e-7,'Ledger mismatch')
    checks = dict(complete=r['stop'] is None and n==round(PLAN['observeS']/dt),
                  body=stats['maxResidualJ']<audit.LIMIT,drive=stats['maxDriveErrorJ']<1e-7,
                  depth=stats['maxDepthMm']<1e-6,acceleration=stats['maxAccelError']<1e-7)
    start = ref['trace'][10*event]
    touch = np.flatnonzero(d['floorN'][steps]>1e-7)
    first = None
    if len(touch):
        j = int(touch[0])
        require(abs(r['firstTouch']['s']-t[j])<1e-9,'Changed first contact')
        end = min(n,j+round(.05/dt))
        first = dict(afterS=j*dt,impulseNs=float(sum(d['floorN'][j:end])*dt),windowS=(end-j)*dt,
                     peakN=float(max(d['floorN'][j:end])),floorWorkJ=float(sum(d['floorWorkJ'][j:end])),
                     fullImpulseNs=float(sum(d['floorN'][j:end])*dt) if end-j==round(.05/dt) else None)
    drop = (d['comM'][0]-d['comM'])*1000
    picks = sorted(set(range(0,n+1,round(.1/dt)))|{n})
    history = [dict(afterS=round(i*dt,6),gapMm=round(d['gapM'][i]*1000,5),
                    dropMm=round(drop[i],5),floorN=round(d['floorN'][i],4),
                    wallN=round(d['wallN'][i],4),pullN=round(d['pullN'][i],4)) for i in picks]
    baseline = [x for x in ref['trace'] if event<=x['s']<=r['end']]
    normal = ref['observation']
    return dict(eventS=event,traceHash=run['traceHash'],matchedSamples=run['prefix'],stop=r['stop'],
                endS=r['end'],checks=checks,passed=all(checks.values()),first=first,
                activeFirstS=ref['firstTouch']['s']-event,activeImpulseNs=normal['impulseNs'],
                activeLastSample=baseline[-1],start=start,peakDropMm=float(max(drop)),finalDropMm=float(drop[-1]),
                maxPullN=float(max(d['pullN'])),minPullN=float(min(d['pullN'])),
                minWallN=float(min(d['wallN'])),minGapMm=float(min(d['gapM'])*1000),
                peakFloorN=float(max(d['floorN'][steps])),floorWorkJ=float(sum(d['floorWorkJ'][steps])),
                maxCapacityNm=float(max(cap)),brakeJ=run['brakeJ'],driveLossIncludingBrakeJ=r['driveLossJ'],
                excessWorkJ=float(sum(np.maximum(0.,diff))),firstCapS=run['firstCapS'],
                bodyErrorJ=stats['maxResidualJ'],driveErrorJ=stats['maxDriveErrorJ'],
                maxDepthMm=stats['maxDepthMm'],maxAccelError=stats['maxAccelError'],history=history)


def report(folder,diagnostics):
    pin = sources()
    rows = [measure(folder,event) for event in PLAN['events']]
    for r,diag in zip(rows,read(diagnostics/'audit.json'),strict=True):
        require(r['eventS']==diag['eventS'] and r['traceHash']==diag['traceHash']
                and abs(r['bodyErrorJ']-abs(diag['peak']['errorJ']))<1e-7
                and (diag['firstExcess'] is None)==r['checks']['body'],'Different diagnostic')
        r['audit'] = diag
    require(pin==sources(),'Changed sources')
    return dict(sources=pin,plan=PLAN,bodyLimitJ=audit.LIMIT,rows=rows,gridAgreement=None,hardwareVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('folder','diagnostics','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder,args.diagnostics)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
