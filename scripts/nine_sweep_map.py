"""Conservative sampled field in the prior chest-box frame."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import cbrt
from pathlib import Path
import subprocess

from scripts import nine_hand_review as hand
from scripts.nine_sweep_map_solver import solve

ROOT, read, require, e = hand.ROOT, hand.read, hand.require, hand.e
OUTPUT = 'project/nine-sweep-map.json'
DIMS = [16,12,8]
STEP = cbrt(read(e.OUTPUT)['reserveL']*1e6)/6
WORKER = e.WORKER.split('function run(p){')[0] + (ROOT/'scripts/nine_sweep_map.js').read_text(encoding='utf8')


def sources():
    pin = hand.sources()
    require(read(hand.OUTPUT)['sources']==pin,'Changed frame clock')
    for k in (hand.OUTPUT,'scripts/nine_sweep_map.py','scripts/nine_sweep_map.js','scripts/nine_sweep_map_solver.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def union(masks):
    blocked = sorted(set().union(*masks))
    return dict(blocked=blocked,solution=solve(DIMS,blocked,STEP))


def run(poses,profiles=None):
    shapes = e.prior.SHAPES if profiles is None else profiles
    require(poses and shapes and len(set(shapes))==len(shapes),'Incomplete inputs')
    by_id = {p['id']:p for p in read('project/rig-profiles.json')['profiles']}
    layout = e.prior.pair.cases.prior.rows.geometry('LBD',10)
    def one(shape):
        args = dict(tasks=[by_id[shape]],turns=poses,layout=layout)
        r = json.loads(subprocess.check_output(['node','-e',WORKER],input=json.dumps(args,allow_nan=False),
                                              cwd=ROOT,timeout=360,text=True))
        require(r['shape']==shape and set(r['byMesh'])=={'28','56'},'Changed model')
        r.update(union(v['blocked'] for v in r['byMesh'].values()))
        return r
    with ThreadPoolExecutor(max_workers=3) as pool:
        return list(pool.map(one,shapes))


def samples():
    poses,clocks,windows = hand.frames()
    seen = {(r['clip'],r['frame']) for r in clocks.values()}
    extra = []
    for i,window in windows.items():
        c = clocks[i]
        require(set(window)==set(range(-12,13)) and poses[window[0]]==poses[i],'Changed window')
        for d,k in window.items():
            key = (c['clip'],c['frame']+d)
            if key not in seen:
                seen.add(key)
                extra.append(dict(clip=key[0],frame=key[1],pose=poses[k]))
    require(len(seen)==120,'Changed unique frames')
    return poses[:51]+[r['pose'] for r in extra],[dict(clip=r['clip'],frame=r['frame']) for r in extra]


def report():
    pin = sources()
    poses,extra = samples()
    rows = run(poses)
    for r in rows:
        ref, = [v for v in read(e.OUTPUT)['rows'] if v['shape']==r['shape'] and v['frame']=='torso'
                and v['level']=='chest' and v['variant']=='front-compact']
        for n,v in r['byMesh'].items():
            require([i for i in v['control'] if i<51]==ref['hitPoseIndices'][n],'Original control changed')
            require(set(v['first51'])<=set(v['blocked']),'Missing occupancy')
    common = union(r['blocked'] for r in rows)
    original = union(v['first51'] for r in rows for v in r['byMesh'].values())
    optimistic = union(v[k] for r in rows for v in r['byMesh'].values() for k in ('body','gear','harness'))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,dims=DIMS,stepMm=STEP,offsets=[-8,-6,0],poses=len(poses),extraFrames=extra,
                rows=rows,common=common,original=original,withoutContainment=optimistic,
                scope='Cells in the torso frame, centred laterally at chest height from the original near face. '
                      'Any sampled crossing or unresolved body containment blocks the entire cell. '
                      'Indices increase in x, then y, then z. Bounds are half-open.',
                continuousSweep=None,wallClearance=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
