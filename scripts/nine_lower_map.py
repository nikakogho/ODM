"""Pelvis-fixed sampling field around the existing motion proxy for stored mass."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import subprocess

from scripts import nine_lower_match as lower, nine_box_trim as trim

ROOT,read,require = lower.ROOT,lower.read,lower.require
field = trim.prior.witness.field
transfer,grid = field.transfer,field.grid
OUTPUT = 'project/nine-lower-map.json'
WORKER = grid.WORKER.split('// Cell coordinates')[0]+(ROOT/'scripts/nine_lower_map.js').read_text(encoding='utf8')
DIMS = [48,24,24]
OFFSETS = [-24,-12,-12]
MISSED = (('01_02',788),('01_02',790),('01_02',795),('01_04',810))


def settings():
    centres = {tuple(round(v,3) for v in r['preMm']) for r in read(lower.OUTPUT)['rows']}
    require(centres=={(-293.964,-18.261)},'Different rounded reference')
    target, = centres
    step = read(field.OUTPUT)['refinedStepMm']
    require(step*48<=min(r['spanMm'] for r in read('project/nine-reserve.json')['rows']),'Wider than side pair')
    return dict(originMm=[0,*target],stepMm=step)


def samples():
    poses,_ = grid.samples()
    poses.extend(r['pose'] for r in transfer.records())
    extra = {(r['clip'],r['frame']):r['pose'] for r in trim.prior.records()}
    for k in MISSED:
        poses.append(extra[k])
    for study in (trim.prior,trim):
        rec = read(study.OUTPUT)['found']
        require(transfer.digest(extra[rec['clip'],rec['frame']])==rec['poseDigest'],'Changed missed frame')
    require(len(poses)==734,'Changed samples')
    return poses


def args_for(shape,poses):
    p, = [v for v in read('project/rig-profiles.json')['profiles'] if v['id']==shape]
    layout = grid.e.prior.pair.cases.prior.rows.geometry('LBD',10)
    return dict(tasks=[p],turns=poses,layout=layout,tests=settings())


def generate(folder):
    folder.mkdir()
    poses = samples()
    def one(shape):
        args = args_for(shape,poses)
        row = json.loads(subprocess.check_output(['node','-e',WORKER],input=json.dumps(args,allow_nan=False),
                                              cwd=ROOT,timeout=420,text=True))
        with (folder/(shape+'.json')).open('x',encoding='utf8') as fp:
            json.dump(dict(row=row,key=transfer.digest(args),worker=sha256(WORKER.encode()).hexdigest()),fp)
        print(shape,[(n,len(v['blocked'])) for n,v in row['byMesh'].items()],flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(one,transfer.SHAPES))


def sources():
    pin = {}
    for study in (lower,trim):
        src = study.sources()
        require(src==read(study.OUTPUT)['sources'],'Stale source '+study.OUTPUT)
        for k,v in src.items():
            require(pin.setdefault(k,v)==v,'Conflicting inputs')
    for k in (lower.OUTPUT,trim.OUTPUT,'scripts/nine_lower_map.js','scripts/nine_lower_map.py',
              'scripts/nine_lower_map_solver.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def encode(mask):
    return format(sum(1<<i for i in mask),'x')


def masks(view):
    opened = set(view['openTube'])
    surface = set(view['body']) | set(view['harness']) | set(view['gear'])
    blocked = set(view['blocked'])
    require(opened<=surface<=blocked and set(view['first730'])<=blocked,'Inconsistent exclusions')
    require(all(0<=i<prod(DIMS) for i in blocked),'Outside the field')
    return dict(guarded=blocked,surface=surface,openTube=opened)


def report(folder):
    from scripts.nine_lower_map_solver import solve
    pin = sources()
    poses = samples()
    settings_mm = settings()
    step = settings_mm['stepMm']
    levels = ('guarded','surface','openTube')
    rows,details = [],[]
    common = {k:set() for k in levels}
    for shape in (*transfer.SHAPES,'common'):
        if shape!='common':
            raw = json.loads((folder/(shape+'.json')).read_bytes())
            require(raw['key']==transfer.digest(args_for(shape,poses)) and
                    raw['worker']==sha256(WORKER.encode()).hexdigest(),'Changed setup')
            r = raw['row']
            require(r['shape']==shape and set(r['byMesh'])=={'28','56'},'Missing model')
            pair = [masks(r['byMesh'][str(n)]) for n in (28,56)]
            merged = {k:pair[0][k]|pair[1][k] for k in levels}
            for k in levels:
                common[k].update(merged[k])
            for n,view in r['byMesh'].items():
                v = masks(view)
                details.append(dict(shape=shape,mesh=int(n),blocked={k:len(v[k]) for k in levels},
                                    body=len(view['body']),gear=len(view['gear']),harness=len(view['harness']),
                                    first730=len(view['first730']),
                                    reflectedCells={k:solve(DIMS,v[k],step)['reflected']['cells'] for k in levels}))
        else:
            merged = common
        for name,blocked in merged.items():
            result = solve(DIMS,blocked,step)
            require(result['lateral']['cells']<=result['reflected']['cells']<=result['independent']['cells'],
                    'Inconsistent bounds')
            rows.append(dict(shape=shape,mask=name,blockedHex=encode(blocked),
                             freeCells=prod(DIMS)-len(blocked),**result))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,dims=DIMS,offsets=OFFSETS,**settings_mm,poses=len(poses),
                additional=[dict(clip=k,frame=i) for k,i in MISSED],rows=rows,byMesh=details,
                nominalL=read(field.OUTPUT)['nominalL'],largestCoveredL=read(trim.OUTPUT)['largestCoveredL'],
                scope='Pelvis frame relative to the upright drawing hinge. Opposite equal-volume boxes '
                      'with uniform mass density reproduce the rounded target geometrically. '
                      'The independent comparison drops the moment constraint. Whole cells only.',
                installedVolume=None,actualMassCentre=None,continuousClearance=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.output is None:
        generate(args.folder)
    else:
        if args.output.exists():
            parser.error('Use a fresh output path')
        result = report(args.folder)
        with args.output.open('x',encoding='utf8',newline='\n') as fp:
            json.dump(result,fp,indent=2,allow_nan=False)
            fp.write('\n')
