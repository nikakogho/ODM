"""Vary upper centre-of-mass distance independently of wearer mass in the virtual hold."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

from scripts import lower_hold as prior

run,READ,require = prior.run,prior.READ,prior.require
OUTPUT = 'project/torso-hold.json'
PROFILES = 'project/rig-profiles.json'
KEY = 'joint_to_upper_com_local_m'
LEVELS = ('shorter','middle','longer')


def sources():
    baseline = READ(prior.OUTPUT)
    require(baseline['passed'] and baseline['sources']==prior.sources(),'Changed baseline')
    return {**baseline['sources'],**{k:sha256((run.ROOT/k).read_bytes()).hexdigest()
            for k in [prior.OUTPUT,PROFILES,'scripts/torso_hold.py']}}


def variants():
    profiles = READ(PROFILES)['profiles']
    middle, = [p for p in profiles if p['id']=='middle']
    by_height = sorted(profiles,key=lambda p:p['shoulderHeight'])
    ref = middle['shoulderHeight']
    require(len(profiles)==13 and 0<by_height[0]['shoulderHeight']<ref<by_height[-1]['shoulderHeight'],
            'Changed drawing range')
    return {k:dict(profile=p['id'],heightMm=p['shoulderHeight'],ratio=p['shoulderHeight']/ref)
            for k,p in zip(LEVELS,(by_height[0],middle,by_height[-1]),strict=True)}


def baseline(kg,dt):
    row, = [r for r in READ(prior.OUTPUT)['rows'] if (r['kg'],r['dt'])==(kg,dt)]
    return row


def prepare(job):
    kg,dt,level = job
    scale = variants()[level]['ratio']
    previous = baseline(kg,dt)
    original = prior.config
    capture = []
    def adjust(folder,k,t):
        cfg = original(folder,k,t)
        require(run.prior.DIGEST(cfg)==previous['inputHash'] and cfg['body'][KEY]==[0.,.28,0.],
                'Changed centre or unrelated inputs')
        cfg['body'][KEY][1] *= scale
        capture.append(cfg)
        return cfg
    with patch.object(prior,'config',adjust):
        start,row = prior.prepare((kg,dt))
    cfg, = capture
    body = start[0].i22b.i21.a5b.body
    require(list(body.joint_to_upper_com_local_m)==cfg['body'][KEY],'Changed upper lever')
    for segment in ('lower','upper'):
        mass = getattr(body,segment+'_mass_kg')
        radii = cfg['body'][segment+'_radius_gyration_m']
        require(mass==previous[segment+'MassKg'] and
                tuple(mass*r*r for r in radii)==getattr(body,segment+'_inertia_local_kg_m2'),
                'Different masses or inertias')
    if level=='middle':
        require(row==previous,'Control replay mismatch')
    return start,dict(row,level=level,distanceM=body.joint_to_upper_com_local_m[1])


def hold(job):
    return prepare(job)[1]


def report():
    identity = sources()
    jobs = list(product((60,120),prior.entry.PLAN['dt'],('shorter','longer')))
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        rows = list(pool.map(hold,jobs,timeout=600))
    require(sources()==identity,'Changed inputs')
    return dict(sources=identity,variants=variants(),rows=rows,
                passed=all(r['continuous'] for r in rows))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
