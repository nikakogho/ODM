"""Bound lower mass-property changes at the recorded inventory extrema."""
import argparse
from hashlib import sha256
from itertools import product
import json
from math import cos, hypot, isfinite, sin
from pathlib import Path

from scripts.nine_inventory_runs import ROOT, read, require

OUTPUT = 'project/nine-lower-shift.json'
NAMES = ('stock-motion','range-motion','inventory-runs','lower-match','stock-moments','volume')


def sources():
    names = ['project/nine-'+k+'.json' for k in NAMES]+[
        'project/posture-path.json','project/system-inputs.json','scripts/nine_lower_shift.py',
        'scripts/nine_lower_match.py','scripts/nine_inventory_runs.py','scripts/nine_place.js',
        'scripts/nine_follow.js','scripts/nine_range_motion.py','scripts/nine_stock_motion.py']
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in names}


def projected(v,flat):
    # The model records COM to joint. Express COM relative to joint at flat.
    y,z = v[-2:]
    return [-1000*(y*cos(flat)-z*sin(flat)),-1000*(y*sin(flat)+z*cos(flat))]


def quadratic(a,b,lo,hi):
    """Exact range of a*m-b*m*m including a possible interior maximum."""
    require(0<=lo<=hi and b>=0,'Invalid inertia interval')
    points = [lo,hi]
    if b>0 and lo<a/(2*b)<hi:
        points.append(a/(2*b))
    values = [m*(a-b*m) for m in points]
    return [min(values),max(values)]


def compare(case,pre,base,total,M,stored,g):
    y,z = case['centreMm']
    dy,dz = case['deltaMm']
    require(hypot(y-pre[0]-dy,z-pre[1]-dz)<1e-9,'Changed placement')
    d = hypot(dy,dz)
    r2 = lambda p:sum(((u-v)/1000)**2 for u,v in zip(p,base,strict=True))
    a = r2(case['centreMm'])-r2(pre)
    b = (d/1000)**2/M
    hy = (y-case['lowestMm'])/1000
    hz = hy/2 if case['variant'].endswith('-wide') else hy
    count = 2 if case['variant']=='sides' else 1
    require(abs((2*hy)**3*1000*count-case['litres'])<1e-8,'Changed box dimensions')
    return dict(variant=case['variant'],level=case['level'],litres=case['litres'],hits=case['hits'],
                deltaMm=[dy,dz],shiftMm=[m*d/M for m in stored],wholeShiftMm=[m*d/total for m in stored],
                heightKgM=sorted(m*dy/1000 for m in stored),depthKgM=sorted(m*dz/1000 for m in stored),
                uprightGravityNm=sorted(g*m*dz/1000 for m in stored),maxGravityNm=g*stored[1]*d/1000,
                pitchDeltaKgM2=quadratic(a,b,*stored),spreadBoundKgM2=stored[1]*(hy*hy+hz*hz))


def row(length,r,archive,model,layout,rho,litres):
    summary,body = r['summary'],r['body']
    step = r['dt']*1000
    require(r['kg']==120 and r['case']=='revised' and r['order']=='LBD' and r['stepMm']==10
            and r['planeMm']==160 and abs(body['movingKg']-120-r['gearKg'])<1e-9,'Different trip')
    if length==50:
        old, = [x for x in archive['rows'] if x['rawHash']==r['rawHash']]
        require(old['boundedThroughS']==12 and old['stop']==summary['stop']
                and old['endS']==summary['endS']==22,'Changed stop')
        paid = [old['tickLowerM'],old['tickUpperM']]
        through = 12
    else:
        require(summary['stop'] is None and summary['endS']==24 and r['availableEachM']*2==length,
                'Changed completed job')
        paid = r['paidRangeM']
        through = 24
    require(0<paid[0]<=paid[1]<length/2 and all(map(isfinite,paid)),'Bad inventory interval')
    active = [2*rho*p for p in paid]
    stored = [length*rho-a for a in reversed(active)]
    read22 = r['reading']['paidMm']/1000
    require(0<read22<length/2,'Invalid 22 s observation')
    B = projected(body['lowerCentre'],model['flat'])
    M,total = body['lowerKg'],body['movingKg']
    require(abs(M+body['upperKg']-total)<1e-9,'Mass discrepancy')
    cases = [compare(c,layout['preMm'],B,total,M,stored,model['gravity']) for c in layout['cases']]
    return dict(carriedM=length,stepMs=step,rawHash=r['rawHash'],gearKg=r['gearKg'],
                totalKg=total,lowerKg=M,lowerPitchKgM2=body['lowerInertia'][0],lowerMm=B,
                stop=summary['stop'],endS=summary['endS'],boundedThroughS=through,
                paidRangeM=paid,activeKg=active,storedKg=stored,
                idealStoredL=[m/rho*litres for m in stored],
                at22=dict(paidM=read22,activeKg=2*rho*read22,storedKg=rho*(length-2*read22)),
                fullStoredRangeKg=stored if through==24 else None,cases=cases)


def report():
    pins = sources()
    short,medium,archive,geometry,controls,volume = [read('project/nine-'+k+'.json') for k in NAMES]
    require(short['control']==medium['control'],'Different original controls')
    rho = read('project/system-inputs.json')['line']['gramsPerMetre']/1000
    litres = volume['rows'][0]['fullL']/volume['rows'][0]['carriedM']
    model, = [x['model'] for x in read('project/posture-path.json')['cases']
              if (x['profile'],x['kg'])==('tall',120)]
    layout, = [x for x in geometry['rows'] if (x['shape'],x['kg'])==('tall',120)]
    require(layout['preMm']==projected(model['lower'],model['flat']),'Different line point')
    rows = []
    for length,data in ((10,short['rows']),(32,medium['rows']),(50,short['control'])):
        for r in data:
            t = row(length,r,archive,model,layout,rho,litres)
            baseline, = [v['original'] for v in controls['rows'] if v['shape']=='tall'
                         and v['kg']==120 and v['stepMs']==t['stepMs']]
            removed = (50-length)*rho
            require(abs(baseline['lowerKg']-t['lowerKg']-removed)<1e-9 and
                    abs(baseline['gearKg']-t['gearKg']-removed)<1e-9,'Changed mass split')
            rows.append(t)
    require(sorted((r['carriedM'],r['stepMs']) for r in rows)==list(product((10,32,50),(.25,.5)))
            and pins==sources(),'Missing trip or changed input')
    return dict(sources=pins,gravity=model['gravity'],kgPerM=rho,preMm=layout['preMm'],rows=rows,
                physicalFit=None,loadedMotion=None,
                scope='Symmetric deployed length. Active mass remains at the original point. '
                      'Stored mass shifts inside the lower segment only. Original stops retained.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
