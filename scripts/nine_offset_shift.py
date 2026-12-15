"""Three mass snapshots for the single offset pair in the tall 120 kg comparison."""
import argparse
from hashlib import sha256
import json
from math import cbrt, cos, prod, sin
from pathlib import Path

from scripts import nine_lower_shift as prior

read, ROOT, require = prior.read,prior.ROOT,prior.require
OUTPUT = 'project/nine-offset-shift.json'
MAP = 'project/nine-lower-map.json'
PLACEMENT = 'project/nine-lower-offset.json'
MASS = prior.OUTPUT


def sources():
    names = [MAP,PLACEMENT,MASS,'project/posture-path.json','project/nine-stock-motion.json',
             'scripts/nine_offset_shift.py','scripts/nine_lower_shift.py','scripts/nine_inventory_runs.py',
             'scripts/nine_lower_map.js','scripts/nine_lower_offset.js','scripts/sole_mesh.js',
             'scripts/foot_response.py']
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in names}


def check(a,b):
    require(abs(a-b)<1e-9,'Control discrepancy')


def verify(data,pre):
    grid = read(MAP)
    require(grid['originMm']==[0,*[round(x,3) for x in pre]],'Changed hinge origin')
    row, = [r for r in data['rows'] if r['mask']=='guarded']
    pair = data['representative']
    scale = cbrt(1.90/row['litres'])
    for old,new in zip(row['boxes'],pair,strict=True):
        for i,(lo,hi) in enumerate(zip(old['lo'],old['hi'],strict=True)):
            origin = grid['originMm'][i]
            step = grid['stepMm']
            check(origin+step*(grid['offsets'][i]+(lo+hi)/2),new['centerMm'][i])
            check(step*(hi-lo)*scale/2,new['halfMm'][i])
        check(prod(2*h for h in new['halfMm'])/1e6,.95)
    a,b = pair
    require(a['halfMm']==b['halfMm'] and a['centerMm'][1:]==b['centerMm'][1:],
            'Unequal sagittal envelopes')
    check(a['centerMm'][0],-b['centerMm'][0])
    return [0.,*a['centerMm'][1:]]


def snapshot(r,pre,centre,half,gravity,label,m):
    M = r['lowerKg']
    total = r['totalKg']
    delta = [(x-p)/1000 for x,p in zip(centre[1:],pre,strict=True)]
    change = [m*d for d in delta]
    def radius2(v):
        return sum(((p-b)/1000)**2 for p,b in zip(v,r['lowerMm'],strict=True))
    point = m*(radius2(centre[1:])-radius2(pre))-sum(v*v for v in change)/M
    # Two equal uniform rectangular masses have identical y,z extents.
    # Separation in x does not change inertia around the x (pitch) axis.
    spread = m*sum((v/1000)**2 for v in half[1:])/3
    final = r['lowerPitchKgM2']+point+spread
    active = r['activeKg'][0]+r['storedKg'][1]-m
    check(active+m,.82)
    require(final>0 and min(active,m)>0,'Invalid mass properties')
    return dict(stepMs=r['stepMs'],sample=label,storedKg=m,activeKg=active,lowerKg=M,
                totalKg=total,gearKg=r['gearKg'],heightKgM=change[0],depthKgM=change[1],
                shiftMm=[1000*v/M for v in change],wholeShiftMm=[1000*v/total for v in change],
                uprightGravityNm=gravity*change[1],pointDeltaKgM2=point,spreadKgM2=spread,
                pitchDeltaKgM2=point+spread,finalPitchKgM2=final)


def report():
    pin = sources()
    data,prior_data = read(PLACEMENT),read(MASS)
    pre = prior_data['preMm']
    centre = verify(data,pre)
    model, = [x['model'] for x in read('project/posture-path.json')['cases']
              if (x['profile'],x['kg'])==('tall',120)]
    a = model['flat']
    y,z = model['lower']
    check(pre[0],-1000*(cos(a)*y-sin(a)*z))
    check(pre[1],-1000*(sin(a)*y+cos(a)*z))
    rows = []
    for r in prior_data['rows']:
        if r['carriedM']!=10:
            continue
        record, = [v for v in read('project/nine-stock-motion.json')['rows'] if v['rawHash']==r['rawHash']]
        require(r['endS']==24 and r['stop'] is None and record['kg']==120,'Changed baseline')
        check(r['lowerPitchKgM2'],record['body']['lowerInertia'][0])
        check(r['at22']['activeKg'],2*prior_data['kgPerM']*record['reading']['paidMm']/1000)
        for label,m in zip(('minimum','maximum','at22'),(*r['storedKg'],r['at22']['storedKg']),strict=True):
            rows.append(snapshot(r,pre,centre,data['representative'][0]['halfMm'],model['gravity'],label,m))
    require(len(rows)==6 and pin==sources(),'Changed evidence')
    return dict(sources=pin,preMm=pre,centreMm=centre,boxes=data['representative'],rows=rows,
                confirmedCrossing=any(e['common'] for e in data['search']['events']),
                enclosureMassKg=None,physicalFit=None,loadedMotion=None,
                scope='Equal uniform distribution of the stored portion only. Active mass kept at '
                      'the pre-frame point. No enclosure mass, moving contents or lateral analysis.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
