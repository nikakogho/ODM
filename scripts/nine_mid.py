"""Compare the middle wearer mass on the tall drawing with the strict return matrix."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_mid_cases as cases, nine_tall_motion as tall

ROOT, read, require, KG = cases.ROOT, cases.read, cases.require, cases.KG
OUTPUT = 'project/nine-mid.json'
MATRIX = 'project/nine-return-matrix.json'


def sources():
    return {**cases.sources(), **tall.sources(),
            **{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in (MATRIX,'scripts/nine_mid.py')}}


def row(folder, ref, dt):
    # The original static lookup covers only the two endpoint masses.
    # Route that lookup to this run's new static reference, leaving the
    # pitch estimator, positive wall criterion and return schedule intact.
    def reference(key):
        if key==cases.static.OUTPUT:
            return dict(rows=[ref])
        return read(key)

    with cases.admit(), patch.object(tall,'read',reference):
        out = tall.row(folder,ref,dt)
    raw = cases.tall.filename(folder/str(KG),'revised',dt).read_bytes()
    require(sha256(raw).hexdigest()==out['rawHash'],'Replaced raw recording')
    data = json.loads(raw)
    trip = data['result']['trip']
    s = out['summary']
    hold = None
    if s['stage']=='complete':
        hold = trip['pause']
        require(s['endS']==24 and hold['count']==round(1/dt)+1,'Partial hold')
        initial = trip['initialLoadN']
        error = max(abs(out['stats'][k]-initial) for k in ('minHoldLoadN','maxHoldLoadN'))
        require(abs(hold['maxLoadErrorN']-error)<1e-8,'Floor discrepancy')
        require(sum(not t['reasons'] for t in out['reading']['targets'])==1,
                'Missing unique position')
    out.update(hold=hold,prefixChecked=trip['prefixChecked'] if trip else None)
    return out


def entry(r):
    s = r['summary']
    return dict(shape='tall',kg=KG,diagnostic=False,stepMs=1000*r['dt'],gearKg=r['gearKg'],
                endS=s['endS'],freeMs=s['freeMs'],minWallN=r['hold']['minWallN'] if r['hold'] else None,
                minFloorPercent=s['lowPercent'],maxFloorPercent=s['highPercent'])


def report(folder):
    pin = sources()
    require(read(folder/'identity.json')==cases.sources(),'Changed solver inputs')
    ref = read(folder/'static.json')
    require((ref['kg'],ref['case'],ref['planeMm'],ref['order'],ref['stepMm'])==
            (KG,'revised',160,'LBD',10),'Incorrect intermediate body')
    controls = [r for r in read(MATRIX)['rows'] if r['shape']=='tall' and not r['diagnostic']]
    require(sorted((r['kg'],r['stepMs']) for r in controls)==[(60,.25),(60,.5),(120,.25),(120,.5)]
            and all(r['gearKg']==ref['gearKg'] for r in controls),'Changed comparison set')
    # Isolate the lookup cache from any previous call using a different file.
    tall.static_position.cache_clear()
    tall.setup.cache_clear()
    try:
        rows = [] if ref['stop'] else [row(folder,ref,dt) for dt in sorted(cases.STEPS)]
    finally:
        tall.static_position.cache_clear()
        tall.setup.cache_clear()
    require(pin==sources(),'Changed sources')
    return dict(sources=pin,shape='tall',kg=KG,static=ref,rows=rows,matrix=list(map(entry,rows)),
                controls=controls,rangeValidated=None,physicalFit=None,pricedDrive=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
