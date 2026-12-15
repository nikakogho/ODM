"""Check whether faster virtual braking retains pull when the approach is still moving."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import late_floor_cases as cases

ramp,DT,EVENT,PLAN = cases.ramp,cases.DT,cases.EVENT,cases.PLAN
require,read = cases.require,cases.read
OUTPUT = 'project/late-floor.json'


def sources():
    return {**cases.sources(),'scripts/late_floor.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def window(d,errors,i):
    return dict(ramp.observe(d,i),bodyErrorJ=errors[i],lowerMps=d['lowerRate'][i])


def measure(folder,label,manifest):
    with patch.object(ramp,'EVENT',EVENT):
        r,d,raw = ramp.measure(folder,label,manifest)
    with np.load(folder/(label+'.npz'),allow_pickle=False) as archive:
        summary = json.loads(str(archive['summary']))
        errors = archive['body']
    first = r['firstContactS']
    j = None if first is None else round(first/DT)
    # The final observation has no outgoing step. Use travel up to that point only.
    n = len(raw)-1
    r.update(firstExcess=summary['firstExcess'],endTerms=summary['end'],atContact=summary['contact'],
             shaftTravelAfterContactRad=None,changeInExtensionMm=None,fullWindow=False,
             lastStepFloorN=None,lastFiveMsImpulseNs=None,tractionFloorN=summary['tractionFloorN'])
    if j is not None:
        start,end = summary['contact'],summary['end']
        require(j<n and start['afterS']==first and abs((n-j)*DT-r['contactWindowS'])<1e-12,
                'Invalid contact interval')
        r['changeInExtensionMm'] = end['extensionMm']-start['extensionMm']
        r['fullWindow'] = (n-j)*DT>=.05
        r['shaftTravelAfterContactRad'] = sum(d['travelRad'][j:n])
        r['lastStepFloorN'] = d['floorN'][n-1]
        count = round(.005/DT)
        if n-j>=count:
            r['lastFiveMsImpulseNs'] = DT*sum(d['floorN'][n-count:n])
    return r,d,raw,errors


def report(folder):
    pin = sources()
    meta = read(folder/'manifest.json')
    control = meta['control']
    require(meta['sources']==cases.sources() and meta['ramps']==cases.pair.RAMPS
            and meta['stateHash']==sha256((folder/'snapshot.json').read_bytes()).hexdigest()
            and meta['restartDifferenceJ']<1e-8 and control['plan']==PLAN
            and control['event']==EVENT and control['sources']==cases.base.sources(),
            'Invalid approach record')
    original,a,x,err_a = measure(folder,'original',meta)
    faster,b,y,err_b = measure(folder,'faster',meta)
    reference = read(cases.base.active.OUTPUT)
    active, = [r for r in reference['runs'] if (r['kg'],r['dt'])==(PLAN['kg'],DT)]
    prefix = [r for r in active['trace'] if r['s']<=EVENT]
    require(prefix[-1]['s']==EVENT and control['prefix']==len(prefix)
            and control['result']['top']==active['top']
            and original['traceHash']==control['traceHash'] and original['start']==faster['start']
            and original['start']['gapMm']==prefix[-1]['gapMm']
            and original['start']['pullN']==prefix[-1]['pullN']
            and control['result']['stop']==original['stop'],'Control changed')
    k = round(PLAN['period']/DT)
    require(np.array_equal(x[:k],y[:k]) and np.array_equal(x[k,:13],y[k,:13])
            and np.array_equal(err_a[:k+1],err_b[:k+1]) and y[k,15]>x[k,15],
            'Different states before response')
    n = min(len(x),len(y))-1
    shared = {0,k,n}
    for r in (original,faster):
        if r['firstContactS'] is not None:
            shared.add(round(r['firstContactS']/DT))
    earlier = read(ramp.OUTPUT)
    require(dict(earlier['plan'],events=[EVENT])==PLAN and earlier['eventS']==20,
            'Different earlier response')
    for label,r,d,errors in [('original',original,a,err_a),('faster',faster,b,err_b)]:
        r['shared'] = [window(d,errors,i) for i in sorted(shared) if i<=n]
        r['earlier'] = {key:earlier[label][key] for key in
                        ('rampS','firstContactS','closest','stop','passed','start')}
        require(r['rampS']==r['earlier']['rampS'],'Changed rise time')
    require(active['stop'] is None and active['end']==EVENT+PLAN['observeS'] and
            active['profile']==PLAN['profile'] and active['gearKg']==PLAN['gearKg'],'Active comparison')
    return dict(sources=pin,stateHash=meta['stateHash'],eventS=EVENT,plan=PLAN,
                active=dict(firstContactS=active['firstTouch']['s']-EVENT,
                            end=active['trace'][-1],next=active['trace'][len(prefix)],
                            weightN=active['weightN']),
                restartDifferenceJ=meta['restartDifferenceJ'],matchedSamples=len(prefix),
                ascentSamples=control['result']['prefixChecked'],commonS=n*DT,
                approachMmPerS=(prefix[-1]['riseMm']-prefix[-2]['riseMm'])/.1,
                bodyLimitJ=earlier['bodyLimitJ'],original=original,faster=faster,
                gridAgreement=None,hardwareVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('folder','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    output = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(output,fp,indent=2,allow_nan=False)
        fp.write('\n')
