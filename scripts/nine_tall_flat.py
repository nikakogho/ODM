"""Keep the wall-supported rejection separate from the flat-only counterfactual."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_tall_flat_cases as cases

ROOT, read, require, prior = cases.ROOT, cases.read, cases.require, cases.prior
OUTPUT = 'project/nine-tall-flat.json'


def sources():
    return {**cases.sources(), 'scripts/nine_tall_flat.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def post(samples,dt,trip):
    # The sample at 22 s belongs to the unchanged prefix. For durations
    # integrate half-open intervals and keep the final state separately.
    n = round((trip['end']-22)/dt)+1
    if trip['stop'] and trip['stop'].startswith('Floor solve returned'):
        n -= 1
    require(len(samples)==n and n>0 and
            all(abs(r['s']-(22+i*dt))<1e-9 for i,r in enumerate(samples)),
            'Incomplete terminal sample grid')
    for r in trip['trace']:
        if r['s']<22:
            continue
        sample = samples[round((r['s']-22)/dt)]
        require(r['loadN']==sample['floorN'] and r['s']==sample['s'] and r['wallN']==sample['wallN'],
            'Recorded terminal samples differ from saved trace')
    hold = None
    if not trip['stop']:
        last = [r for r in samples if r['s']>=23]
        hold = dict(count=len(last),modes=sorted({r['mode'] for r in last}),
                    minWallN=min(r['wallN'] for r in last),maxWallN=max(r['wallN'] for r in last),
                    minFloorN=min(r['floorN'] for r in last),maxFloorN=max(r['floorN'] for r in last),
                    maxTiltDeg=max(abs(r['tiltDeg']) for r in last),
                    maxRateRadS=max(abs(r['rateRadS']) for r in last),
                    bothEdgesTicks=sum(r['rearN']>0 and r['frontN']>0 for r in last))
        require(hold['count']==trip['pause']['count']==round(1/dt)+1 and
                hold['minWallN']==trip['pause']['minWallN'] and
                hold['minFloorN']==trip['stats']['minHoldLoadN'] and
                hold['maxFloorN']==trip['stats']['maxHoldLoadN'],'Hold ledger mismatch')
    changes = [dict(s=r['s'],touching=r['wallN']>0) for i,r in enumerate(samples)
               if not i or (samples[i-1]['wallN']>0)!=(r['wallN']>0)]
    return dict(count=n,first=samples[0],last=samples[-1],hold=hold,wallEvents=changes,
                firstZeroS=next((r['s'] for r in samples if r['wallN']==0),None),
                zeroWallMs=1000*dt*sum(r['wallN']==0 for r in samples[:-1]))


def row(folder,ref,old):
    dt = old['dt']
    result = prior.row(folder,ref,dt)
    path = prior.cases.filename(folder/'120','revised',dt)
    raw = read(path)
    selected = cases.choose(old['reading'])
    require(old['summary']['stop']==cases.STOP and old['summary']['endS']==22
            and result['reading']==dict(old['reading'],estimateMm=selected['paidMm'])
            and all(result[k]==old[k] for k in ('body','order','stepMm','gearKg','matchM','referenceM',
                                               'target','ascentHash','ascentRiseMm','positionCheck'))
            and [e for e in result['events'] if e['s']<=22]==old['events'],'Changed strict control')
    post_data = (folder/f'post-{round(dt*1e6)}.json').read_bytes()
    records = json.loads(post_data)
    require(records[0]['floorN']==old['reading']['loadN'],'Changed gate force')
    changes = [r for r in result['events'] if r['s']>22]
    require([(r['s'],r['mode']) for r in changes]==[
        (r['s'],r['mode']) for i,r in enumerate(records) if i and r['mode']!=records[i-1]['mode']],
            'Contact histories disagree')
    require(all(abs(r['floorN']-r['rearN']-r['frontN'])<1e-6 for r in records),
            'Floor force not recovered from edges')
    angles = raw['rotationRad'][:round(22/dt)+1]
    require(len(angles)==round(22/dt)+1,'Incomplete matched approach')
    return dict(result,strictStop=old['summary']['stop'],strictRawHash=old['rawHash'],
                prefixPitchHash=sha256(json.dumps(angles,separators=(',',':')).encode()).hexdigest(),
                prefixTicks=len(angles),selected=selected,postHash=sha256(post_data).hexdigest(),
                post=post(records,dt,raw['result']['trip']))


def report(folder):
    pin = sources()
    require(read(folder/'identity.json')==cases.sources(),'Changed solver')
    ref, = [r for r in read(prior.cases.static.OUTPUT)['rows'] if r['kg']==120 and r['case']=='revised']
    rows = [row(folder,ref,r) for r in read(prior.OUTPUT)['rows'] if r['kg']==120]
    require(sorted(r['dt'] for r in rows)==[.00025,.0005] and pin==sources(),'Changed input or grid')
    return dict(sources=pin,kg=120,shape='tall',rows=rows,
                scope='Diagnostic only. Original wall-supported endpoint remains rejected. '
                      'After 22 s the flat candidate is followed without requiring wall pressure.',
                physicalFit=None,pricedDrive=None,rangeValidated=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
