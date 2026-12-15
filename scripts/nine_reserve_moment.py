"""Relocate a virtual reserve within the existing lower first moment at flat stance."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from math import cos, isfinite, sin
from pathlib import Path
import subprocess

import numpy as np

from scripts import frame_fit, nine_stock as stock, nine_volume as volume

ROOT, read, require, fit = stock.ROOT, stock.read, stock.require, stock.fit
OUTPUT = 'project/nine-reserve-moment.json'
PAIR = 'project/nine-reserve.json'


def sources():
    pins = stock.sources()
    require(pins == read(stock.OUTPUT)['sources'] and
            volume.sources() == read(volume.OUTPUT)['sources'], 'Changed inventory')
    for k in (*volume.sources(), volume.OUTPUT, stock.OUTPUT, PAIR,
              'scripts/nine_reserve_moment.py', 'scripts/sole_mesh.js', 'scripts/foot_response.py',
              'scripts/frame_fit.py', 'desk/rig-model.js', 'project/rig-profiles.json',
              'project/nine-row-frame.json', 'project/nine-row-heavy.json', 'project/nine-tall.json'):
        digest = sha256((ROOT/k).read_bytes()).hexdigest()
        require(pins.setdefault(k,digest) == digest, 'Changed reference '+k)
    return pins


def change(frame,kg,z_m):
    require(isfinite(kg) and isfinite(z_m) and 0 <= kg <= 4.1, 'Invalid transfer')
    return replace(frame,frame_moment=frame.frame_moment+kg*(z_m-frame.leg))


def origins():
    # Use the same drawing origin as sole_mesh.js, not the two thigh roots.
    js = """
    const m=require('./desk/rig-model'),p=require('./project/rig-profiles.json').profiles;
    console.log(JSON.stringify(Object.fromEntries(p.map(r=>
      [r.id,m.mul(m.shape(r,m.standing()).spine.o,r.stature/640)]))));
    """
    return json.loads(subprocess.check_output(['node','-e',js],cwd=ROOT))


def report():
    pins = sources()
    data, boxes = read(volume.OUTPUT), read(PAIR)
    line = read(stock.OUTPUT)
    base = line['rows'][0]
    require(data['rows'][0]['carriedM'] == base['stockM'] == 50 and
            data['rows'][0]['maxReserveL'] == boxes['reserveL'], 'Different scenario')
    length = boxes['reserveL']/volume.cylinder(data['diameterMm'],1)
    reserve = length*line['kgPerM']
    origin = origins()
    stance = fit.rows.stance
    source,_ = stance.templates()
    layout = fit.rows.geometry('LBD',10)
    rows = []
    for pack,study in zip(fit.PACKS,(stance.depth.pack,stance.load),strict=True):
        group = fit.rows.moved(source[pack],fit.rows.shift(layout,pack))
        labels = [(r['kg'],r['shape']) for r in read(study.OUTPUT)['rows']
                  if r['pairKg']==stance.depth.PAIR]
        rotations = {k:frame_fit.registration(k)[0] for k in (60,90,120)}
        for d in boxes['rows']:
            shape, h, plane = d['shape'], d['statureMm'], d['planeMm']
            require(plane == read('project/nine-boxes.json')['planesMm'][shape]+10,'Changed plane')
            arm = np.mean(d['centresMm'],axis=0)-origin[shape]
            np.testing.assert_allclose(arm,np.array([0,5,-8])*h/640,atol=1e-10)
            for kg in (60,90,120):
                cases = []
                for f,(k,s) in zip(group,labels,strict=True):
                    # Rotate the drawing vector into the lower segment and project at flat.
                    _,y,z = rotations[k] @ arm
                    z_mm = float(y*sin(f.angle)+z*cos(f.angle))
                    require(abs(z_mm-arm[2])<1e-9 and f.gear==base['gearKg'][pack],'Changed frame')
                    moved = change(f,reserve,z_mm/1000)
                    cases.append(dict(frameKg=k,frameShape=s,oldMm=1000*f.leg,
                                      deltaKgM=moved.frame_moment-f.frame_moment,
                                      beforeMm=f.margin(kg,h,plane),afterMm=moved.margin(kg,h,plane)))
                rows.append(dict(shape=shape,kg=kg,pack=pack,statureMm=h,planeMm=plane,
                                 gearKg=base['gearKg'][pack],zMm=float(arm[2]),frames=cases))
    require(pins == sources(),'Inputs changed during run')
    return dict(sources=pins,reserveKg=reserve,residualKg=base['lineKg']-reserve,
                rows=rows,physicalFit=None,loadedMotion=None,
                scope='Unloaded static control only. frameKg identifies the reference wearer. '
                      'The maximum reserve from the short runs is held fixed across drawings.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    result = parser.parse_args().output
    data = report()
    with result.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
