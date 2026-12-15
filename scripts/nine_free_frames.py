"""Recompute lower-region occupancy for every outstanding recorded pose."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_band_replay as replay

base = replay.prior.base
ROOT,read,require = replay.ROOT,replay.read,replay.require
OUTPUT = 'project/nine-free-frames.json'


def scan(folder):
    folder.mkdir()
    _,rows,_ = replay.setup()
    def one(shape):
        batch = base.args_for(shape,[r['pose'] for r in rows])
        run = subprocess.run(['node','-e',base.WORKER],input=json.dumps(batch,allow_nan=False),
                             cwd=ROOT,timeout=900,text=True,capture_output=True,check=True)
        record = dict(key=base.transfer.digest(batch),worker=sha256(base.WORKER.encode()).hexdigest(),
                      result=json.loads(run.stdout))
        with (folder/(shape+'.json')).open('x',encoding='utf8') as fp:
            json.dump(record,fp,allow_nan=False)
        print('Completed',shape,flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(one,replay.SHAPES))


def report(folder):
    from scripts import nine_free_shape as earlier
    old = read(earlier.OUTPUT)
    require(earlier.report()==old,'Stale 741 pose comparison')
    source = read(earlier.FIELD)
    dims,step = source['dims'],source['stepMm']
    _,rows,_ = replay.setup()
    keys = [[r['clip'],r['frame']] for r in rows]
    require(['01_04',3817] in keys and ['01_04',3818] in keys,'Missing controls')
    additions = {}
    shared,surface = int(source['blockedHex'],16),int(source['surfaceHex'],16)
    for shape in replay.SHAPES:
        raw = json.loads((folder/(shape+'.json')).read_bytes())
        args = base.args_for(shape,[r['pose'] for r in rows])
        require(raw['worker']==sha256(base.WORKER.encode()).hexdigest() and
                raw['key']==base.transfer.digest(args),'Wrong pose or worker')
        r = raw['result']
        require(r['shape']==shape and set(r['byMesh'])=={'28','56'},'Missing model')
        a,b = (base.masks(r['byMesh'][str(n)]) for n in (28,56))
        blocked = base.encode(a['guarded']|b['guarded'])
        touched = base.encode(a['surface']|b['surface'])
        additions[shape] = dict(blockedHex=blocked,surfaceHex=touched,key=raw['key'])
        shared |= int(blocked,16)
        surface |= int(touched,16)
    require(not surface&~shared,'Missing exclusion')
    results = {k:earlier.analyze(dims,mask,step)
               for k,mask in [('guarded',shared),('surface',surface)]}
    comparisons = []
    for row in old['comparisons']:
        cells = row['cellsPerSide']
        margins = {k:dict(mirrored=t['mirrored']['largest']-cells,
                          separate=min(t['left']['largest'],t['right']['largest'])-cells)
                   for k,t in results.items()}
        comparisons.append(dict(carriedM=row['carriedM'],basis=row['basis'],perSideL=row['perSideL'],
                                cellsPerSide=cells,roomCells=margins))
    pins = dict(old['sources'])
    for k in (earlier.OUTPUT,replay.OUTPUT,'scripts/nine_free_frames.py','scripts/nine_band_replay.py',
              'scripts/nine_lower_map.js','scripts/nine_lower_map.py','scripts/nine_band_pair.py'):
        pins[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return dict(sources=pins,gridPoses=len(rows)+old['gridPoses'],extraFrames=len(rows),
                omittedHash=base.transfer.digest(keys),worker=sha256(base.WORKER.encode()).hexdigest(),
                dims=dims,stepMm=step,additions=additions,blockedHex=format(shared,'x'),
                surfaceHex=format(surface,'x'),rows=results,comparisons=comparisons,
                physicalFit=None,actualPacking=None,loadedMotion=None,
                scope='Union of 7910 recorded frames from one performer plus two synthetic poses. '
                      'Face-connected whole cells, no allowance for walls or access. '
                      'The conservative containment screen can reject clear space.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--generate',action='store_true')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh output path')
    if args.generate:
        scan(args.folder)
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
    print(result['rows'])
