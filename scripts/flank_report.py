"""Compare relaxed side regions and independent size sensitivity cases."""
import argparse
from hashlib import sha256
import json
from math import fsum
from pathlib import Path

from scripts import flank_bounds as bounds, flank_pitch as pitch, lateral_report as earlier

maps = bounds.maps
OUTPUT = 'project/flank-report.json'
RUNS = dict(regular=(210,(28,56),True,1.),wide=(310,(28,56),True,1.),
            coarse=(310,(28,),True,1.),fine=(310,(56,),True,1.),hollow=(310,(28,56),False,1.),
            five=(310,(28,56),True,.95),ten=(310,(28,56),True,.90))


def hashes():
    return {**earlier.hashes(),**maps.hashes(),**{k:sha256((maps.ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/flank_bounds.py','scripts/flank_pitch.py','scripts/flank_report.py',earlier.OUTPUT)}}


def limits(box,steps=160):
    p, = [p for p in pitch.m.profiles() if p['id']=='short']
    return [pitch.necessary(ref,p,origin,box,steps) for ref in pitch.pb.references() for origin in ('hip','waist')]


def mixed(base,variant,ids):
    # Swap only the specified rows and their point penalties. The
    # inventory never changes weight, including both identical rows.
    rows = [v if i in ids else u for i,(u,v) in enumerate(zip(base['groups'],variant['groups'],strict=True))]
    if [r['kg'] for r in rows]!=[r['kg'] for r in base['groups']]:
        raise ValueError('Weight changed')
    kg = base['kg']
    coords = {k:[fsum(t['kg']*t[k][j] for t in rows)/kg for j in (0,1)] for k in ('y','z')}
    for a,b in zip(base['conflicts'],variant['conflicts'],strict=True):
        if a['point']!=b['point']:
            raise ValueError('Different exclusions')
        terms = [v if u['group'] in ids else u for u,v in zip(a['rows'],b['rows'],strict=True)]
        coords['z'][1] -= bounds.charge(terms)/kg
    return dict(kg=kg,**coords)


def sensitivity(runs):
    p, = [p for p in pitch.m.profiles() if p['id']=='short']
    ref = pitch.pb.references()[0]
    rows = []
    for label in ('five','ten'):
        for ids in ([0],[1],[2],[3],[4],[5,6],[7],[8],[9]):
            case = mixed(runs['wide'],runs[label],ids)
            results = [pitch.necessary(ref,p,k,case) for k in ('hip','waist')]
            rows.append(dict(scale=runs[label]['scale'],groups=ids,box=case,limits=results))
    return rows


def report(folder):
    before = hashes()
    runs = {}
    for key,(half,meshes,solid,scale) in RUNS.items():
        kinds = ['motion','selection']+(['interior'] if solid else [])
        grid,info = maps.load(folder,'short',meshes,kinds)
        box = bounds.envelope(grid,half,scale)
        checks = limits(box)
        runs[key] = dict(**box,meshes=list(meshes),solid=solid,limits=checks,
                         excluded=sum(r['shortfallMm']>0 for r in checks))
        print(key,box['z'][1],runs[key]['excluded'],flush=True)
    rows = sensitivity(runs)
    if before!=hashes():
        raise ValueError('Inputs changed')
    return dict(sources=before,maps=info['maps'],profile=info['profile'],motion=info['motion'],
                selection=info['selection'],stepMm=1,lowerIntervals=160,jointIntervals=2560,
                cases=runs,sensitivity=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output required')
    data = report(args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,indent=2,allow_nan=False),file=stream)
