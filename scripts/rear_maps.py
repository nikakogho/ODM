"""Continuous rear surface estimates derived from moving triangles in the torso frame."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import argparse
import json
import subprocess
import numpy as np
from scripts import front_recheck as base

ex = base.ex
layout = ex.layout
ROOT = layout.ROOT
JS = 'scripts/rear_surface.js'
SHAPE = (285,155)


def hashes():
    return {**base.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (base.OUTPUT,JS,'scripts/rear_maps.py')}}


def report(folder):
    before = hashes()
    folder.mkdir(exist_ok=False)
    _,raw = layout.trials.frame_trials.frames()
    poses = [q for _,_,q in raw]
    if len(poses)!=7910:
        raise ValueError('Changed poses')
    def process(key):
        p,n = key
        batch = dict(id=p,n=n,frames=poses)
        out = subprocess.run(['node',JS],cwd=ROOT,input=json.dumps(batch,allow_nan=False).encode(),
                             capture_output=True,check=True,timeout=420)
        grid = np.frombuffer(out.stdout,'<i2').reshape(SHAPE)
        if grid.max()>-60 or grid.min()>=-60:
            raise ValueError('Bad depth surface')
        path = folder/f'{p}-{n}.bin'
        path.write_bytes(out.stdout)
        print(p,n,grid.min(),flush=True)
        return path.name,sha256(out.stdout).hexdigest()
    with ThreadPoolExecutor(max_workers=6) as pool:
        values = dict(pool.map(process,[(p,n) for p in layout.IDS for n in layout.MESH]))
    if before!=hashes():
        raise ValueError('Changed inputs')
    (folder/'metadata.json').write_text(json.dumps(dict(sources=before,values=values)),encoding='utf-8')


def load(folder):
    info = json.loads((folder/'metadata.json').read_bytes())
    if hashes()!=info['sources']:
        raise ValueError('Stale maps')
    grids = []
    for profile in layout.IDS:
        for n in layout.MESH:
            name = f'{profile}-{n}.bin'
            raw = (folder/name).read_bytes()
            if sha256(raw).hexdigest()!=info['values'][name]:
                raise ValueError('Changed map')
            grids.append(np.frombuffer(raw,'<i2').reshape(SHAPE))
    return np.minimum.reduce(grids),info['values']


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    report(parser.parse_args().folder)
