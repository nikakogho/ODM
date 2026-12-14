"""Compare mass placement with necessary static depth and the two recorded motion replays."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import cargo_pitch as pitch, cargo_replay as replay, cargo_space as space

layout = replay.study
OUTPUT = 'project/cargo-results.json'


def sources():
    return {**pitch.hashes(),**space.hashes(),**replay.sources(),
            **{k:sha256((layout.ROOT/k).read_bytes()).hexdigest()
               for k in [replay.OUTPUT,space.OUTPUT,'scripts/cargo_results.py']}}


def properties(items,j):
    # Second moments for the boxes only, each uniform about its own centre.
    weight = np.array([v['kg'][j] for v in items])
    centres = np.array([v['centre'] for v in items])
    dims = np.array([v['mm'] for v in items])
    mean = np.average(centres,axis=0,weights=weight)
    offset = centres-mean
    cov = (offset.T*weight)@offset+np.diag(weight@(dims**2)/12)
    tensor = layout.model.inertia(cov/1e6)
    layout.model.validate_tensor(tensor)
    missing = round(24-float(weight.sum()),8)
    return dict(placedKg=round(24-missing,8),missingUpperKg=missing,centreMm=mean.tolist(),
                inertiaKgM2=tensor.tolist(),bestMm=float((weight@centres[:,2]+missing*350)/24))


def witness():
    example = layout.read(replay.OUTPUT)['results']['selection-split']['sample']['first']
    row = next(v for v in example if {name for i,name in v['hits']} >= {'L hand','R hand'})
    _,raw = layout.trials.frame_trials.frames()
    pose, = [q for c,i,q in raw if (c,i)==(row['clip'],row['frame'])]
    return dict(**row,pose=pose)


def combine(limits,example):
    results = layout.read(replay.OUTPUT)
    grid = layout.read(space.OUTPUT)
    if results['sources']!=replay.sources() or grid['sources']!=space.hashes():
        raise ValueError('Changed input')
    layouts = replay.inputs()
    if layouts['sampled-split']!=layouts['sampled-rear']:
        raise ValueError('Distinct sampled layouts require separate assessment')
    keys = ['selection-rear','selection-split','sampled-split']
    out = []
    for key in keys:
        info = results['results'][key]
        props = [properties(layouts[key],j) for j in (0,1)]
        for item in props:
            item['excluded'] = sum(item['bestMm']<v['minDepthMm'] for v in limits)
        out.append(dict(key=key,properties=props,
                        frames=sum(info[k]['drawings'] for k in ('sample','held')),
                        overlaps=sum(info[k]['overlap'] for k in ('sample','held')),
                        perShape=[a+b for a,b in zip(info['sample']['perShape'],info['held']['perShape'],strict=True)]))
    return dict(sources=sources(),limits=limits,layouts=out,relaxed=grid['best'],example=example,
                lowerKg=16,harnessLineKg=2.6,unspecifiedLowerKg=13.4,installedKg=None,installedUsd=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    before = sources()
    result = combine(pitch.limits(),witness())
    if result['sources']!=before:
        raise ValueError('Changed input')
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
