"""Compare inert storage occupancy with the reconstructed rigid lower segments."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

import numpy as np

from scripts import frame_fit, nine_tall_gap as tall, nine_profile_link as link
from scripts import nine_reserve_moment as moment, nine_place as place

ROOT, read, require = tall.ROOT, tall.read, tall.require
frame, gap, study = tall.frame, tall.gap, tall.study
RADIUS = frame.levels.LIMIT
OUTPUT = 'project/nine-frame-store.json'


def sources():
    pins = {}
    for name in (link.OUTPUT,moment.OUTPUT,place.OUTPUT):
        for path,value in read(name)['sources'].items():
            require(pins.setdefault(path,value)==value,'Conflicting inputs '+path)
    for name in (link.OUTPUT,moment.OUTPUT,place.OUTPUT,place.prior.OUTPUT,
                 'scripts/nine_frame_store.py','scripts/nine_tall_gap.py',
                 'scripts/nine_reserve_moment.py','scripts/nine_profile_link.py','scripts/nine_place.py'):
        value = sha256((ROOT/name).read_bytes()).hexdigest()
        require(pins.setdefault(name,value)==value,'Changed source '+name)
    for name,value in pins.items():
        require(sha256((ROOT/name).read_bytes()).hexdigest()==value,'Changed file '+name)
    return pins


def rebuild(shape,kg,plane,roots):
    # Capture the original rigid segments at transfer, excluding the separately
    # projected tip positions used by the older visual comparison.
    route = study.cases.spans
    original,records = route.geometry,[]
    def capture(case,*args):
        path,info = original(case,*args)
        trial = path['trial']['segments']
        fixed = np.array([v for j in range(2) for v in (
            *trial[5*j:5*j+3],*path['low'][3*j:3*j+3],*path['high'][2*j:2*j+2])])
        require((case[0],case[1].kg,case[4])==(shape,kg,plane) and fixed.shape==(16,2,3)
                and frame.d.centroid(fixed,case[3])[0]==info['lengthMm'],'Wrong frame')
        records.append((fixed,case[3]))
        return path,info
    with patch.object(route,'geometry',capture):
        _,base,_,_ = study.transfer(kg,shape)
    (fixed,rotation), = records
    np.testing.assert_allclose(rotation,frame_fit.registration(kg)[0],rtol=0,atol=1e-11)
    np.testing.assert_allclose(rotation@rotation.T,np.eye(3),rtol=0,atol=1e-11)
    for points in roots[shape]:
        np.testing.assert_allclose(fixed[[0,8],0],points,rtol=0,atol=1e-8)
    # Recover all five archived lower-frame to upper-equipment distances.
    parts = gap.layout(fixed@rotation.T,'LDB',0,plane)
    ref, = [r for r in read(frame.levels.OUTPUT)['rows'] if (r['kg'],r['shape'])==(kg,shape)]
    errors = []
    for old in ref['checks']:
        q = base.balance(old['level']/100,span=.08)
        actual = gap.closest(parts,q['lower']-q['upper'])
        errors.append(abs(old['minBoxMm']-actual['minBoxMm']))
        require(actual['withinRadius']==old['withinRadius'],'Different static envelope')
    require(len(errors)==5 and max(errors)<1e-8,'Different registration')
    return fixed,rotation,max(errors)


def convert(boxes,origin,scale):
    result = []
    for b in boxes:
        axes = np.array(b['axes'])
        # Only signed permutations preserve an axis-aligned box.
        require(axes.shape==(3,3) and np.isin(axes,[-1,0,1]).all()
                and np.array_equal(axes.T@axes,np.eye(3)),'Oblique or invalid storage box')
        centre = np.array(b['center'])*scale-origin
        size = 2*scale*np.array(b['half'])@abs(axes)
        require(np.all(size>0) and np.isfinite(size).all() and np.isfinite(centre).all(),
                'Invalid storage dimensions')
        result.append(dict(centreMm=centre.tolist(),sizeMm=size.tolist()))
    return result


def compare(fixed,boxes):
    distances = [(*frame.levels.box_distance(a,z,np.array(b['centreMm']),np.array(b['sizeMm'])),i,j)
                 for i,(a,z) in enumerate(fixed) for j,b in enumerate(boxes)]
    gap_mm,t,i,j = min(distances)
    return dict(boxes=boxes,minMm=gap_mm,spaceMm=gap_mm-RADIUS,span=i,box=j,fraction=t,
                hits=sum(d<=RADIUS for d,*_ in distances),pairs=len(distances))


def recordings(profile,kg):
    shape = profile['shape']
    series = link.SERIES[shape,kg]
    archive = read(f'project/nine-{series}-gap.json')
    runs = []
    for run in profile['runs']:
        if run['kg']!=kg:
            continue
        ref, = [r for r in archive['rows'] if r['rawHash']==run['recording']]
        require((ref['planeMm'],ref['dt'],ref['endS'])==
                (profile['planeMm'],run['stepMs']/1000,run['endS']) and ref['case']=='revised'
                and not run['diagnostic'],'Different motion reference')
        runs.append({k:ref[k] for k in ('dt','rangeRad','rawHash','stop','endS','stage')})
    require(sorted(r['dt'] for r in runs)==[.00025,.0005],'Incomplete motion reference')
    return runs


def report():
    pin = sources()
    profiles = {p['shape']:p for p in read(link.OUTPUT)['profiles']}
    origins = moment.origins()
    roots = json.loads(subprocess.check_output(['node','-e',frame.d.c.ROOTS],cwd=ROOT))
    placements = read(place.OUTPUT)['rows']
    prior = read(place.prior.OUTPUT)
    frames = []
    for shape,kg in link.SERIES:
        p = profiles[shape]
        h,plane = p['statureMm'],p['planeMm']
        origin = np.array(origins[shape])
        np.testing.assert_allclose(origin,np.array([0.,57.,0.])*h/640,rtol=0,atol=1e-10)
        fixed,rotation,error = rebuild(shape,kg,plane,roots)
        controls, = [b for b in prior['rows'] if b['shape']==shape]
        rows = []
        for variant in place.VARIANTS:
            ref, = [r for r in placements if r['shape']==shape and r['variant']==variant]
            require(ref['planeMm']==plane,'Mismatched rear plane')
            boxes = convert(ref['boxes'],origin,h/640)
            centres = np.array([b['centreMm'] for b in boxes])+origin
            np.testing.assert_allclose(centres,ref['centresMm'],rtol=0,atol=1e-9)
            if variant=='sides':
                np.testing.assert_allclose(centres,controls['centresMm'],rtol=0,atol=1e-9)
                np.testing.assert_allclose([b['sizeMm'] for b in boxes],prior['sideMm'],rtol=0,atol=1e-9)
            volume = sum(np.prod(b['sizeMm']) for b in boxes)*1e-6
            require(abs(volume-prior['reserveL'])<1e-9,'Changed volume')
            rows.append(dict(variant=variant,**compare(fixed,boxes)))
        frames.append(dict(shape=shape,kg=kg,statureMm=h,planeMm=plane,originMm=origin.tolist(),
                           segmentsMm=fixed.tolist(),rotation=rotation.tolist(),controlErrorMm=error,
                           runs=recordings(p,kg),placements=rows))
    require(len(frames)==4 and pin==sources(),'Changed comparison')
    return dict(sources=pin,frames=frames,radiusMm=RADIUS,reserveL=prior['reserveL'],
                physicalFit=None,loadedClearance=None,loadedMotion=None,installation=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
