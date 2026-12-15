"""Match a fixed mirrored cell region to the two frozen 10 m inventory controls."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from math import fsum, sqrt
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_enclosure_mass as old, nine_short_stock as short

ROOT,read,require = old.ROOT,old.read,old.require
stock,offset = old.stock,old.offset
REGION = 'project/nine-region.json'
DEMAND = 'project/nine-free-shape.json'
OUTPUT = 'project/nine-region-mass.json'
CONTROLS = {60:('short',short),120:('tall',stock)}


def sources():
    pins = {}
    for study in (short,old):
        require(study.sources()==read(study.OUTPUT)['sources'],'Changed mass source')
    for path in (REGION,DEMAND,short.OUTPUT,stock.OUTPUT,old.OUTPUT,old.PAIR,offset.SHIFT,
                 'project/posture-path.json','project/system-inputs.json','project/nine-stock-scope.json',
                 'scripts/nine_region_mass.py','scripts/nine_short_stock.py',
                 'scripts/nine_stock_motion.py','scripts/nine_offset_motion.py',
                 'scripts/nine_lower_shift.py','scripts/nine_enclosure_mass.py'):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    return pins


def geometry(data):
    dims,offsets,origin,step = (data[k] for k in ('dims','offsets','originMm','stepMm'))
    cells = data['cells']
    require(step>0 and dims[0]%2==0 and origin[0]==0 and offsets[0]==-dims[0]//2 and
            len(cells)==len(set(map(tuple,cells)))>0,'Invalid cell field')
    for x,y,z in cells:
        require(all(type(i) is int and 0<=i<n for i,n in zip((x,y,z),(dims[0]//2,*dims[1:]))),
                'Outside left half')
    # Each left cell has a reflected partner at the same y,z. The two
    # sagittal coordinates each add step^2/12 within a uniform cube.
    centre = []
    spread = step**2/6
    for i in (1,2):
        values = [origin[i]+step*(c[i]+offsets[i]+.5) for c in cells]
        mean = fsum(values)/len(cells)
        centre.append(mean)
        spread += fsum((v-mean)**2 for v in values)/len(cells)
    return dict(cellsPerSide=len(cells),perSideL=len(cells)*step**3/1e6,
                centreMm=centre,spreadM2=spread/1e6)


def inputs():
    data,field = read(REGION),read(old.PAIR)
    require(all(data[k]==field[k] for k in ('dims','offsets','originMm','stepMm')),'Different grid')
    require(data['gridPoses']==7912 and data['neighbors']==6 and data['unknown'] is True,
            'Changed margin convention')
    require(all(sha256((ROOT/k).read_bytes()).hexdigest()==v for k,v in data['sources'].items()),
            'Changed geometry input')
    region = geometry(data)
    prices = read(old.OUTPUT)['prices']
    matches = []
    for price in prices:
        if price['pairKg'] is None:
            continue
        req, = [r for r in read(DEMAND)['comparisons']
                if r['carriedM']==10 and r['basis']==price['name']]
        matches.append(dict(basis=req['basis'],addedKg=price['pairKg'],cellsPerSide=req['cellsPerSide'],
                            perSideL=req['perSideL'],within=req['cellsPerSide']<=len(data['cells'])))
    require([(m['addedKg'],m['cellsPerSide']) for m in matches]==[(.93,338),(1.47,265)],
            'Changed labels or demand')
    return region,matches,[m['addedKg'] for m in matches if m['within']]


def snapshot(kg,dt):
    name,source = CONTROLS[kg]
    r, = [v for v in read(source.OUTPUT)['rows'] if v['dt']==dt]
    body = r['body']
    require(r['summary']['endS']==24 and r['summary']['stop'] is None and r['availableEachM']==5,
            'Lost frozen control')
    model, = [c['model'] for c in read('project/posture-path.json')['cases']
              if c['profile']==name and c['kg']==kg]
    pre = old.prior.projected(model['lower'],model['flat'])
    paid = r['reading']['paidMm']/1000
    rate = read('project/system-inputs.json')['line']['gramsPerMetre']/1000
    bounds = read('project/nine-stock-scope.json')['coveredActiveLowerM']
    require(rate==.082 and bounds<=2*r['paidRangeM'][0]<=2*paid<=2*r['paidRangeM'][1]<=10,
            'Recheck peak inventory assumption')
    return dict(kg=kg,shape=name,dt=dt,paidEachM=paid,rawHash=r['rawHash'],preMm=pre,
                activeKg=2*paid*rate,storedKg=(10-2*paid)*rate,lowerKg=body['lowerKg']),body


def properties(base,p,region,added):
    cfg,m,tips = base
    cfg = deepcopy(cfg)
    body,gear,geom = (cfg[k] for k in ('body','equipment','geometry'))
    M,stored = p['lowerKg'],p['storedKg']
    require(added>=0 and stored>=0 and abs(m.kg+m.gearKg-m.upperMass-M)<1e-9,'Mass mismatch')
    old_c = np.array(old.prior.projected(m.lower,m.flat))/1000
    pre = np.array(p['preMm'])/1000
    centre = np.array(region['centreMm'])/1000
    delta = (stored+added)*centre-stored*pre
    new_c = (M*old_c+delta)/(M+added)
    shift = 1000*(new_c-old_c)
    # Transfer pitch moments about the fixed hinge, then recenter once.
    spread = (stored+added)*region['spreadM2']
    initial = M*body['lower_radius_gyration_m'][0]**2
    pitch = (initial+M*(old_c@old_c)+(stored+added)*(centre@centre)+spread
             -stored*(pre@pre)-(M+added)*(new_c@new_c))
    d = offset.local(dict(shiftMm=shift),m.flat)
    def move(v):
        return tuple(map(float,np.array(v)-d[-len(v):]))
    updated = replace(m,gearKg=m.gearKg+added,lower=move(m.lower),eye=move(m.eye),
                      tips=tuple(map(move,m.tips)))
    body['lower_com_to_joint_local_m'] = [0.,*updated.lower]
    body['lower_radius_gyration_m'][0] = sqrt(pitch/(M+added))
    gear.update(mass_kg=updated.gearKg,lower_fraction=(m.gearKg*gear['lower_fraction']+added)/updated.gearKg)
    for key in ('left_eye_lower_local_m','right_eye_lower_local_m'):
        geom[key] = list(move(geom[key]))
    moved = tuple(map(move,tips))
    for a,b in zip([m.eye,*m.tips,*tips],[updated.eye,*updated.tips,*moved],strict=True):
        np.testing.assert_allclose(np.array(a[-2:])-m.lower,np.array(b[-2:])-updated.lower,atol=1e-12,rtol=0)
    np.testing.assert_allclose(old.prior.projected(updated.lower,m.flat),1000*new_c,atol=1e-9,rtol=0)
    values = dict(p,addedKg=added,gearKg=updated.gearKg,totalKg=m.kg+updated.gearKg,
                  lowerKg=M+added,lowerMm=(1000*new_c).tolist(),shiftMm=shift.tolist(),
                  heightKgM=float(delta[0]),depthKgM=float(delta[1]),
                  pitchKgM2=float(pitch),spreadKgM2=spread)
    return (cfg,updated,moved),values


def shifted(case,kg,dt,added):
    """Tall calls, like stock.lighter, require the caller's tall profile."""
    region,_,eligible = inputs()
    require(case=='revised' and added in eligible,'Unmatched volume')
    p,_ = snapshot(kg,dt)
    setup = CONTROLS[kg][1].lighter(case)
    require(setup[1].kg==kg,'Wrong profile')
    return properties(setup,p,region,added)[0]


