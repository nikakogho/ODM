"""Project the survey-trimmed region and the volume it excludes as separate layers."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_region_view as earlier

ROOT, read, require = earlier.ROOT, earlier.read, earlier.require
TRIM = 'project/nine-region-trim.json'
OUTPUT = 'project/nine-trim-view.json'


def sources():
    pins = earlier.sources()
    require(pins==read(earlier.OUTPUT)['sources'],'Changed region projection')
    for path,digest in read(TRIM)['sources'].items():
        require(pins.setdefault(path,digest)==digest and
                sha256((ROOT/path).read_bytes()).hexdigest()==digest,'Changed trim source '+path)
    for path in (earlier.OUTPUT,TRIM,'scripts/nine_trim_view.py'):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    return pins


def partition(original,adjusted):
    grid = {key:original[key] for key in ('dims','offsets','originMm','stepMm')}
    require(all(adjusted[k]==v for k,v in grid.items()),'Different grid')
    before = set(map(tuple,original['cells']))
    kept = set(map(tuple,adjusted['cells']))
    removed = set(map(tuple,adjusted['removedCells']))
    require(len(before)==len(original['cells']) and kept and removed
            and len(kept)==len(adjusted['cells']) and len(removed)==len(adjusted['removedCells'])
            and adjusted['orphanCells']==0 and kept.isdisjoint(removed)
            and kept|removed==before,'Incomplete or overlapping partition')
    unit = grid['stepMm']**3/1e6
    require(abs(original['perSideL']-len(before)*unit)<1e-10 and
            abs(adjusted['perSideL']-len(kept)*unit)<1e-10,'Different volume')
    return dict(grid,cells=adjusted['removedCells'],perSideL=len(removed)*unit)


def frames(data):
    variants = data['variants']
    require(set(variants)=={'short','middle','tall'},'Missing drawing')
    for name in ('short','middle','tall'):
        poses = variants[name]
        require([v['id'] for v in poses]==['stand','left-turn','right-turn','hand'],'Changed poses')
        yield from poses
    require(data['reach']['id']=='adjust-hit','Different reach')
    yield data['reach']


def project(adjusted):
    removed = partition(read(earlier.REGION),adjusted)
    # Each layer needs the exposed interface when displayed alone. In the
    # combined view the two sides of that interface face in opposite directions.
    keep = earlier.project(adjusted)
    cut = earlier.project(removed)
    source = read(earlier.OUTPUT)
    for a,b,c in zip(frames(keep),frames(cut),frames(source),strict=True):
        require(a['id']==b['id']==c['id'],'Misaligned projections')
        for retained,omitted,old in zip(a['meshes'],b['meshes'],c['meshes'],strict=True):
            require(retained['name']==omitted['name']==old['name'] and
                    retained['group']==omitted['group']==old['group']=='reserve','Wrong side')
            omitted.update(name=old['name'].replace('region','removed'),color='#d57534')
        a['removed'] = b['meshes']
    return keep


def report():
    pin = sources()
    data = project(read(TRIM))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,**data)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
