"""Combine motion witnesses with inverse pitch bounds. No hardware inference."""
import argparse
from hashlib import sha256
import json
from math import fsum
from pathlib import Path
from scripts import lateral_bounds as space, lateral_pitch as pitch

prior,ROOT = space.prior,space.ROOT
RUNS = {
    'sample':dict(between=False),
    'centred':dict(split=False),
    'separated':{},
    'wider':dict(half=310),
    'expanded':dict(half=310,depth=100),
    'coarseOnly':dict(half=310,depth=100,meshes=[28]),
    'fineOnly':dict(half=310,depth=100,meshes=[56]),
}
OUTPUT = 'project/lateral-report.json'


def hashes():
    return {**space.maps.hashes(),**prior.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/lateral_bounds.py','scripts/lateral_pitch.py','scripts/lateral_report.py')}}


def summary(e):
    groups = [v for v in e['groups'] if v['front']]
    return dict(frontGroups=[v['group'] for v in groups],frontKgMax=fsum(v['kg'] for v in groups),
                kg=e['kg'],y=e['y'],z=e['z'],forwardByGroup=[v['z'][1] for v in e['groups']])


def limits(p,box,steps=160):
    return [pitch.necessary(ref,p,k,box,steps) for ref in prior.pb.references() for k in ('hip','waist')]


def study(folder,profile):
    p, = [v for v in prior.m.profiles() if v['id']==profile]
    checks = {}
    for name,config in RUNS.items():
        if profile!='short' and name not in ('separated','expanded'):
            continue
        args = dict(between=True,meshes=[28,56],half=210,depth=140,split=True)
        args.update(config)
        grid,info = space.load(folder,args['between'],args['meshes'])
        if info['profile']!=profile or info['step']!=1:
            raise ValueError('Unexpected grid')
        box = space.envelope(grid,info['step'],args['split'],args['half'],args['depth'])
        checks[name] = dict(settings=args,**summary(box))
        if name=='expanded':
            expanded = box
    rows = limits(p,expanded)
    return dict(maps=info['maps'],checks=checks,expanded=expanded,limits=rows,
                excluded=sum(row['shortfallMm']>0 for row in rows))


def report(short,middle):
    before = hashes()
    result = {k:study(d,k) for k,d in [('short',short),('middle',middle)]}
    if before!=hashes():
        raise ValueError('Inputs changed')
    return dict(sources=before,frames=dict(selection=17,sample=662,between=7248),
                stepMm=1,lowerIntervals=160,upperIntervals=2560,profiles=result)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('short','middle','output'):
        parser.add_argument('--'+flag,type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh destination')
    result = report(args.short,args.middle)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
