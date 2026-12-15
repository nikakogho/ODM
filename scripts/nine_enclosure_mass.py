"""Static mass sensitivities for the smaller common pair, retaining its volume failure."""
import argparse
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_offset_motion as offset, nine_lower_shift as prior

stock = offset.stock
ROOT, read, require = stock.ROOT,stock.read,stock.require
OUTPUT = 'project/nine-enclosure-mass.json'
PAIR = 'project/nine-band-pair.json'
PRICES = 'project/nine-split-budget.json'
RANGE = 'project/nine-range-motion.json'


def sources():
    pin = stock.sources()
    require(pin==read(stock.OUTPUT)['sources'],'Different baseline')
    for k in (PAIR,PRICES,RANGE,prior.OUTPUT,offset.SHIFT,offset.OUTPUT,stock.OUTPUT,
              'scripts/nine_enclosure_mass.py','scripts/nine_lower_shift.py','scripts/nine_offset_motion.py'):
        v = sha256((ROOT/k).read_bytes()).hexdigest()
        require(pin.setdefault(k,v)==v,'Changed input '+k)
    return pin


def properties(base,p,pre,boxes,added):
    cfg,m,tips = base
    cfg = deepcopy(cfg)
    left,right = boxes
    require(left['centerMm'][0]==-right['centerMm'][0] and left['centerMm'][1:]==right['centerMm'][1:]
            and left['halfMm']==right['halfMm'] and added>=0,'Invalid mass or geometry')
    M = p['lowerKg']
    stored = p['storedKg']
    B = np.array(prior.projected(m.lower,m.flat))/1000
    P = np.array(pre)/1000
    C = np.array(left['centerMm'][1:])/1000
    half = np.array(left['halfMm'][1:])/1000
    delta = (stored+added)*C-stored*P
    shift = (delta-added*B)/(M+added)
    d = offset.local(dict(shiftMm=1000*shift),m.flat)
    body,gear,geom = (cfg[k] for k in ('body','equipment','geometry'))
    I = M*body['lower_radius_gyration_m'][0]**2
    spread = (stored+added)*float(half@half)/3
    pitch = I+(stored+added)*((C-B)@(C-B))-stored*((P-B)@(P-B))-(M+added)*(shift@shift)+spread
    def move(v):
        return tuple(map(float,np.array(v)-d[-len(v):]))
    new = replace(m,gearKg=m.gearKg+added,lower=move(m.lower),eye=move(m.eye),
                  tips=tuple(map(move,m.tips)))
    body['lower_com_to_joint_local_m'] = [0.,*new.lower]
    body['lower_radius_gyration_m'][0] = sqrt(pitch/(M+added))
    gear.update(mass_kg=new.gearKg,lower_fraction=(m.gearKg*gear['lower_fraction']+added)/new.gearKg)
    for k in ('left_eye_lower_local_m','right_eye_lower_local_m'):
        geom[k] = list(move(geom[k]))
    np.testing.assert_allclose(prior.projected(new.lower,m.flat),1000*(B+shift),atol=1e-10,rtol=0)
    values = dict(addedKg=added,storedKg=stored,gearKg=new.gearKg,totalKg=120+new.gearKg,
                  lowerKg=M+added,lowerMm=(1000*(B+shift)).tolist(),heightKgM=float(delta[0]),
                  depthKgM=float(delta[1]),pitchKgM2=float(pitch),spreadKgM2=spread)
    return (cfg,new,tuple(map(move,tips))),values


def trial(prepared):
    with patch.object(stock.model,'model',lambda case:prepared):
        return dict(stock.model.row('revised'),kg=120)


def comparisons():
    results = []
    for length,name in ((10,stock.OUTPUT),(32,RANGE),(50,stock.OUTPUT)):
        data = read(name)
        if length==50:
            ref, = [r for r in read(stock.static.OUTPUT)['rows'] if r['kg']==120 and r['case']=='revised']
        else:
            ref = data['static']
        for r in data['control' if length==50 else 'rows']:
            b = r['body']
            model, = [v['model'] for v in read('project/posture-path.json')['cases']
                      if (v['profile'],v['kg'])==('tall',120)]
            centre = prior.projected(b['lowerCentre'],model['flat'])
            results.append(dict(carriedM=length,dt=r['dt'],gearKg=r['gearKg'],lowerMm=centre,
                                lowerKg=b['lowerKg'],pitchKgM2=b['lowerInertia'][0],
                                depthKgM=centre[1]*b['lowerKg']/1000,heelMm=ref['heelMm'],
                                staticStop=ref['stop'],motionStop=r['summary']['stop'],
                                endS=r['summary']['endS'],rawHash=r['rawHash']))
    return results


def report():
    pin = sources()
    boxes = read(PAIR)['pair']['boxes']
    old = read(offset.SHIFT)
    prices = [r for r in read(PRICES)['rows'] if r['carriedM']==10]
    additions = [0.]+[r['pairKg'] for r in prices if r['pairKg'] is not None]
    require(additions==[0.,.93,1.47] and len(prices)==3,'Changed mass comparison')
    reference = read(stock.OUTPUT)['static']
    rows = []
    with stock.static.profile(120):
        base = stock.lighter('revised')
        require(json.loads(json.dumps(trial(base)))==reference,'Lost original static control')
        for dt in offset.STEPS:
            p,_ = offset.example(dt)
            prepared,check = properties(base,p,old['preMm'],old['boxes'],0.)
            earlier, = [r for r in read(offset.OUTPUT)['rows'] if r['dt']==dt]
            np.testing.assert_allclose(check['pitchKgM2'],p['finalPitchKgM2'],rtol=0,atol=1e-10)
            require(abs(trial(prepared)['heelMm']-earlier['static']['heelMm'])<1e-8,
                    'Lost earlier transfer')
            for added in additions:
                setup,v = properties(base,p,old['preMm'],boxes,added)
                ref = trial(setup)
                require(abs(ref['lowerKg']-v['lowerKg'])<1e-9 and ref['upperKg']==reference['upperKg'],
                        'Incorrect mass allocation')
                edge = -1000*base[1].sole[0][1]
                expected = edge+((reference['heelMm']-edge)*p['totalKg']+1000*v['depthKgM'])/v['totalKg']
                require(abs(expected-ref['heelMm'])<1e-8,'Changed first moment')
                rows.append(dict(dt=dt,**v,heelMm=ref['heelMm'],static=ref))
    require(pin==sources(),'Changed sources')
    return dict(sources=pin,boxes=boxes,prices=prices,rows=rows,controls=comparisons(),
                physicalFit=None,loadedMotion=None,installedKg=None,
                scope='Static sensitivity only. The smaller pair fails the packing comparison. '
                      'Freeze the stored portion at the original 10 m reading. No mass credit.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