def trial(kg,prepared):
    with patch.multiple(stock.model,KG=kg,model=lambda case:prepared):
        return dict(stock.model.row('revised'),kg=kg)


def run(job):
    kg,region,eligible = job
    source = CONTROLS[kg][1]
    rows = []
    with stock.static.profile(kg) if kg==120 else nullcontext():
        base = source.lighter('revised')
        reference = read(source.OUTPUT)['static']
        require(json.loads(json.dumps(trial(kg,base)))==reference,'Lost 10 m static reference')
        for dt in offset.STEPS:
            p,b = snapshot(kg,dt)
            np.testing.assert_allclose([0.,*base[1].lower],b['lowerCentre'],atol=1e-12,rtol=0)
            np.testing.assert_allclose(b['lowerKg']*np.square(base[0]['body']['lower_radius_gyration_m']),
                                       b['lowerInertia'],atol=1e-10,rtol=0)
            if kg==120:
                previous,_ = offset.example(dt)
                require(abs(p['storedKg']-previous['storedKg'])<1e-10,'Lost tall snapshot')
            for added in eligible:
                setup,v = properties(base,p,region,added)
                result = trial(kg,setup)
                edge = -1000*base[1].sole[0][1]
                expected = edge+((reference['heelMm']-edge)*b['totalKg']+1000*v['depthKgM'])/v['totalKg']
                require(abs(expected-result['heelMm'])<1e-8 and abs(result['lowerKg']-v['lowerKg'])<1e-9
                        and result['upperKg']==reference['upperKg'],'Lost static controls')
                rows.append(dict(v,heelMm=result['heelMm'],static=result))
    return rows


def report():
    pins = sources()
    region,matches,eligible = inputs()
    with ProcessPoolExecutor(max_workers=2) as pool:
        groups = list(pool.map(run,[(kg,region,eligible) for kg in CONTROLS]))
    require(pins==sources(),'Changed inputs')
    controls = [read(src.OUTPUT)['static'] for _,src in CONTROLS.values()]
    return dict(sources=pins,region=region,matches=matches,eligible=eligible,selected=None,
                controls=controls,rows=sum(groups,[]),actualPacking=None,physicalFit=None,
                installedKg=None,loadedMotion=None,
                scope='Static only. Uniform stored and empty-pair mass over all mirrored cells. '
                      'Frozen 22 s allocation from each 10 m control. Only pitch inertia is updated.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
