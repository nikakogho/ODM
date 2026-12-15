"""Audit the fixed 22-second storage assumption against four existing 10 m controls."""
import argparse
from hashlib import sha256
import json
from math import isclose
from pathlib import Path

from scripts.nine_inventory_runs import ROOT, read, require

OUTPUT = 'project/nine-region-scope.json'
SHORT = 'project/nine-short-stock.json'
TALL = 'project/nine-stock-motion.json'
CHECK = 'project/nine-site-stock.json'
LABELS = 'project/nine-packspace-inputs.json'
INPUTS = 'project/system-inputs.json'
MODEL = 'project/posture-path.json'
CASES = (('short',60,155,SHORT),('tall',120,160,TALL))


def sources():
    files = [SHORT,TALL,CHECK,LABELS,INPUTS,MODEL,'scripts/nine_inventory_runs.py',
             'scripts/nine_stock_motion.py','scripts/nine_short_stock.py','scripts/nine_region_scope.py']
    return {name:sha256((ROOT/name).read_bytes()).hexdigest() for name in files}


def snapshot(values):
    minimum,at22,maximum = values
    require(0<minimum<=at22<=maximum,'Reading outside storage range')
    return dict(minimum=minimum,at22=at22,maximum=maximum)


def observe(shape,kg,plane,row,check,rho,labels,gravity):
    require(row['kg']==kg and row.get('shape',shape)==shape and row['planeMm']==plane
            and row['case']=='revised' and row['order']=='LBD' and row['stepMm']==10
            and row['availableEachM']==5 and row['summary']['stage']=='complete'
            and not row['summary']['stop'] and row['summary']['endS']==24,'Different return')
    require(row['rawHash']==check['controlHash'] and row['paidRangeM']==check['controlPaidRangeM']
            and row['gearKg']==check['controlGearKg'] and check['kg']==kg
            and check['availableEachM']==5,'Changed control')
    body = row['body']
    require(isclose(body['lowerKg']+body['upperKg'],body['movingKg'])
            and isclose(body['movingKg'],kg+row['gearKg']),'Changed moving mass')
    lo,hi = row['paidRangeM']
    paid = row['reading']['paidMm']/1000
    require(0<lo<=paid<=hi<5,'Invalid deployed length')
    # The same deployment applies on each side. Keep the original 10 m total.
    stored = [5-v for v in (hi,paid,lo)]
    kg_pair = [2*rho*v for v in stored]
    require(isclose(kg_pair[0],check['offWearerKg']) and
            isclose(kg_pair[0]+check['frozenKg'],10*rho),'Changed inventory')
    difference = [kg_pair[i]-kg_pair[1] for i in (0,2)]
    comparisons = []
    for item in labels:
        rate = 1000*item['litres']/item['metres']
        volumes = [rate*v for v in stored]
        comparisons.append(dict(basis=item['name'],mlPerM=rate,perSideMl=snapshot(volumes),
                           additionalPeakMl=volumes[2]-volumes[1]))
    # A normalized sensitivity only. The unresolved displacement is a vector
    # from the retained active-line point to the centroid of the stored share.
    return dict(shape=shape,kg=kg,dt=row['dt'],rawHash=row['rawHash'],paidRangeM=[lo,hi],paid22M=paid,
                gearKg=row['gearKg'],lowerKg=body['lowerKg'],storedEachM=snapshot(stored),
                storedKg=snapshot(kg_pair),fractionStored=snapshot([v/5 for v in stored]),
                deltaKg=difference,peakAboveFrozenPercent=100*difference[1]/kg_pair[1],
                lowerShiftMmPer100Mm=[100*m/body['lowerKg'] for m in difference],
                uprightMomentNmPer100Mm=[.1*gravity*m for m in difference],labels=comparisons)


def report():
    pins = sources()
    for src in (SHORT,TALL,CHECK):
        require(all(pins[k]==v for k,v in read(src)['sources'].items() if k in pins),
                'Different input revision for '+src)
    line = read(INPUTS)['line']
    rho = line['gramsPerMetre']/1000
    archive = read(CHECK)
    require(rho==.082 and archive['gramsPerM']==82 and archive['inventoryM']==10,'Changed inventory')
    labels = [v for v in read(LABELS)['examples'] if v['name'] in ('Petzl BUCKET 15','Petzl BUCKET 30')]
    require([(v['litres'],v['metres'],v['diameterMm']) for v in labels]==[(15,45,11),(30,115,11)]
            and '11 mm' in line['name'],'Changed capacity references')
    rows = []
    for shape,kg,plane,source in CASES:
        model, = [r['model'] for r in read(MODEL)['cases'] if (r['profile'],r['kg'])==(shape,kg)]
        for dt in (.00025,.0005):
            row, = [r for r in read(source)['rows'] if r['dt']==dt]
            check, = [r for r in archive['rows'] if (r['shape'],r['dt'])==(shape,dt)]
            rows.append(observe(shape,kg,plane,row,check,rho,labels,model['gravity']))
    require(pins==sources(),'Inputs changed')
    return dict(sources=pins,inventoryM=10,kgPerM=rho,lineKg=10*rho,rows=rows,
                scope='Two complete 10 m control returns at two time steps each. Mass sums both sides. '
                      'Volumes use linear extrapolation of matched 11 mm labels for one side. '
                      'The 100 mm displacement is a normalization for the frozen allocation error.',
                actualPacking=None,regionCapacity=None,loadedTrajectory=None,
                timeVaryingTransfer=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write('\n')
