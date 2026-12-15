"""Compare the 10 m and 32 m tall returns with identical floor and wall sampling."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_range_landing as original

ROOT,read,require = original.ROOT,original.read,original.require
stock = original.stock
OUTPUT = 'project/nine-light-landing.json'
capture = original.record


def record(job):
    with patch.object(original,'prior',stock):
        return capture(job)


def generate(path):
    with patch.multiple(original,record=record,prior=stock):
        original.generate(path)


def sources():
    pin = original.sources()
    require(pin==read(original.OUTPUT)['sources'],'Different 32 m observation')
    require(read(stock.OUTPUT)['sources']==stock.sources(),'Different 10 m observation')
    for name in (original.OUTPUT,stock.OUTPUT,'scripts/nine_light_landing.py'):
        digest = sha256((ROOT/name).read_bytes()).hexdigest()
        require(pin.setdefault(name,digest)==digest,'Changed reference '+name)
    return pin


def gap_ticks(row):
    return {i for first,end in row['wallGaps'] for i in range(first,end)}


def comparison(row):
    dt = row['dt']
    start,end = round(22/dt),round(23/dt)
    gaps = gap_ticks(row)
    transfer = {i for i in gaps if start<=i<end}
    require(abs(len(transfer)*dt*1000-row['support'][0]['zeroWallMs'])<1e-9,'Transfer mismatch')
    impulse, = [w['impulseNs'] for w in row['windows'] if w['ms']==250]
    return dict(zeroMs=len(transfer)*dt*1000,gaps=row['wallGaps'],
                sampledZeroS=[i/10 for i in range(220,230) if round(i/10/dt) in transfer],
                floorFreeMs=row['summary']['freeMs'],impulse250Ns=impulse,
                peak250N=max(w['peakN'] for w in row['windows'] if w['ms']==250),
                minHoldWallN=row['pause']['minWallN'])


def report(folder,control):
    pin = sources()
    # Reuse the exact same checks and half-open windows for both inventories.
    with patch.object(original,'prior',stock):
        result = original.report(folder,control)
    results = []
    for row in result['rows']:
        dt = row['dt']
        other, = [r for r in read(original.OUTPUT)['rows'] if r['dt']==dt]
        raw = (folder/str(stock.KG)/f'floor-{round(dt*1e6)}.json').read_bytes()
        require(sha256(raw).hexdigest()==row['floorHash'],'Different floor recording')
        start,end = round(22/dt),round(23/dt)
        observed = [p[5] for p in json.loads(raw) if start<=p[0]<end]
        require(len(observed)==end-start and min(observed)>=0.,'Invalid wall history')
        row['transferWallN'] = observed
        common = gap_ticks(row)&gap_ticks(other)&set(range(start,end))
        results.append(dict(dt=dt,ten=comparison(row),thirtyTwo=comparison(other),
                            simultaneousZeroMs=len(common)*dt*1000))
    require(pin==sources(),'Inputs changed')
    return dict(result,sources=pin,comparison=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate',type=Path)
    parser.add_argument('--folder',type=Path)
    parser.add_argument('--control',type=Path,default=ROOT/'tmp/tall-533')
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.generate:
        generate(args.generate)
    elif args.folder and args.output:
        result = report(args.folder,args.control)
        with args.output.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(result,stream,allow_nan=False,indent=2)
            stream.write('\n')
    else:
        parser.error('Choose --generate or both --folder and --output')
