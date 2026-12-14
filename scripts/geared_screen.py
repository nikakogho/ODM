"""Catalogue and virtual load comparisons only. No substitution in the dynamics."""
import argparse
from decimal import Decimal
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from scripts import basket_limits as basket, wide_contact as wide

ROOT,READ,require = wide.ROOT,wide.READ,wide.require
cents,mg,kg = basket.drive_prices.cents,basket.mg,basket.kg
INPUT,OUTPUT = 'project/geared-inputs.json','project/geared-screen.json'
RUNS = wide.wide.cases.r.runs
LOW = wide.base.low
THRESHOLD = .001


def sources():
    require(wide.sources()==READ(wide.OUTPUT)['sources'] and basket.report()==READ(basket.OUTPUT),
            'Refresh the inventory and motion sources')
    paths = [INPUT,basket.OUTPUT,wide.OUTPUT,'scripts/geared_screen.py',wide.wide.FIXTURE]
    return {**wide.sources(),**READ(basket.OUTPUT)['sources'],
            **{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}}


def traces(folder):
    hashes,grid,_ = RUNS.inputs()
    refs = {(r['kg'],r['sign'],r['dt']):r for r in READ(wide.OUTPUT)['rows']}
    records,config = [],set()
    for task in grid:
        person,sign,dt = key = task[1][1][:3]
        ref = refs.pop(key)
        data,tr = LOW.pulse.load(folder,'shared',task,hashes,wide.wide.sources())
        raw = data['raw']
        frames,d = raw['frames'],raw['inputs']['drive']
        require(ref['passed'] and LOW.DIGEST(frames)==ref['framesHash']
                and LOW.DIGEST(raw['samples'])==ref['sensorsHash'] and raw['dt_s']==dt,
                'Changed motion')
        radius,tail = d['capstan_radius_m'],d['tail_tension_n']
        config.add((radius,tail,raw['inputs']['equipment']['mass_kg']))
        for side in ['left','right']:
            force,v = tr[side+'_n'],tr['speed_'+side]
            ticks = [f['tick'] for f in frames]
            lines = [f['lines'][side] for f in frames]
            np.testing.assert_allclose(force[ticks],[l['tension_n'] for l in lines],atol=1e-8)
            np.testing.assert_allclose(v[ticks],[radius*l['output_rad_s'] for l in lines],atol=1e-8)
            require(min(force)>tail and len(v)==ticks[-1]+1,'Check load sign and horizon')
            torque = radius*(force-tail)
            # Left endpoints of intervals with positive take-up above the reporting threshold.
            idx = v[:-1]>THRESHOLD
            active = torque[:-1][idx]
            speed = v[:-1][idx]/radius
            records.append(dict(person=person,sign=sign,dt=dt,side=side,framesHash=ref['framesHash'],
                                peakAllNm=float(max(torque)),seconds=round(int(idx.sum())*dt,6),
                                lowNm=float(min(active)),peakNm=float(max(active)),
                                travelMeanNm=float(np.average(active,weights=speed)),
                                peakRpm=float(max(speed)*30/math.pi)))
    require(not refs and len(records)==24 and len(config)==1 and RUNS.inputs()[0]==hashes,
            'Missing runs or unmatched configuration')
    (radius,tail,equipment), = config
    return dict(radiusM=radius,tailN=tail,equipmentKg=equipment,thresholdMps=THRESHOLD,
                gravity=READ(wide.wide.FIXTURE)['gravity_m_s2'],records=records)


def ideal(cfg,person,gear):
    # Most favourable larger line load for steady vertical equilibrium with
    # two lines, no other upward reaction, no losses and no acceleration.
    return round(((person+gear)*cfg['gravity']/2-cfg['tailN'])*cfg['radiusM'],6)


def compare(cfg,old,spec):
    examples = [r for r in old['stock'] if r['harness']=='EXPERT']
    groups = old['groups']
    fx = spec['fx']
    rate = Decimal(fx['usdPerEur'])/Decimal(fx['inrPerEur'])
    paid,target = cents(old['paidUsd']),cents(old['historicalUsd'])
    require([v['count'] for v in examples]==[1,2,3] and
            all(v['wornGrams']['M/L']==2110 for v in examples),'Scope changed')
    retained = sum(mg(v) for k,v in old['fixedKg'].items() if k!='motor')
    fixed = retained+mg(old['supportKg'])+mg(old['lineKg'])+mg(groups['limiter']['kg'][0])+mg(2.11)
    for i,total in enumerate(examples[0]['partialKg']):
        require(fixed+mg(groups['gear']['kg'][i])+mg(groups['brake']['kg'][i])
                +mg(old['fixedKg']['motor'])==mg(total),'Mass counted twice')
    integrated = []
    for example in spec['units']:
        pair = cents(2*Decimal(example['inr'])*rate)
        mass = kg(fixed+2*mg(example['kg']))
        dry = kg(mg(mass)-mg(old['lineKg']))
        prices = []
        for r in examples:
            extra = (cents(r['listedNewUsd'])-cents(groups['gear']['usd'])
                     -cents(groups['brake']['usd'])+pair)
            prices.append(dict(count=r['count'],newUsd=extra/100,withPaidUsd=(paid+extra)/100,
                               remainingUsd=(target-paid-extra)/100,outside=r['outside']))
        rating = example['ratedNm']
        stated = rating or example['otherNm']
        integrated.append(dict(seller=example['seller'],pairUsd=pair/100,partialKg=mass,
                               dryKg=dry,prices=prices,ratedNm=rating,otherNm=example['otherNm'],
                               hypotheticalW=round(stated*spec['ratedRPM']*math.pi/30,2),
                               ideal60Nm=ideal(cfg,60,mass),ideal120Nm=ideal(cfg,120,mass),
                               dry120Nm=ideal(cfg,120,dry),installedKg=None,completeUsd=None))
    original = groups['gear']
    separate = []
    for gear in [dict(id='PLE080',usd=original['usd']/2)]+spec['gears']:
        values = original['kg'] if gear['id']=='PLE080' else (
            [2*gear['kg']] if gear['kg'] is not None else [])
        base = fixed+mg(old['fixedKg']['motor'])+2*mg(spec['brake']['kg'])
        prices = []
        for r in examples:
            subset, = [s for s in r['cases'] if s['change']==['brake','gear']]
            prices.append([(cents(v)-2*cents(gear['usd']))/100 for v in subset['afterCellsUsd']])
        separate.append(dict(gear=gear['id'],partialKg=[kg(base+mg(m)) for m in values] or None,
                             pairUsd=2*gear['usd'],leftAfterCellExamplesUsd=prices,
                             forGearsAndGapsKg=kg(mg(old['trialKg'])-base),brakePriceUsd=None))
    return dict(integrated=integrated,separate=separate,paidUsd=paid/100,originalKg=examples[0]['partialKg'],
                keptKg=kg(fixed),compatible=None,bookedSavingsUsd=None)


def report(folder):
    identity = sources()
    cfg = traces(folder)
    study = compare(cfg,READ(basket.OUTPUT),READ(INPUT))
    require(identity==sources(),'Source changed')
    return dict(sources=identity,loads=cfg,**study)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['folder','output']:
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
