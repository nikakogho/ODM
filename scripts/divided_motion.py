"""Rebuild available volume after the recorded motion sample has exposed crossings."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import divided_trials as trials

search = trials.cases.search
ROOT = search.ROOT


def hashes():
    return {**trials.hashes(),'scripts/divided_motion.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def run(folder):
    before = hashes()
    ids = [p['id'] for p in json.loads(trials.frame_trials.original.PROFILES.read_bytes())['profiles']]
    counts,rows = trials.frame_trials.frames()
    frames = [v for _,i,v in rows if i%12==0]
    if len(frames)!=662:
        raise ValueError('Changed sample')
    folder.mkdir(parents=True,exist_ok=False)
    script = """
const {id,n,frames}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const p=require('./project/rig-profiles').profiles.find(v=>v.id===id);
const space=require('./scripts/divided_space');
process.stdout.write(JSON.stringify(space.build([p],n,frames)));
"""
    def compute(task):
        n,key = task
        result = subprocess.run(['node','-e',script],cwd=ROOT,input=json.dumps(dict(id=key,n=n,frames=frames)),
                                text=True,capture_output=True,check=True,timeout=480)
        v = json.loads(result.stdout)
        if (v['profiles'],v['poses'],v['n'])!=(1,len(frames),n):
            raise ValueError('Missing data')
        (folder/f'{n}-{key}.json').write_text(result.stdout,encoding='utf-8')
        return np.asarray(v['grid'])

    selected,y,z = search.grids()
    with ThreadPoolExecutor(max_workers=10) as pool:
        varied = [selected]
        for n in search.PLAN['grids']:
            maps = list(pool.map(compute,[(n,key) for key in ids]))
            varied.append(np.minimum.reduce(maps))
            print('Completed grid',n,flush=True)
    if before!=hashes():
        raise ValueError('Changed inputs')
    final = np.minimum.reduce(varied)
    record = dict(sources=before,counts=counts,profiles=ids,frames=len(frames),y0=y,z0=z,grid=final.tolist())
    (folder/'map.json').write_text(json.dumps(record,allow_nan=False)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    run(parser.parse_args().folder)
