"""Build compact interior and motion masks for mirrored placements."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import subprocess
import numpy as np
from scripts import lateral_maps as old

ROOT,JS = old.ROOT,'scripts/flank_map.js'
SHAPE = (310,570,770)


def hashes():
    return {**old.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                             for k in (JS,'scripts/flank_maps.py')}}


def run(folder,profile):
    before = hashes()
    _,full = old.trials.frame_trials.frames()
    poses = [q for _,_,q in full]
    if len(poses)!=7910:
        raise ValueError('Changed frame count')
    folder.mkdir(parents=True,exist_ok=False)

    def worker(task):
        n,frames,solid = task
        raw = subprocess.run(['node',JS],cwd=ROOT,input=json.dumps(dict(id=profile,n=n,
            frames=frames,solid=solid),allow_nan=False).encode(),capture_output=True,timeout=480,check=True)
        if len(raw.stdout)!=(prod(SHAPE)+7)//8:
            raise ValueError('Truncated grid')
        return np.frombuffer(raw.stdout,dtype=np.uint8)

    with ThreadPoolExecutor(max_workers=6) as pool:
        result = {}
        for n in (28,56):
            for kind in ('selection','motion','interior'):
                tasks = [(n,None,kind=='interior')]
                if kind=='motion':
                    tasks = [(n,poses[i:i+660],False) for i in range(0,len(poses),660)]
                grid = np.zeros((prod(SHAPE)+7)//8,dtype=np.uint8)
                for v in pool.map(worker,tasks):
                    grid |= v
                if not grid.any():
                    raise ValueError('Empty mask')
                key = f'{n}-{kind}'
                (folder/(key+'.bin')).write_bytes(grid.tobytes())
                result[key] = sha256(grid).hexdigest()
                print(key,int(np.unpackbits(grid).sum()),flush=True)
    if before!=hashes():
        raise ValueError('Changed inputs')
    info = dict(sources=before,profile=profile,motion=len(poses),selection=17,maps=result)
    (folder/'metadata.json').write_text(json.dumps(info)+'\n',encoding='utf-8')


def load(folder,profile,meshes=(28,56),kinds=('motion','selection','interior')):
    info = json.loads((folder/'metadata.json').read_bytes())
    if (info['sources']!=hashes() or info['profile']!=profile or info['motion']!=7910 or info['selection']!=17):
        raise ValueError('Changed inputs')
    bits = np.zeros((prod(SHAPE)+7)//8,dtype=np.uint8)
    for n in meshes:
        for kind in kinds:
            key = f'{n}-{kind}'
            raw = (folder/(key+'.bin')).read_bytes()
            if sha256(raw).hexdigest()!=info['maps'][key]:
                raise ValueError('Changed grid')
            bits |= np.frombuffer(raw,dtype=np.uint8)
    return np.unpackbits(bits,bitorder='little',count=prod(SHAPE)).reshape(SHAPE),info


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--profile',default='short')
    args = parser.parse_args()
    run(args.folder,args.profile)
