"""Build a temporary triangle cache, including the complete motion set."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import pair_cells as cells

ROOT = cells.ROOT
JS = 'scripts/pair_triangles.js'


def hashes():
    return {**cells.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/pair_cache.py',JS)}}


def run(folder):
    before = hashes()
    _,full = cells.maps.old.trials.frame_trials.frames()
    frames = [pose for _,_,pose in full]
    if len(frames)!=7910:
        raise ValueError('Changed replay')
    folder = folder.resolve()
    folder.mkdir(parents=True,exist_ok=False)

    def worker(task):
        n,offset,batch = task
        file = folder/f'{n}-{offset}.bin'
        args = dict(n=n,frames=batch,offset=offset,file=str(file))
        proc = subprocess.run(['node',JS],cwd=ROOT,input=json.dumps(args,allow_nan=False),
                              text=True,capture_output=True,timeout=480)
        if proc.returncode:
            raise ValueError(proc.stderr)
        row = json.loads(proc.stdout)
        if (file.stat().st_size!=row['count']*96 or row['frames']!=(len(batch) if batch else 17)
            or row['n']!=n or row['offset']!=offset):
            raise ValueError('Incomplete batch')
        row['sha'] = sha256(file.read_bytes()).hexdigest()
        return row

    batches = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for n in (28,56):
            tasks = [(n,0,None)]+[(n,i+17,frames[i:i+660]) for i in range(0,len(frames),660)]
            rows = list(pool.map(worker,tasks))
            if any(t['labels']!=rows[0]['labels'] or t['region']!=rows[0]['region'] for t in rows):
                raise ValueError('Changed geometry')
            print(n,sum(v['count'] for v in rows),flush=True)
            batches.extend(rows)
    if before!=hashes():
        raise ValueError('Changed inputs')
    data = dict(sources=before,batches=batches,keys=[['poses',i] for i in range(17)]+[
        [clip,i] for clip,i,_ in full])
    (folder/'metadata.json').write_text(json.dumps(data)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    run(parser.parse_args().folder)
