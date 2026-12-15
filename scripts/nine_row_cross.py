"""Separate layout and return reference by replaying the two off-diagonal cases."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_row_cross_cases as cases, nine_row_motion as motion

b, require, read = motion.b, motion.require, motion.read
OUTPUT = 'project/nine-row-cross.json'


def sources():
    pin = motion.sources()
    require(read(motion.OUTPUT)['sources']==pin,'Changed paired returns')
    return {**pin, **cases.sources(), **{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
            for k in (motion.OUTPUT, 'scripts/nine_row_cross.py')}}


def report(folder):
    pin = sources()
    require(read(folder/'identity.json')==cases.sources(),'Different crossed inputs')
    base = {(r['case'],r['dt']):r for r in read(motion.OUTPUT)['rows']}
    rows = []
    for key,layout in cases.CASES.items():
        setup = cases.prepare(key)
        for dt in cases.STEPS:
            own, other = base[layout,dt], base[cases.DONOR[key],dt]
            target = cases.target(key,setup,other['target'])
            r = motion.row(folder,key,dt,target,layout=layout)
            for field in ('body','ascentHash','gearKg','order','stepMm','matchM','planeMm'):
                require(own[field]==r[field],'Changed '+field)
            require(r['referenceM']==other['referenceM']!=own['referenceM'],'Wrong donor')
            prefix = [e for e in r['events'] if e['s']<=20.5]
            require(prefix==[e for e in own['events'] if e['s']<=20.5],'Different early contact')
            r.update(case=layout,shiftMm=1000*(r['referenceM']-own['referenceM']),
                     pairedRawHash=own['rawHash'],sourceCase=other['case'])
            rows.append(r)
    require(pin==sources() and len(rows)==4,'Incomplete or changed comparison')
    return dict(sources=pin,kg=60,shape='short',rows=rows,
                pricedDrive=None,physicalFit=None,rangeValidated=None,precisionRequired=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
