"""Apply the same torso grid to unused sampled groups, keeping pose selection explicit."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import prod
from pathlib import Path

from scripts import nine_pose_holdout as sample, nine_sweep_map as grid
from scripts import nine_pose_holdout_report as holdout
from scripts.nine_sweep_map_solver import solve

ROOT, read, require = sample.ROOT, sample.read, sample.require
OUTPUT = 'project/nine-map-transfer.json'
SHAPES = ('short','middle','tall')
CLIPS = ('01_02','01_04')


def inputs():
    pin = {}
    for study in (grid,holdout):
        for k,v in study.sources().items():
            require(pin.setdefault(k,v)==v,'Conflicting source '+k)
    name = 'scripts/nine_map_transfer.py'
    pin[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    return pin


def sources():
    pin = inputs()
    for study in (grid,holdout):
        require(study.sources()==read(study.OUTPUT)['sources'],'Stale result '+study.OUTPUT)
        pin[study.OUTPUT] = sha256((ROOT/study.OUTPUT).read_bytes()).hexdigest()
    return pin


def records():
    data = sample.additional()
    require(len(data)==608 and len({(r['clip'],r['index']) for r in data})==608,'Different record selection')
    require(sorted(set(r['clip'] for r in data))==list(CLIPS),'Different recordings')
    require(len({r['group'] for r in data})==14 and not any('turn' in r['group'] for r in data),
            'Different motion groups')
    return data


def digest(items):
    return sha256(json.dumps(items,allow_nan=False,sort_keys=True).encode()).hexdigest()


def generate(folder):
    pin = grid.sources()
    data = records()
    folder.mkdir()
    for clip in CLIPS:
        batch = [r for r in data if r['clip']==clip]
        rows = grid.run([r['pose'] for r in batch])
        with (folder/(clip+'.json')).open('x',encoding='utf8',newline='\n') as out:
            json.dump(dict(rows=rows,count=len(batch),key=digest(batch),sources=pin),out,allow_nan=False)
        print(clip,len(batch),flush=True)
    require(pin==grid.sources(),'Source changed during generation')


def summary(dims,step,occupied):
    solved = solve(dims,occupied,step)
    cell = step**3/1e6
    return dict(blocked=sorted(occupied),openCells=solved['freeCells'],openL=cell*solved['freeCells'],
                connectedL=cell*solved['largestComponentCells'],largestL=solved['box']['litres'],
                box=solved['box'],cube=solved['cube'])


def report(folder):
    pin = sources()
    ref = read(grid.OUTPUT)
    dims,step = ref['dims'],ref['stepMm']
    data = records()
    original = {r['shape']:set(r['blocked']) for r in ref['rows'] if r['shape'] in SHAPES}
    origins = {r['shape']:r['originMm'] for r in ref['rows'] if r['shape'] in SHAPES}
    require(dims==[16,12,8] and set(original)==set(SHAPES),'Different grid')
    evidence = read(holdout.OUTPUT)
    require(dict(Counter(r['group'] for r in data))==evidence['groups'],'Changed grouping')
    masks = {}
    surface = set(ref['withoutContainment']['blocked'])
    for clip in CLIPS:
        part = json.loads((folder/(clip+'.json')).read_bytes())
        batch = [r for r in data if r['clip']==clip]
        require(part['key']==digest(batch) and part['count']==len(batch) and part['sources']==grid.sources(),
                'Changed recording or calculation')
        require(sorted(r['shape'] for r in part['rows'])==sorted(SHAPES),'Missing drawing')
        masks[clip] = {}
        for r in part['rows']:
            name = r['shape']
            require(origins[name]==r['originMm'],'Different chest reference')
            blocked = set().union(*(v['blocked'] for v in r['byMesh'].values()))
            require(sorted(blocked)==r['blocked'],'Different mesh union')
            for mesh,view in r['byMesh'].items():
                row, = [s for s in evidence['rows'] if s['shape']==name and s['mesh']==int(mesh)]
                seen = {e['frame'] for e in row['events'] if e['clip']==clip}
                require([i for i,v in enumerate(batch) if v['index'] in seen]==view['control'],
                        'Different nominal hit indices')
                for kind in ('body','gear','harness'):
                    surface.update(view[kind])
            masks[clip][name] = blocked
    for group in (original,*masks.values()):
        group['common'] = set().union(*group.values())
    rows = []
    for name in (*SHAPES,'common'):
        first = original[name]
        added = set().union(*(masks[clip][name] for clip in CLIPS))
        before = summary(dims,step,first)
        pooled = summary(dims,step,first|added)
        require(pooled['largestL']<=before['largestL'] and len(first|added)<=prod(dims),'Lost original hits')
        layers = {key:summary(dims,step,first|masks[key][name]) for key in CLIPS}
        rows.append(dict(shape=name,original=before,additional=summary(dims,step,added),
                         byClip=layers,pooled=pooled,newBlocked=len(added-first)))
    require(pin==sources(),'Changed reports')
    return dict(sources=pin,dims=dims,offsets=ref['offsets'],stepMm=step,totalAdditional=len(data),
                groups=dict(sorted(Counter(r['group'] for r in data).items())),
                clips=dict(Counter(r['clip'] for r in data)),rows=rows,
                surfaceOnly=summary(dims,step,surface),
                continuousClearance=None,installedVolume=None,independentPerformer=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.output is None:
        generate(args.folder)
    else:
        result = report(args.folder)
        with args.output.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,indent=2,allow_nan=False)
            f.write('\n')
