"""Compare two pack layouts with independently matched pitch-based returns."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_row_motion_cases as cases, nine_near_summary as metrics

b, require, read = cases.b, cases.require, cases.b.read
OUTPUT = 'project/nine-row-motion.json'
recovery = cases.experiment.previous.prior.compare.recovery


def sources():
    return {**cases.sources(), **{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/nine_row_motion.py','scripts/nine_near_summary.py')}}


def row(folder, case, dt, target, *, layout=None, kg=60):
    raw = cases.filename(folder,case,dt).read_bytes()
    data = json.loads(raw)
    body, r, ascent = data['body'], data['result'], data['ascent']
    order, step = cases.CASES[case if layout is None else layout]
    require((data['case'],data['order'],data['stepMm'],data['planeMm'],data['dt']) ==
            (case,order,step,cases.PLANE,dt),'Incorrect motion file')
    require((r['case'],r['dt'],r['method'],r['job']) == (case,dt,'pitch',[kg,'short',dt,1.9]),
            'Mismatched test')
    require(data['target']==target and r['matchM']==target['matchM']
            and r['referenceM']==target['referenceM'],'Changed return reference')
    require(not ascent['stop'] and recovery.digest(ascent['trace'])==r['ascentHash'],
            'Missing complete ascent')
    require(r['gearKg']==read(cases.frame.OUTPUT)['gearKg']
            and abs(body['totalKg']-kg-r['gearKg'])<1e-9
            and body['totalKg']==body['movingKg'] and (body['ratio'],body['capacityAh'])==(16,9),
            'Wrong moving model')
    if case=='control' and kg==60:
        require(dict(r,case='revised')==cases.near.original('revised',dt),'Changed control')
    summary = metrics.summarize(r)
    trip = r['trip']
    if trip:
        require(trip['prefixChecked']==481 and trip['stats']['maxAccelError']<1e-6,
                'Unmatched ascent or inconsistent acceleration')
        if summary['stage']=='complete':
            gaps = recovery.s.ref.gaps(trip['events'],trip['firstTouch']['s'],dt,trip['end'])
            require(abs(gaps['totalMs']-summary['freeMs'])<1e-8,'Different contact intervals')
    return dict(case=case,order=order,stepMm=step,planeMm=cases.PLANE,dt=dt,body=body,
                gearKg=r['gearKg'],matchM=r['matchM'],referenceM=r['referenceM'],target=target,
                events=r['events'],reading=r['observed'],summary=summary,
                stats=trip['stats'] if trip else None,packJ=trip.get('packJ') if trip else None,
                ascentHash=r['ascentHash'],traceHash=recovery.digest(trip['trace']) if trip else None,
                rawHash=sha256(raw).hexdigest())


def report(folder):
    pin = sources()
    require(read(folder/'identity.json')==cases.sources(),'Changed replay inputs')
    targets = {k:cases.experiment.targets(cases.prepare(k))[cases.K] for k in cases.CASES}
    rows = [row(folder,k,dt,targets[k]) for dt in cases.STEPS for k in cases.CASES]
    require(len(rows)==4 and pin==sources(),'Changed sources or missing comparison')
    return dict(sources=pin,kg=60,shape='short',rows=rows,
                pricedDrive=None,physicalFit=None,rangeValidated=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
