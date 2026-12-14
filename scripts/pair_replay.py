"""Check the surviving single-box example against all unfiltered world triangles."""
from concurrent.futures import ThreadPoolExecutor
import argparse
from hashlib import sha256
import json
from pathlib import Path
from scripts import pair_cache as cache

cells,ROOT = cache.cells,cache.ROOT
trials = cells.maps.old.trials


def hashes():
    return {**cache.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/pair_clearance.js','scripts/pair_replay.py')}}


def replay():
    before = hashes()
    _,raw = trials.frame_trials.frames()
    frames = [p for _,_,p in raw]
    example = dict(index=14,mm=[126,144,90],centre=[0,115.5,190.5])
    def worker(task):
        n,poses = task
        data = trials.check(dict(id='short',n=n,frames=poses,layouts=[[example]],direct=True))
        if any(row!=[[]] for row in data):
            raise ValueError('Example intersects')
        return len(data)
    counts = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for n in (28,56):
            tasks = [(n,None)]+[(n,frames[i:i+660]) for i in range(0,len(frames),660)]
            counts[str(n)] = sum(pool.map(worker,tasks))
            if counts[str(n)]!=7927:
                raise ValueError('Missing frames')
            print(n,counts[str(n)],flush=True)
    if before!=hashes():
        raise ValueError('Changed inputs')
    return dict(sources=before,example=example,clear=counts)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = replay()
    with args.output.open('x',encoding='utf-8') as file:
        print(json.dumps(data),file=file)
