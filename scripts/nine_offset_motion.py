"""Frozen 22 s reserve distribution on the tall 10 m control, at both steps."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import partial
from hashlib import sha256
import json
from math import cos, sin, sqrt
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_stock_motion as stock, nine_range_landing as landing

ROOT, read, require = stock.ROOT,stock.read,stock.require
OUTPUT = 'project/nine-offset-motion.json'
SHIFT = 'project/nine-offset-shift.json'
GUARD = 'project/nine-offset-guard.json'
CONTROL = 'project/nine-light-landing.json'
STEPS = (.00025,.0005)
ORIGINAL = stock.lighter


def example(dt):
    p, = [r for r in read(SHIFT)['rows'] if r['sample']=='at22' and r['stepMs']==dt*1000]
    old, = [r for r in read(stock.OUTPUT)['rows'] if r['dt']==dt]
    return p,old


def local(p,flat):
    y,z = p['shiftMm']
    return np.array([0.,cos(flat)*y+sin(flat)*z,-sin(flat)*y+cos(flat)*z])/1000


def shifted(case,dt):
    cfg,m,tips = ORIGINAL(case)
    p,old = example(dt)
    require(case=='revised' and m.kg==120 and abs(m.gearKg-p['gearKg'])<1e-9,'Different mass')
    bd = cfg['body']
    lower = m.kg+m.gearKg-m.upperMass
    np.testing.assert_allclose([0.,*m.lower],old['body']['lowerCentre'],atol=1e-12,rtol=0)
    np.testing.assert_allclose(lower*np.square(bd['lower_radius_gyration_m']),
                               old['body']['lowerInertia'],atol=1e-10,rtol=0)
    d = local(p,m.flat)
    def move(v):
        return tuple(map(float,np.array(v)-d[-len(v):]))
    new = replace(m,lower=move(m.lower),eye=move(m.eye),tips=tuple(map(move,m.tips)))
    bd['lower_com_to_joint_local_m'] = [0.,*new.lower]
    bd['lower_radius_gyration_m'][0] = sqrt(p['finalPitchKgM2']/lower)
    for key in ('left_eye_lower_local_m','right_eye_lower_local_m'):
        cfg['geometry'][key] = list(move(cfg['geometry'][key]))
    updated = tuple(map(move,tips))
    for v,w in zip([m.eye,*m.tips,*tips],[new.eye,*new.tips,*updated],strict=True):
        np.testing.assert_allclose(np.array(v[-2:])-m.lower,np.array(w[-2:])-new.lower,
                                   atol=1e-12,rtol=0)
    return cfg,new,updated


def save(path,data):
    with path.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(data,fp,allow_nan=False,separators=(',',':'))
        fp.write('\n')


def generate(job):
    root,dt = job
    tag = round(1e6*dt)
    folder = root/str(tag)
    folder.mkdir()
    step_model = partial(shifted,dt=dt)
    with patch.object(stock.model,'model',step_model):
        trial = stock.static.row((120,'revised'))
    save(folder/'static.json',trial)
    if trial['stop']:
        return
    p,_ = example(dt)
    require(abs(trial['heelMm']-read(stock.OUTPUT)['static']['heelMm']-p['wholeShiftMm'][1])<1e-8,
            'Different heel change')
    run = folder/'120'
    run.mkdir()
    floor = stock.study.r.floor
    advance = floor.advance
    # As in nine_range_landing.record, but keep partial recordings on a stop.
    tick = -round(12/dt)-1
    rows = []
    def capture(ctx,m,q,v,paid,speed,step,mu):
        nonlocal tick
        out,r = advance(ctx,m,q,v,paid,speed,step,mu)
        require(step==dt,'Changed step')
        if tick>=round(12/dt):
            rows.append([tick,r['mode'],r['floor'],r['rear'],r['front'],r['wall'],
                         r['gap']*1000,r['work'],r['pull'],r['com'],v[0],paid])
        tick += 1
        return out,r
    with patch.object(stock,'lighter',step_model),patch.object(floor,'advance',capture):
        bounds = stock.simulate((run,dt,trial))
    save(run/f'floor-{tag}.json',rows)
    save(folder/'bounds.json',bounds)


def run(path):
    path.mkdir(parents=True)
    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(generate,[(path,dt) for dt in STEPS],timeout=1200))


def sources():
    pin = stock.sources()
    require(pin==read(stock.OUTPUT)['sources'],'Changed original solver')
    for k,v in read(SHIFT)['sources'].items():
        require(sha256((ROOT/k).read_bytes()).hexdigest()==v and pin.setdefault(k,v)==v,
                'Changed transfer evidence '+k)
    for k in (SHIFT,GUARD,CONTROL,stock.OUTPUT,'scripts/nine_offset_motion.py','scripts/nine_range_landing.py',
              'scripts/landing_check.py','project/posture-path.json'):
        v = sha256((ROOT/k).read_bytes()).hexdigest()
        require(pin.setdefault(k,v)==v,'Changed reference '+k)
    return pin


def observe(folder,dt):
    p,old = example(dt)
    ref = read(folder/'static.json')
    initial = read(stock.OUTPUT)['static']
    for k in ('kg','case','upper','upperKg','upperInertia','gearKg','lowerKg','order','stepMm','planeMm'):
        require(ref[k]==initial[k],'Different static reference '+k)
    require(abs(ref['heelMm']-initial['heelMm']-p['wholeShiftMm'][1])<1e-8,'Heel change')
    if ref['stop']:
        return dict(dt=dt,static=ref,frozen=p,summary=dict(stage='static',stop=ref['stop'],endS=0),
                    pause=None,landing=None)
    # Each snapshot has its own static reference. Clear both kg-keyed
    # caches before and after deriving the recorded endpoint alternatives.
    with patch.object(stock,'lighter',partial(shifted,dt=dt)),stock.analysis(ref):
        row = stock.previous.row(folder,ref,dt)
    old_body,b = old['body'],row['body']
    for k in ('upperKg','upperCentre','upperInertia','lowerKg','movingKg','totalKg','ratio','capacityAh'):
        require(b[k]==old_body[k],'Changed body '+k)
    m, = [v['model'] for v in read('project/posture-path.json')['cases']
          if (v['profile'],v['kg'])==('tall',120)]
    np.testing.assert_allclose(b['lowerCentre'],np.array(old_body['lowerCentre'])-local(p,m['flat']),
                               rtol=0,atol=1e-12)
    np.testing.assert_allclose(b['lowerInertia'],[p['finalPitchKgM2'],*old_body['lowerInertia'][1:]],
                               rtol=0,atol=1e-10)
    bounds = read(folder/'bounds.json')
    require(0<bounds[0]<=bounds[1]<=5,'Different inventory')
    raw = read(stock.cases.filename(folder/'120','revised',dt))
    trip = raw['result']['trip']
    row.update(static=ref,frozen=p,paidRangeM=bounds,availableEachM=5.,
               pause=trip['pause'] if trip else None,landing=None)
    floor = (folder/'120'/f'floor-{round(dt*1e6)}.json').read_bytes()
    row['floorHash'] = sha256(floor).hexdigest()
    if row['summary']['stage']=='complete':
        require(row['pause']['count']==round(1/dt)+1 and row['summary']['endS']==24,'Short hold')
        row['landing'] = landing.summarize(folder,row)
        require(row['floorHash']==row['landing']['floorHash'],'Changed landing samples')
    elif row['summary']['stage']=='reading':
        events = json.loads(floor)
        require(events[-1][0]==round(22/dt),'Missing stop reading')
        require(events[-1][2]==row['summary']['footN'],'Different floor reading')
    return row


def report(path):
    pins = sources()
    geometry = read(GUARD)
    require(geometry['pair']==read(SHIFT)['boxes'],'Different placement')
    tall, = [r for r in geometry['rows'] if r['shape']=='tall']
    coarse,fine = tall['rows']
    require(coarse['events']==fine['events'] and len(fine['events'])==7,
            'Recheck tall harness rejection')
    baseline = read(CONTROL)
    control = read(stock.OUTPUT)['rows']
    for old in control:
        previous, = [r for r in baseline['rows'] if r['dt']==old['dt']]
        require(previous['rawHash']==old['rawHash'] and previous['summary']==old['summary']
                and previous['pause']==old['pause'],'Inconsistent baseline')
    rows = [observe(path/str(round(dt*1e6)),dt) for dt in STEPS]
    require(pins==sources(),'Changed inputs')
    return dict(sources=pins,control=control,rows=rows,harnessCrossings=fine['events'],
                placementRejected=True,
                physicalFit=None,rangeValidated=None,peakConverged=None,
                scope='Sensitivity only. The pair crosses the tall left thigh band. '
                      'Two frozen 22-second mass snapshots for the tall 120 kg, 10 m control. '
                      'Sagittal pitch inertia only. No enclosure mass or time-varying transfer.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate',type=Path)
    parser.add_argument('--folder',type=Path)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.generate:
        run(args.generate)
    elif args.folder and args.output:
        data = report(args.folder)
        with args.output.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(data,stream,allow_nan=False,indent=2)
            stream.write('\n')
    else:
        parser.error('Choose --generate or both --folder and --output')
