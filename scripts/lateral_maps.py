"""Collect interior vertex witnesses separately for each motion set."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
from scripts import divided_trials as trials

ROOT = trials.ROOT
JS = 'scripts/lateral_vertices.js'
LENGTHS = (310,570,250)


def hashes():
    return {**trials.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                                for k in ('scripts/lateral_maps.py',JS)}}


def run(folder,step,profile):
    before = hashes()
    _,full = trials.frame_trials.frames()
    sample = [q for _,i,q in full if i%12==0]
    remaining = [q for _,i,q in full if i%12!=0]
    if len(sample)!=662 or len(remaining)!=7248 or any(d%step for d in LENGTHS):
        raise ValueError('Changed sample or incompatible step')
    folder.mkdir(parents=True,exist_ok=False)
    shape = tuple(d//step for d in LENGTHS)

    def worker(task):
        n,frames = task
        args = dict(n=n,frames=frames,step=step,id=profile)
        raw = subprocess.run(['node',JS],cwd=ROOT,input=json.dumps(args,allow_nan=False).encode(),
                             capture_output=True,timeout=480,check=True)
        return np.frombuffer(raw.stdout,dtype=np.uint8).reshape(shape)

    with ThreadPoolExecutor(max_workers=6) as pool:
        result = {}
        for n in (28,56):
            for label,poses in [('sample',sample),('selection',None),('between',remaining)]:
                batch = 120 if label=='sample' else 610
                tasks = [(n,poses[i:i+batch]) for i in range(0,len(poses),batch)] if poses else [(n,None)]
                grid = np.zeros(shape,dtype=np.uint8)
                for v in pool.map(worker,tasks):
                    grid |= v
                if grid.max()!=1:
                    raise ValueError('Missing or invalid vertices')
                key = f'{n}-{label}'
                (folder/f'{key}.bin').write_bytes(grid.tobytes())
                result[key] = sha256(grid).hexdigest()
                print(n,label,step,int(grid.sum()),flush=True)
    if before!=hashes():
        raise ValueError('Inputs changed')
    meta = dict(sources=before,profile=profile,frames=len(sample),selection=17,between=len(remaining),step=step,maps=result)
    (folder/'metadata.json').write_text(json.dumps(meta)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--step',type=int,choices=[1,2,5],default=1)
    parser.add_argument('--profile',default='short')
    args = parser.parse_args()
    run(args.folder,args.step,args.profile)
