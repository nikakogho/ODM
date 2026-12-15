"""Compare the two short 120 kg replays, including energy at the model terminals."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_row_heavy_cases as cases, nine_row_motion as motion

require, ROOT, read = cases.require, cases.ROOT, cases.read
OUTPUT = 'project/nine-row-heavy-motion.json'


def sources():
    return {**motion.sources(), **cases.sources(), **{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/nine_row_heavy_motion.py', motion.OUTPUT)}}


def row(folder, static, dt, target):
    case = static['case']
    raw = cases.filename(folder,case,dt).read_bytes()
    data = json.loads(raw)
    trip = data['result']['trip']
    require(data['ascent']['kg']==120 and (not trip or trip['kg']==120),'Wrong wearer')
    r = motion.row(folder,case,dt,target,kg=120)
    require(r['rawHash']==sha256(raw).hexdigest() and r['referenceM']==static['referenceM']
            and r['matchM']==static['matchM'],'Unmatched heavy replay')
    body = r['body']
    require(body['upperCentre']==[0,*static['upper']] and body['upperKg']==static['upperKg']
            and all(abs(x-y)<1e-9 for x,y in zip(body['upperInertia'],static['upperInertia'],strict=True))
            and abs(r['events'][0]['loadN']-static['start']['loadN'])<1e-6,'Different body or stance')
    phases = data['phases']
    if r['summary']['stage']=='complete':
        require(len(phases)==2 and all(p['steps']==round(12/dt) for p in phases),
                'Missing energy samples')
        net = sum(p['drawJ']-p['returnedJ'] for p in phases)
        require(abs(net-trip['dcJ'])<1e-6 and abs(net+trip['packLossJ']-trip['packJ'])<1e-6,
                'Energy did not close')
    else:
        require(phases is None,'No full energy claim after stop')
    r.update(phases=phases,dcJ=trip.get('dcJ') if trip else None,
             packLossJ=trip.get('packLossJ') if trip else None)
    return r


def report(folder):
    pin = sources()
    require(read(folder/'identity.json')==cases.sources(),'Changed heavy inputs')
    rows = []
    for static in read(cases.static.OUTPUT)['rows']:
        setup = cases.static.prepare(static['case'])
        target = cases.motion.experiment.targets(setup)[cases.motion.K]
        rows.extend(row(folder,static,dt,target) for dt in cases.STEPS)
    require(len(rows)==4 and pin==sources(),'Changed comparison')
    return dict(sources=pin,kg=120,shape='short',rows=rows,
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
