"""Locate energy and traction exits separately in the 21 s virtual restarts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import contact_work_cases as cases

DT,require,read = cases.DT,cases.require,cases.read
OUTPUT = 'project/contact-work.json'


def sources():
    return {**cases.sources(),'scripts/contact_work.py':sha256(Path(__file__).read_bytes()).hexdigest(),
            **{k:sha256((cases.ROOT/k).read_bytes()).hexdigest() for k in
               ('simulation/src/odm_sim/r13_articulated_hybrid.py','simulation/src/odm_sim/stage04_dynamics.py')}}


def split(lines,travel):
    # For the explicit controls only. Positive angular travel shortens the
    # paid length. Use actual shaft travel and both independent eye motions.
    chord,stored,damping,flux,pull = lines.transpose(2,0,1)
    extension_change = np.diff(chord,axis=0)+travel[:,None]
    return np.sum(np.diff(stored,axis=0)-pull[:-1]*extension_change+
                  DT*(damping[:-1]-flux[:-1]),axis=1)


def stop(r):
    rejected = r.get('rejected')
    if rejected:
        require(r['stop']=='applied pull below traction interval' and
                rejected['index']==r['samples']-1 and rejected['incomingN']==r['end']['pullN']
                and rejected['floorN']==r['tractionFloorN']
                and rejected['proposedN']<rejected['floorN']<=rejected['incomingN'],
                'Incorrect trial exit')
    else:
        require(r['stop']=='traction or line force' and r['end']['pullN']<r['tractionFloorN'],
                'Unexpected termination')


def check(folder,meta,label,coupled,previous):
    key = label+('-coupled' if coupled else '-control')
    path = folder/(key+'.npz')
    require(sha256(path.read_bytes()).hexdigest()==meta['hashes'][key],'Changed local data')
    with np.load(path,allow_pickle=False) as raw:
        r = json.loads(str(raw['summary']))
        trace,errors,lines = raw['trace'],raw['errors'],raw['lines']
    n = len(trace)-1
    require(n+1==r['samples']==len(errors) and lines.shape==(n+1,2,5)
            and all(np.isfinite(x).all() for x in (trace,errors,lines))
            and sha256(trace.tobytes()).hexdigest()==r['traceHash'],'Incomplete trace')
    d = dict(zip(cases.line.cases.COLUMNS,trace.T,strict=True))
    np.testing.assert_allclose(lines[:,:,4].mean(axis=1),d['pullN'],atol=1e-8,rtol=0)
    expected = cases.late.ramp.capacity(n,previous[label]['rampS'])
    np.testing.assert_allclose(d['appliedNm'][:-1],expected,atol=1e-10,rtol=0)
    require(np.array_equal(d['s'],(round(cases.EVENT/DT)+np.arange(n+1))*DT)
            and min(d['pullN'][:-1])>=r['tractionFloorN'] and r['minAppliedN']>=r['tractionFloorN']
            and r['maxRotorErrorJ']<1e-9 and r['maxAccelError']<1e-7 and r['minGapMm']>-1e-6,
            'Changed clock or mechanical check')
    stop(r)
    touch = int(np.flatnonzero(d['floorN'][:-1]>1e-7)[0])
    fail = np.flatnonzero(abs(errors)>=previous['bodyLimitJ'])
    require(r['contact']['afterS']==touch*DT and r['end']['afterS']==n*DT
            and r['peak']['errorJ']==errors[np.argmax(abs(errors))]
            and (not len(fail))==r['intervalWithinBound']
            and (r['firstExcess']['afterS'] if r['firstExcess'] else None)==(fail[0]*DT if len(fail) else None),
            'Changed event')
    change = errors[n]-errors[touch]
    audit = dict(deltaJ=change,lineJ=None,otherJ=None,sumCableErrorBoundJ=None)
    if coupled:
        require(r['maxCableMismatchJ']<1e-10 and r['maxAppliedDifferenceN']>0,'No coupled solution')
        # Bound the accepted cable work mismatch only. Do not assign the
        # remaining body error to a particular cause or subtract it from a gate.
        audit.update(sumCableErrorBoundJ=(n-touch)*r['maxCableMismatchJ'])
    else:
        require(previous[label]['traceHash']==r['traceHash'] and r['maxAppliedDifferenceN']==0,
                'Changed original')
        line = split(lines,d['travelRad'][:-1]*meta['radiusM'])
        term = float(sum(line[touch:n]))
        audit.update(lineJ=term,otherJ=change-term)
    return dict(traceHash=r['traceHash'],samples=n+1,initial=r['atEvent'],contact=r['contact'],
                firstExcess=r['firstExcess'],peak=r['peak'],end=r['end'],stop=r['stop'],
                rejected=r.get('rejected'),tractionFloorN=r['tractionFloorN'],
                withinBound=r['intervalWithinBound'],afterContact=audit,
                minAppliedN=r['minAppliedN'],maxAppliedDifferenceN=r['maxAppliedDifferenceN'],
                firstStepErrorChangeJ=errors[touch+1]-errors[touch],windowS=(n-touch)*DT)


def report(folder):
    pin = sources()
    meta = read(folder/'manifest.json')
    previous = read(cases.late.OUTPUT)
    require(meta['sources']==cases.sources() and meta['stateHash']==previous['stateHash']
            and meta['radiusM']>0,'Different restart')
    rows = {}
    for name in cases.late.cases.pair.RAMPS:
        base = check(folder,meta,name,False,previous)
        new = check(folder,meta,name,True,previous)
        require(base['initial']==new['initial'] and base['traceHash']!=new['traceHash'],'Not matched')
        rows[name] = dict(control=base,coupled=new,rampS=previous[name]['rampS'])
    return dict(sources=pin,plan=cases.PLAN,eventS=cases.EVENT,stateHash=meta['stateHash'],
                bodyLimitJ=previous['bodyLimitJ'],rows=rows,gridAgreement=None,hardwareVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('folder','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
