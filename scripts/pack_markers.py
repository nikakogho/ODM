"""Pair the original pelvis axes with a four-marker alternative on the common subset."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import numpy as np
from scripts import pack_frames as full

run = full.run
rig = run.original.rig
CLIP = '01_02'
PRIOR = run.ROOT/'project/pack-frames.json'


def hashes():
    return {**full.hashes(),'project/pack-frames.json':sha256(PRIOR.read_bytes()).hexdigest(),
            'scripts/pack_markers.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def axes(across,forward):
    x = rig.unit(across)
    y = rig.unit(np.cross(x,forward))
    return np.stack([x,y,np.cross(y,x)],axis=2)


def paired():
    raw = rig.source.load(CLIP,rig.LABELS+['LFWT'])
    complete = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in rig.LABELS])
    common = np.isfinite(raw['LFWT'][complete]).all(axis=1)
    indices = np.flatnonzero(complete)[common]
    vectors = rig.features(rig.project(raw)[0])[0][common]
    back = (raw['RBWT']-raw['LBWT'])[complete]
    side = (raw['RFWT']-raw['RBWT'])[complete]
    front = (raw['RFWT']-raw['LFWT'])[indices]
    left = (raw['LFWT']-raw['LBWT'])[indices]
    a = axes(back[common],side[common])
    b = axes(back[common]+front,side[common]+left)
    # Only change coordinates. Retain all ten original directions in world space.
    transform = a.transpose(0,2,1)@b
    alternative = vectors@transform
    if not np.allclose(alternative@b.transpose(0,2,1),vectors@a.transpose(0,2,1),atol=1e-10,rtol=0):
        raise ValueError('Direction changed')
    angles = np.degrees(np.arccos(np.clip((np.trace(transform,axis1=1,axis2=2)-1)/2,-1,1)))
    lengths = [np.linalg.norm(v,axis=1) for v in (back,side)]
    ranks = [[int(np.sum(v<x))+1 for x in v[common]] for v in lengths]
    return indices,[run.original.replay.pose(v) for v in np.concatenate([vectors,alternative])],angles,ranks


def report():
    before = hashes()
    prior = json.loads(PRIOR.read_bytes())
    indices,poses,angles,ranks = paired()
    size = len(indices)
    if size!=3224 or prior['sources']!=full.hashes():
        raise ValueError('Changed subset or inputs')
    out = dict(sources=before,clip=CLIP,kept=size,missing=prior['schedule'][CLIP]['total']-
               prior['schedule'][CLIP]['incomplete']-size,
               rotationDeg=np.round(np.percentile(angles,[0,50,95,100]),3).tolist(),grids={})

    def batch(task):
        n,key,start = task
        subset = poses[start:start+1800]
        payload = json.dumps(dict(n=int(n),id=key,frames=subset),allow_nan=False)
        process = subprocess.run(['node',str(run.JS)],input=payload,text=True,capture_output=True,
                                 check=True,timeout=480)
        result = json.loads(process.stdout)
        if len(result)!=len(subset):
            raise ValueError('Short batch')
        return result

    for n,baseline in prior['grids'].items():
        rows = {k:[] for k in baseline['byBuild']}
        tasks = [(n,k,i) for i in range(0,len(poses),1800) for k in rows]
        with ThreadPoolExecutor(max_workers=13) as pool:
            for (_,key,_),batch_rows in zip(tasks,pool.map(batch,tasks),strict=True):
                rows[key].extend(batch_rows)
        pairs = [(i,u,v) for group in rows.values()
                 for i,(u,v) in enumerate(zip(group[:size],group[size:],strict=True))]
        result = out['grids'][n] = dict(original=full.summary([u for _,u,v in pairs]),
            alternative=full.summary([v for _,u,v in pairs]),shared={},events=[])
        for mode in full.MODES:
            result['shared'][mode] = {k:sum(bool(u[mode][j]) and bool(v[mode][j]) for _,u,v in pairs)
                                      for j,k in enumerate(full.KEYS)}
            if result['original'][mode]['bottom']!=baseline['all'][mode]['bottom']:
                raise ValueError('Missing original flags')
        flagged = sorted(set(i for i,u,v in pairs if any(u[m][2] for m in full.MODES)))
        for i in flagged:
            result['events'].append(dict(index=int(indices[i]),backRank=ranks[0][i],sideRank=ranks[1][i],
                rotationDeg=round(float(angles[i]),3),
                original={m:sum(bool(u[m][2]) for j,u,v in pairs if j==i) for m in full.MODES},
                alternative={m:sum(bool(v[m][2]) for j,u,v in pairs if j==i) for m in full.MODES}))
        print('Completed grid',n,flush=True)
    if before!=hashes():
        raise ValueError('Changed sources')
    return out


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
