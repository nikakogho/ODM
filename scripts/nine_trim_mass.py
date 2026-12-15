"""Compare the reduced shared region with matched static 10 m controls."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from math import dist, isclose
from pathlib import Path

from scripts import nine_region_mass as prior

ROOT,read,require = prior.ROOT,prior.read,prior.require
OUTPUT = 'project/nine-trim-mass.json'
TRIM = 'project/nine-region-trim.json'
MOTION = 'project/nine-region-motion.json'
BIAS = 'project/nine-bias-bounds.json'
KEYS = ('heightKgM','depthKgM','pitchKgM2','heelMm')


def sources():
    pin = prior.sources()
    require(read(prior.OUTPUT)['sources']==pin,'Changed 881-cell controls')
    for k in (TRIM,MOTION,BIAS,prior.OUTPUT,'scripts/nine_trim_mass.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def variable(row,region,q):
    # Transfer q kg between the pre-frame point and distributed region.
    # The total stays fixed. Recenter pitch inertia once from the frozen COM.
    c,p,b = region['centreMm'],row['preMm'],row['lowerMm']
    dy,dz = [q*(v-u)/1000 for v,u in zip(c,p,strict=True)]
    coefficient = (dist(c,b)**2-dist(p,b)**2)/1e6+region['spreadM2']
    inertia = q*coefficient-(dy**2+dz**2)/row['lowerKg']
    return dict(heightKgM=dy,depthKgM=dz,heelMm=1000*dz/row['totalKg'],pitchKgM2=inertia)


def report(prepared=None):
    pin = sources()
    trim,full,old,motion,bias = map(read,(TRIM,prior.REGION,prior.OUTPUT,MOTION,BIAS))
    region = prior.geometry(trim)
    require(all(trim[k]==full[k] for k in ('dims','stepMm','offsets','originMm')) and
            set(map(tuple,trim['cells']))<set(map(tuple,full['cells'])) and
            trim['surveyPoses']==60 and trim['demandCells']==338 and
            trim['cellsPerSide']==region['cellsPerSide']==725,'Changed comparison')
    # The lateral outer bound depends on the two extreme faces only.
    def span(data):
        x = [v[0] for v in data['cells']]
        return (max(x)-min(x)+1)*data['stepMm']
    require(isclose(span(full),span(trim)),'Recompute lateral bound')
    if prepared is None:
        with ProcessPoolExecutor(max_workers=2) as pool:
            rows = sum(pool.map(prior.run,[(kg,region,[.93]) for kg in (60,120)]),[])
    else:
        require(prepared['region']==region,'Changed prepared geometry')
        rows = prepared['rows']
    require(sorted((r['kg'],r['dt']) for r in rows)==
            [(kg,dt) for kg in (60,120) for dt in prior.offset.STEPS],'Unpaired statics')
    for r in rows:
        def match(v):
            return (v['kg'],v['dt'])==(r['kg'],r['dt'])
        ctrl, = [v for v in old['rows'] if v['addedKg']==.93 and match(v)]
        trip, = [v for v in motion['rows'] if match(v)]
        lateral, = [v for v in bias['rows'] if match(v)]
        require(all(r[k]==ctrl[k]==trip['frozen'][k] for k in
                    ('addedKg','storedKg','lowerKg','gearKg','totalKg','preMm','rawHash'))
                and ctrl['static']==trip['static'] and trip['capacityThroughS']==24,
                'Different mass or control')
        lo,hi = trip['trial']['paidRangeM']
        minimum,peak = [(10-2*v)*.082 for v in (hi,lo)]
        require(0<=minimum<=r['storedKg']<=peak<=.82 and
                isclose(peak*span(trim)/2,lateral['peakKgMm']),'Changed peak or frozen mass')
        delta = {k:r[k]-ctrl[k] for k in KEYS}
        require(isclose(delta['heelMm'],1000*delta['depthKgM']/r['totalKg'],abs_tol=1e-10),
                'Lost heel check')
        r.update(trim=delta,minKg=minimum,peakKg=peak,
                 minimum=variable(r,region,minimum-r['storedKg']),
                 peak=variable(r,region,peak-r['storedKg']),
                 lateralPeakKgMm=lateral['peakKgMm'],lateralRemainingKgMm=lateral['remainingKgMm'])
    require(pin==sources(),'Changed evidence')
    return dict(sources=pin,region=region,controlRegion=old['region'],rows=rows,
                lateralControls=bias['controls'],lateralSpanMm=span(trim),loadedMotion=None,
                measuredOffset=None,actualPacking=None,physicalFit=None,
                scope='Static 725-cell comparison with both step-specific frozen masses. '
                      'Variable allocations reuse 881-cell paid extrema as sensitivities only. '
                      'No dynamic prediction or extrapolation to survey standing.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
