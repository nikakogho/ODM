"""Supplement the original vertex mask with points inside rear triangles."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import numpy as np
from scripts import side_cells as cells

layout,ROOT = cells.space.layout,cells.ROOT
JS = 'scripts/side_samples.js'


def hashes():
    return {**cells.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in (JS,'scripts/side_samples.py')}}


def run(folder):
    before = hashes()
    folder.mkdir(exist_ok=False)
    _,raw = layout.trials.frame_trials.frames()
    frames = [q for _,_,q in raw]
    if len(frames)!=7910:
        raise ValueError('Motion changed')
    def worker(pair):
        p,n = pair
        out = subprocess.run(['node',JS],input=json.dumps(dict(id=p,n=n,frames=frames),allow_nan=False).encode(),
                capture_output=True,check=True,cwd=ROOT,timeout=480)
        if len(out.stdout)!=17007375:
            raise ValueError('Wrong map size')
        path = folder/f'{p}-{n}.bin'
        path.write_bytes(out.stdout)
        print(path.name,flush=True)
        return path.name,sha256(out.stdout).hexdigest()
    with ThreadPoolExecutor(max_workers=6) as pool:
        files = dict(pool.map(worker,[(p,n) for p in layout.IDS for n in layout.MESH]))
    if hashes()!=before:
        raise ValueError('Inputs changed')
    (folder/'meta.json').write_text(json.dumps(dict(sources=before,files=files)),encoding='utf-8')


def load(folder,grid):
    meta = json.loads((folder/'meta.json').read_bytes())
    if meta['sources']!=hashes():
        raise ValueError('Changed sources')
    mask = np.packbits(grid,bitorder='little')
    for p in layout.IDS:
        for n in layout.MESH:
            file = folder/f'{p}-{n}.bin'
            blob = file.read_bytes()
            if sha256(blob).hexdigest()!=meta['files'][file.name]:
                raise ValueError('Changed map')
            mask |= np.frombuffer(blob,np.uint8)
    return np.unpackbits(mask,bitorder='little').reshape(grid.shape),meta['files']


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    run(parser.parse_args().folder)
