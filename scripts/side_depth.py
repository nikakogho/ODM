"""Combine submillimetre depth witnesses from the front of the common plane."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import argparse
import json
import subprocess
import numpy as np

from scripts import side_cells as cells

JS = 'scripts/side_depth.js'
layout,ROOT = cells.space.layout,cells.ROOT
SHAPE = (2280,1240)


def hashes():
    return {**cells.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in (JS,'scripts/side_depth.py')}}


def run(folder):
    before = hashes()
    folder.mkdir(exist_ok=False)
    _,raw = layout.trials.frame_trials.frames()
    poses = [q for _,_,q in raw]
    if len(poses)!=7910:
        raise ValueError('Changed poses')
    def process(pair):
        p,n = pair
        args = json.dumps(dict(id=p,n=n,frames=poses),allow_nan=False).encode()
        blob = subprocess.run(['node',JS],input=args,cwd=ROOT,capture_output=True,check=True,timeout=420).stdout
        grid = np.frombuffer(blob,'<i2').reshape(SHAPE)
        if grid.min()<=-15000 or grid.min()>-10000:
            raise ValueError('Bad surface')
        print(p,n,flush=True)
        return grid
    with ThreadPoolExecutor(max_workers=6) as pool:
        grid = np.minimum.reduce(list(pool.map(process,[(p,n) for p in layout.IDS for n in layout.MESH])))
    if before!=hashes():
        raise ValueError('Changed inputs')
    (folder/'depth.bin').write_bytes(grid.tobytes())
    (folder/'depth.json').write_text(json.dumps(dict(sources=before,digest=sha256(grid).hexdigest())))


def read(folder):
    meta = json.loads((folder/'depth.json').read_bytes())
    grid = np.frombuffer((folder/'depth.bin').read_bytes(),'<i2').reshape(SHAPE)
    if hashes()!=meta['sources'] or sha256(grid).hexdigest()!=meta['digest']:
        raise ValueError('Stale points')
    return grid


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    run(parser.parse_args().folder)
