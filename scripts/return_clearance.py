"""Locate two contrasting approach states in the uninterrupted floor-aware replays."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/return-clearance.json'


def report():
    inputs = ['project/'+name+'.json' for name in ('second-reading','shape-return','shape-return-light')]
    files = inputs+['scripts/return_clearance.py','scripts/floor_return.py','scripts/continuous_climb.py']
    raw = {k:(ROOT/k).read_bytes() for k in files}
    rows = []
    for path in inputs:
        for r in json.loads(raw[path])['runs']:
            if r['method']!='second':
                continue
            trace = r['trace']
            if (r['gearKg']!=30 or r['stop'] or r['end']!=24 or r['firstTouch']['s']<=20
                    or len(trace)!=241 or any(abs(p['s']-i/10)>1e-10 for i,p in enumerate(trace))):
                raise ValueError('Changed floor run or sample grid')
            # The active descent starts after 12 s. Keep only full bins before first touch.
            bins = [i for i in range(121,len(trace)) if trace[i]['s']<r['firstTouch']['s']]
            def rate(i):
                return (trace[i-1]['riseMm']-trace[i]['riseMm'])*10
            fastest = max(bins,key=rate)
            def point(i):
                p = trace[i]
                if p['loadN']!=0 or p['gapMm']<=0:
                    raise ValueError('Already supported by floor')
                return dict(s=p['s'],downMmPerS=rate(i),riseMm=p['riseMm'],gapMm=p['gapMm'],
                            pullN=p['pullN'],floorN=p['loadN'],wallN=p['wallN'])
            rows.append(dict(kg=r['kg'],profile=r['profile'],dt=r['dt'],gearKg=r['gearKg'],
                             fastestEnd=point(fastest),transition=point(200),firstTouchS=r['firstTouch']['s']))
    return dict(sources={k:sha256(v).hexdigest() for k,v in raw.items()},rows=rows,
                intervalS=.1,interruptedDropMm=None,contactOutcome=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
