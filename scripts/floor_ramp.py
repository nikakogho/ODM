"""Compare two virtual brake response times without extrapolating a terminated trace."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import floor_ramp_cases as cases

DT,PLAN,EVENT = cases.DT,cases.PLAN,cases.EVENT
require,read = cases.require,cases.read
OUTPUT = 'project/floor-ramp.json'


def sources():
    return {**cases.sources(),'scripts/floor_ramp.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def capacity(n,ramp):
    period = round(PLAN['period']/DT)
    x = np.clip((np.arange(n)//period)*PLAN['period']/ramp,0.,1.)
    return np.minimum(PLAN['capNm'],144.256*x*x*(3-2*x))


def observe(data,i):
    return dict(afterS=i*DT,gapMm=1000*data['gapM'][i],pullN=data['pullN'][i],
                payoutMps=data['speed'][i],dropMm=1000*(data['comM'][0]-data['comM'][i]))


def measure(folder,label,manifest):
    filename = folder/(label+'.npz')
    require(sha256(filename.read_bytes()).hexdigest()==manifest['hashes'][label],'Changed case')
    with np.load(filename,allow_pickle=False) as archive:
        r = json.loads(str(archive['summary']))
        trace,errors,drive = archive['trace'],archive['body'],archive['drive']
        require(tuple(archive['columns'])==cases.line.cases.COLUMNS and
                sha256(trace.tobytes()).hexdigest()==r['traceHash'],'Different trace')
    n = len(trace)-1
    d = dict(zip(cases.line.cases.COLUMNS,trace.T,strict=True))
    require(trace.shape==(r['samples'],18) and errors.shape==(n+1,) and drive.shape==(n,)
            and all(np.isfinite(a).all() for a in (trace,errors,drive))
            and np.array_equal(d['s'],(round(EVENT/DT)+np.arange(n+1))*DT),'Invalid history')
    ramp = cases.RAMPS[label]
    # Never use terminal padding for a step force, brake capacity or work.
    cap = capacity(n,ramp)
    np.testing.assert_allclose(d['appliedNm'][:-1],cap,atol=1e-10,rtol=0)
    require(min(d['brakeJ'][:-1])>=0 and
            min(d['brakeJ'][:-1]-2*cap*abs(d['travelRad'][:-1]))>-1e-10,'Brake work')
    clipped = np.flatnonzero(cap==PLAN['capNm'])
    contact = np.flatnonzero(d['floorN'][:-1]>1e-7)
    first = int(contact[0])*DT if len(contact) else None
    require(first==(r['contact']['afterS'] if r['contact'] else None)
            and r['end']['afterS']==n*DT and r['end']['pullN']==d['pullN'][-1]
            and r['minGapMm']==1000*min(d['gapM']),'Changed events')
    peak = int(abs(errors).argmax())
    bound = read(cases.line.OUTPUT)['bodyLimitJ']
    require(errors[peak]==r['peak']['errorJ'] and peak*DT==r['peak']['afterS']
            and r['intervalWithinBound']==(abs(errors[peak])<bound),'Changed body check')
    complete = r['stop'] is None and n==round(PLAN['observeS']/DT)
    motion = np.flatnonzero(d['speed']!=0.)
    rest = int(motion[-1])+1 if len(motion) else 0
    checks = dict(duration=complete,body=bool(r['intervalWithinBound']),
                  drive=bool(max(abs(drive))<1e-7),depth=r['minGapMm']>-1e-6,
                  acceleration=r['maxAccelError']<1e-7,rotor=r['maxRotorErrorJ']<1e-9)
    row = dict(rampS=ramp,traceHash=r['traceHash'],samples=n+1,stop=r['stop'],checks=checks,
               passed=all(checks.values()),firstContactS=first,contactWindowS=r['windowS'],
               firstCapS=int(clipped[0])*DT if len(clipped) else None,
               stationaryFromS=rest*DT if complete and rest<n else None,
               peakBodyErrorJ=abs(errors[peak]),peakDriveErrorJ=max(abs(drive)),
               peakBodyErrorS=peak*DT,maxRotorErrorJ=r['maxRotorErrorJ'],maxAccelError=r['maxAccelError'],
               maxCapacityNm=r['maxCapacityNm'],brakeJ=sum(d['brakeJ'][:-1]),
               minPullN=min(d['pullN']),maxPullN=max(d['pullN']),minWallN=min(d['wallN']),
               maxPayoutMps=max(d['speed']),start=observe(d,0),end=observe(d,n),
               closest=observe(d,int(d['gapM'].argmin())),lowest=observe(d,int(d['comM'].argmin())))
    return row,d,trace


def report(folder):
    hashes = sources()
    meta = read(folder/'manifest.json')
    old = read(cases.line.OUTPUT)
    require(meta['stateHash']==old['stateHash'] and meta['ramps']==cases.RAMPS
            and meta['sources']==cases.sources(),'Unmatched pair')
    control,a,x = measure(folder,'original',meta)
    fast,b,y = measure(folder,'faster',meta)
    require(control['traceHash']==old['original']['traceHash'] and control['firstContactS'] is not None
            and control['start']==fast['start'],'Failed control')
    # Capacity changes on the second update. Check the entire common prefix and
    # all incoming mechanical state observations at that update.
    k = round(PLAN['period']/DT)
    require(np.array_equal(x[:k],y[:k]) and np.array_equal(x[k,:13],y[k,:13])
            and y[k,15]>x[k,15],'Different initial conditions or no intervention')
    n = min(len(x),len(y))-1
    touch = round(control['firstContactS']/DT)
    common = sorted({0,k,n,*range(round(.025/DT),n,round(.025/DT)),*([touch] if touch<=n else [])})
    for row,data in ((control,a),(fast,b)):
        row['common'] = [observe(data,i) for i in common]
        row['commonPeakN'] = max(data['pullN'][:n+1])
    return dict(sources=hashes,stateHash=meta['stateHash'],plan=PLAN,eventS=EVENT,
                bodyLimitJ=old['bodyLimitJ'],commonS=n*DT,firstChangeS=k*DT,
                original=control,faster=fast,gridAgreement=None,hardwareVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('folder','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    output = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(output,fp,indent=2,allow_nan=False)
        fp.write('\n')
