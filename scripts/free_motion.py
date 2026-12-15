"""Verify the virtual position update and distinguish a numerical pass from a complete return."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import free_motion_cases as cases

DT,require,read = cases.DT,cases.require,cases.read
OUTPUT = 'project/free-motion.json'


def sources():
    return {**cases.sources(),'scripts/free_motion.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def verify_motion(states,free,mean,travel):
    # Check the recorded trajectory independently of the position function.
    velocity = states[1:,4:8].copy()
    if mean:
        velocity[free] = (velocity[free]+states[:-1,4:8][free])*.5
    np.testing.assert_allclose(np.diff(states[:,:4],axis=0),DT*velocity,atol=1e-14,rtol=0)
    np.testing.assert_allclose(np.diff(states[:,8]),-travel,atol=1e-14,rtol=0)


def measure(folder,meta,label,mean,old):
    key = label+('-mean' if mean else '-control')
    path = folder/(key+'.npz')
    require(sha256(path.read_bytes()).hexdigest()==meta['hashes'][key],'Changed run')
    with np.load(path,allow_pickle=False) as data:
        trace,errors,states,checks = (data[k] for k in ('trace','errors','states','checks'))
        info = json.loads(str(data['info']))
    n = len(trace)-1
    digest = sha256(trace.tobytes()).hexdigest()
    require(info['ramp']==old['rampS'] and info['mean']==mean and
            states.shape==(n+1,10) and checks.shape==(n,5) and errors.shape==(n+1,) and
            all(np.isfinite(x).all() for x in (trace,errors,states,checks)),'Incomplete run')
    if not mean:
        require(digest==old['coupled']['traceHash'] and info['rejected']==old['coupled']['rejected']
                and info['stop']==old['coupled']['stop'],'Changed control')
    d = dict(zip(cases.prior.line.cases.COLUMNS,trace.T,strict=True))
    free = checks[:,0].astype(bool)
    require(np.array_equal(d['s'],(round(cases.EVENT/DT)+np.arange(n+1))*DT) and
            np.array_equal(free,d['floorN'][:-1]<=1e-7),'Check contact modes')
    verify_motion(states,free,mean,meta['radiusM']*d['travelRad'][:-1])
    np.testing.assert_allclose(d['appliedNm'][:-1],cases.prior.late.ramp.capacity(n,info['ramp']),
                               atol=1e-10,rtol=0)
    j = int(np.flatnonzero(~free)[0])
    require(np.all(~free[j:]),'Unexpected lift after contact')
    reject = info['rejected']
    force = checks[:,1]
    for column in (force,d['pullN'][:-1]):
        require(min(column)>=info['lower'] and max(column)<=info['upper'],'Exceeded traction')
    if reject:
        require(info['stop']=='applied pull below traction interval' and reject['index']==n and
                reject['floorN']==info['lower'] and reject['incomingN']==d['pullN'][-1] and
                reject['proposedN']<info['lower']<=reject['incomingN'],'Invalid rejection')
    peak = int(np.argmax(abs(errors)))
    def point(i):
        return dict(afterS=i*DT,gapMm=d['gapM'][i]*1000,errorJ=errors[i],pullN=d['pullN'][i],
                    extensionMm=1000*states[i,9],payoutMps=d['speed'][i])
    metrics = dict(body=float(abs(errors[peak])),drive=float(max(abs(checks[:,4]))),
                   depth=max(0.,float(-1000*min(d['gapM']))),acceleration=float(max(checks[:,2])),
                   rotor=float(max(abs(d['rotorErrorJ'][:-1]))),line=float(max(checks[:,3])))
    return dict(samples=n+1,traceHash=digest,freeSteps=j,contactSteps=n-j,
                initial=point(0),firstReaction=point(j),peak=point(peak),end=point(n),
                stop=info['stop'],rejected=reject,errors=metrics,
                complete=info['stop'] is None and n==round(cases.PLAN['observeS']/DT))


def report(folder):
    pin = sources()
    meta = read(folder/'manifest.json')
    old = read(cases.work.OUTPUT)
    require(meta['sources']==cases.sources() and meta['stateHash']==old['stateHash']
            and meta['radiusM']>0,'Changed restart or inputs')
    limits = dict(body=old['bodyLimitJ'],drive=1e-7,depth=1e-6,acceleration=1e-7,rotor=1e-9,line=1e-10)
    rows = {}
    for label in cases.LABELS:
        ref = old['rows'][label]
        a,b = [measure(folder,meta,label,mean,ref) for mean in (False,True)]
        require(a['initial']==b['initial'] and a['traceHash']!=b['traceHash']
                and a['peak']['errorJ']==ref['coupled']['peak']['errorJ'],'Unmatched change')
        for r in (a,b):
            r['checks'] = {k:r['errors'][k]<v for k,v in limits.items()}
            r['passed'] = r['complete'] and all(r['checks'].values())
        rows[label] = dict(rampS=ref['rampS'],control=a,mean=b)
    return dict(sources=pin,stateHash=meta['stateHash'],plan=cases.PLAN,eventS=cases.EVENT,
                limits=limits,rows=rows,gridAgreement=None,hardwareVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('folder','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
