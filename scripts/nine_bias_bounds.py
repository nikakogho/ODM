"""Signed lateral first-moment bounds with uncertain centres in the nine drawn boxes."""
import argparse
from hashlib import sha256
import json
from math import fsum, isclose
from pathlib import Path

from scripts import nine_region_bias as prior

ROOT,read,require = prior.ROOT,prior.read,prior.require
OUTPUT = 'project/nine-bias-bounds.json'
LAYOUT = 'project/nine-boxes.json'
SIDE = 'project/nine-lateral.json'


def sources():
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in
            (LAYOUT,SIDE,prior.OUTPUT,prior.MOTION,'scripts/nine_bias_bounds.py',
             'scripts/nine_rows.py','scripts/nine_region_bias.py')}


def bounds(boxes,indices,bias,peak=0.):
    # For independent displacements with a common cap t, each contribution
    # spans +/- mass * min(t, half width). Solve that piecewise linear bound.
    parts = [boxes[i] for i in indices]
    mass = fsum(v['kg'] for v in parts)
    target = max(0.,abs(bias)-peak)
    cap = fsum(v['kg']*v['halfMm'] for v in parts)
    zero = None
    for half in sorted({v['halfMm'] for v in parts}):
        fixed = fsum(v['kg']*v['halfMm'] for v in parts if v['halfMm']<half)
        free = fsum(v['kg'] for v in parts if v['halfMm']>=half)
        if fixed+free*half>=target:
            zero = (target-fixed)/free
            break
    return dict(indices=list(indices),maxKgMm=cap,
                intervalKgMm=[bias-peak-cap,bias+peak+cap],
                zeroMm=target/mass,withinBoxZeroMm=zero,canReverse=cap+peak>abs(bias))


def groups(boxes,bias,peak=0.):
    cases = dict(controller=[2],other=[3],electronics=[2,3],power=[4],
                 limiter=[0],drive=[5],brake=[7],pairedLimiters=[0,1],
                 pairedDrives=[5,6],pairedBrakes=[7,8],all=list(range(9)))
    return {k:bounds(boxes,v,bias,peak) for k,v in cases.items()}


def report():
    pins = sources()
    layout = read(LAYOUT)['layouts']['flat']
    side,record,motion = map(read,(SIDE,prior.OUTPUT,prior.MOTION))
    require(record==prior.report(),'Lost peak correction')
    # LBD+10 changes the vertical and depth coordinates only.
    boxes = []
    for index,(b,q) in enumerate(zip(side['boxes'],layout['items'],strict=True)):
        require(q['index']==index and b['key']==q['key'] and b['xMm']==q['centre'][0],
                'Changed box registration')
        boxes.append(dict(b,halfMm=q['mm'][0]/2))
    require([b['key'] for b in boxes]==['limiter']*2+['controller','other','power']+
            ['drive']*2+['brake']*2,'Changed order')
    bias = fsum(b['kg']*b['xMm'] for b in boxes)
    mass = fsum(b['kg'] for b in boxes)
    half = max(abs(v['xMm'])+v['halfMm'] for v in boxes)
    require(2*half==layout['widthMm'] and isclose(mass,side['boxedKg']) and
            bias==side['lateralKgMm']==record['lateralKgMm'] and bias>0,'Changed controls')
    x = boxes[3]['xMm']
    require(x==-boxes[2]['xMm'] and isclose(bias,x*(boxes[3]['kg']-boxes[2]['kg'])),
            'Changed electronics or symmetry')
    controls = dict(sagittalKgMm=0.,nominalKgMm=bias,reflectedKgMm=-bias)
    rows = []
    for run in motion['rows']:
        kg,dt,shape = run['kg'],run['dt'],run['shape']
        ref, = [v for v in side['rows'] if v['kg']==kg and v['shape']==shape]
        entry, = [v for v in record['rows'] if v['kg']==kg and v['dt']==dt]
        trial = run['trial']
        body = trial['body']
        upper = ref['unassignedUpperKg']
        gear = trial['gearKg']
        require(trial['order']=='LBD' and trial['stepMm']==10 and
                body['lowerCentre'][0]==body['upperCentre'][0]==0 and
                isclose(body['upperKg']-.45*kg,mass+upper) and
                isclose(gear,side['gearKg']-3.28+run['enclosureKg']) and
                isclose(kg+gear,body['totalKg']),'Unmatched moving model')
        peak = entry['maxCorrectionKgMm']
        remaining = entry['remainingKgMm']
        lower = dict(frame=ref['frameKg'],rollers=side['inventory']['rollersKg'],
                     harness=side['inventory']['harnessAllowanceKg'],emptyPair=run['enclosureKg'])
        require(isclose(fsum(lower.values())+.82,motion_mass:=gear-mass-upper)
                and isclose(body['lowerKg']-.55*kg,motion_mass),'Lost lower gear')
        rows.append(dict(kg=kg,dt=dt,shape=shape,gearKg=gear,peakKgMm=peak,
                         remainingKgMm=remaining,withPeak=groups(boxes,bias,peak),
                         upperKg=upper,upperZeroMm=bias/upper,upperWithPeakZeroMm=remaining/upper,
                         upperAtHalfSpanKgMm=upper*half,
                         otherAllowances={k:dict(kg=m,zeroMm=bias/m,withPeakZeroMm=remaining/m)
                                          for k,m in lower.items()}))
    require(len(rows)==4 and pins==sources(),'Changed inputs')
    return dict(sources=pins,boxes=boxes,nominalKgMm=bias,controls=controls,halfSpanMm=half,
                groups=groups(boxes,bias),rows=rows,equalizingTransferKg=bias/(2*x),
                measuredOffset=None,installedMass=None,dynamicBalance=None,
                scope='Independent box-centre offsets at fixed nominal masses. Peak correction '
                      'is an outer bound across each entire run, never a measured offset or '
                      'a simultaneous time sample. Other allowances varied one at a time.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,allow_nan=False,indent=2)
        out.write('\n')
