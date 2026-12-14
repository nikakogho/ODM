"""Front and side translation cells shared by three torso studies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import cargo_space as space, pair_cells as cells, pair_proof as proof

layout = space.layout
ROOT = layout.ROOT
JS = 'scripts/front_scan.js'
FLOORS = [-65,-140]


def sources():
    return {**space.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            (space.OUTPUT,JS,'scripts/front_cells.py','scripts/pair_cells.py','scripts/pair_proof.py')}}


def collect(folders):
    mask,maps = space.combined(folders)
    base = layout.read(space.OUTPUT)
    if base['sources']!=space.hashes() or base['maps']!=maps:
        raise ValueError('Mismatched inputs')
    prefix = cells.space.integrals(mask[:,:,220:])
    inventory = base['groups']
    if sorted(inventory[5]['mm'])!=sorted(inventory[6]['mm']):
        raise ValueError('Different electronics')
    out = []
    for idx,cap in zip((0,5),FLOORS,strict=True):
        item = inventory[idx]
        group = dict(id=idx,indices=list(range(item['qty'])),dims=item['mm'])
        row = cells.candidates(prefix,group,1.,cap)
        values = [v[2]+1+t['mm'][2]/2 for t in row['orientations'] for v in t['cells']]
        if max(values)!=item['maxZ'] or (idx==5 and min(values)<1):
            raise ValueError('Changed depth envelope')
        row['total'] = len(values)
        out.append(row)
    return out


def run(folder,folders):
    before = sources()
    folder.mkdir(exist_ok=False)
    path = folder/'cells.json'
    rows = collect(folders)
    path.write_text(json.dumps(rows),encoding='utf-8')
    _,raw = layout.trials.frame_trials.frames()
    frames = [q for _,_,q in raw]
    keys = [('poses',i) for i in range(17)]+[(c,i) for c,i,_ in raw]
    def worker(task):
        profile,n = task
        file = folder/f'{profile}-{n}.json'
        hits = []
        for batch in (None,frames):
            payload = dict(file=str(path.resolve()),id=profile,n=n,frames=batch)
            result = subprocess.run(['node','--max-old-space-size=2048',JS],cwd=ROOT,
                input=json.dumps(payload,allow_nan=False),text=True,capture_output=True,timeout=420)
            if result.returncode:
                raise ValueError(result.stderr)
            values = json.loads(result.stdout)
            if values['frames']!=(7910 if batch else 17):
                raise ValueError('Missing frames')
            for hit in values['hits']:
                index = hit.pop('i')+(17 if batch else 0)
                hits.append(dict(**hit,index=index))
            print(profile,n,values['frames'],values['counts'],len(hits),flush=True)
        file.write_text(json.dumps(hits),encoding='utf-8')
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(worker,[(profile,n) for profile in layout.IDS for n in layout.MESH]))
    if before!=sources():
        raise ValueError('Changed inputs')
    meta = dict(sources=before,keys=keys,files={f.name:sha256(f.read_bytes()).hexdigest()
                                            for f in folder.glob('*.json')})
    (folder/'metadata.json').write_text(json.dumps(meta),encoding='utf-8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--masks',type=Path,nargs=3,required=True)
    args = parser.parse_args()
    run(args.folder,args.masks)
