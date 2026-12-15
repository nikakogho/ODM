"""Summarize fresh matched returns on the tall shape at both grid spacings."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_tall_cases as cases, nine_row_motion as previous

ROOT, read, require = cases.ROOT,cases.read,cases.require
OUTPUT = 'project/nine-tall-motion.json'


def sources():
    return {**cases.sources(),**previous.sources(),
            'scripts/nine_tall_motion.py':sha256(Path(__file__).read_bytes()).hexdigest()}


@lru_cache(maxsize=2)
def setup(kg):
    with cases.static.profile(kg):
        return cases.static.model.model('revised')[:2]


@lru_cache(maxsize=2)
def static_position(kg):
    cfg,m = setup(kg)
    slip = cases.static.model.drive.slip
    path = list(slip.solve(m,.3,200))
    reverse = slip.advance(m,.995,.3,path[-1]['s'])
    x = slip.location(m,reverse)
    valid, = [r for r in cases.study.s.solve(m,cfg,x) if not r['reasons']]
    ref, = [r for r in read(cases.static.OUTPUT)['rows'] if r['kg']==kg and r['case']=='revised']
    require(abs(valid['paidMm']-ref['reverse']['finalEstimateMm'])<1e-8,'Changed static endpoint')
    return dict(locationM=x,wallN=sum(reverse['rows']),finalWallN=sum(valid['pose']['rows']),
                mode=valid['pose']['mode'],finalPaidMm=valid['paidMm'])


def positions(kg,reading):
    """Re-evaluate equilibrium at both the inferred and true simulated locations."""
    if 'usedM' not in reading:
        return None
    cfg,m = setup(kg)
    def summarize(targets):
        return [dict(mode=t['pose']['mode'],wallN=sum(t['pose']['rows']),
                     paidMm=t['paidMm'],reasons=t['reasons']) for t in targets]
    def solve(key):
        return summarize(cases.study.s.solve(m,cfg,reading[key]))
    inferred = solve('usedM')
    require(inferred==summarize(reading['targets']),'Changed inferred targets')
    static = static_position(kg)
    # Only sample within the observed difference. Do not move the foot in
    # the actual replay or relax the original requirement for wall force.
    inside = []
    for f in (.25,.5,.75):
        x = reading['location']+f*(static['locationM']-reading['location'])
        inside.append(dict(fraction=f,locationM=x,targets=summarize(cases.study.s.solve(m,cfg,x))))
    return dict(inferred=inferred,actual=solve('location'),staticReverse=static,
                actualMinusStaticMm=1000*(reading['location']-static['locationM']),between=inside)


def row(folder,ref,dt):
    kg,shape = ref['kg'],cases.static.SHAPE
    path = cases.filename(folder/str(kg),'revised',dt)
    raw = path.read_bytes()
    data = json.loads(raw)
    r,body,ascent,target = (data[k] for k in ('result','body','ascent','target'))
    for k in ('case','order','stepMm','planeMm'):
        require(data[k]==ref[k],'Different layout '+k)
    require(data['dt']==r['dt']==dt and r['case']=='revised' and r['method']=='pitch'
            and r['job']==[kg,shape,dt,1.9],'Wrong motion key')
    require(r['matchM']==ref['matchM']==target['matchM'] and
            r['referenceM']==ref['referenceM']==target['referenceM'] and
            target['k']==cases.base.K and target['groundN']==ref['reverse']['loadN']
            and target['mode']==ref['reverse']['mode'],'Different return target')
    require(r['gearKg']==ref['gearKg'] and abs(body['totalKg']-kg-r['gearKg'])<1e-9
            and body['totalKg']==body['movingKg'] and (body['ratio'],body['capacityAh'])==(16,9)
            and body['upperCentre']==[0.,*ref['upper']] and abs(body['upperKg']-ref['upperKg'])<1e-10
            and all(abs(x-y)<1e-9 for x,y in zip(body['upperInertia'],ref['upperInertia'],strict=True))
            and abs(r['events'][0]['loadN']-ref['start']['loadN'])<1e-6,'Different body or stance')
    trip = r['trip']
    for record in (ascent,trip):
        if record:
            require((record['kg'],record['profile'],record['gearKg'])==(kg,shape,r['gearKg']),
                    'Wrong moving model')
    require(previous.recovery.digest(ascent['trace'])==r['ascentHash'],'Different ascent')
    if ascent['stop']:
        require(trip is None and not r['observed'],'Return after stopped ascent')
        summary = dict(stage='ascent',stop=ascent['stop'],endS=ascent['end'],riseMm=ascent['stats'].get('maxRiseMm'),
                       freeMs=None,firstS=None,gaps=None,footN=None,mode=None,landing=None,
                       lowPercent=None,highPercent=None,finalPercent=None,positionErrorMm=None,paidErrorMm=None)
    else:
        require(ascent['end']==12,'Unexplained partial ascent')
        summary = previous.metrics.summarize(r)
    if trip:
        require(trip['prefixChecked']==481 and trip['stats']['maxAccelError']<1e-6,
                'Inconsistent return prefix or solver error')
        if summary['stage']=='complete':
            gaps = previous.recovery.s.ref.gaps(trip['events'],trip['firstTouch']['s'],dt,trip['end'])
            require(abs(gaps['totalMs']-summary['freeMs'])<1e-8,'Unmatched contact duration')
    return dict(kg=kg,case=r['case'],order=ref['order'],stepMm=ref['stepMm'],planeMm=ref['planeMm'],
                dt=dt,body=body,gearKg=r['gearKg'],matchM=r['matchM'],referenceM=r['referenceM'],
                target=target,events=r['events'],reading=r['observed'],summary=summary,
                ascentRiseMm=ascent['stats'].get('maxRiseMm'),positionCheck=positions(kg,r['observed']),
                stats=trip['stats'] if trip else None,packJ=trip.get('packJ') if trip else None,
                ascentHash=r['ascentHash'],traceHash=previous.recovery.digest(trip['trace']) if trip else None,
                rawHash=sha256(raw).hexdigest())


def report(folder):
    pin = sources()
    require(read(folder/'identity.json')==cases.sources(),'Changed inputs')
    starts = [r for r in read(cases.static.OUTPUT)['rows'] if r['case']=='revised']
    missed = [dict(kg=r['kg'],stop=r['stop']) for r in starts if r['stop']]
    rows = [row(folder,r,dt) for r in starts if not r['stop'] for dt in cases.STEPS]
    require(len(rows)+2*len(missed)==4 and pin==sources(),'Incomplete comparison')
    return dict(sources=pin,shape=cases.static.SHAPE,rows=rows,failedStarts=missed,
                pricedDrive=None,physicalFit=None,rangeValidated=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
