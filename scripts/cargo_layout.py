"""Compare two placements of an incomplete traction inventory in three torso drawings."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from hashlib import sha256
from itertools import permutations
import json
import subprocess
import numpy as np

from scripts import divided_trials as trials, spatial_body as model

ROOT = trials.ROOT
read = model.read
IDS = ['short','hip-broad','chest-broad']
MESH = [28,56]
SIZE = (31,57,77)
OFFSET = np.array([0,-150,-420])
GRID = 'scripts/cargo_grid.js'
KEYS = ['motor','gear','limiter','brake','power','controller','other']
MODES = ['rear','split']


def hashes():
    paths = [GRID,'scripts/cargo_layout.py','project/traction-ledger.json','project/traction-support.json',
             'project/traction-inputs.json','project/block-volume.json','project/approach-results.json']
    return {**trials.hashes(),**model.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}}


def inventory():
    boxes = read('project/block-volume.json')['entries']
    ledger = read('project/traction-ledger.json')
    pair = read('project/traction-support.json')['cases'][:2]
    example = ledger['cases'][0]
    spec = read('project/traction-inputs.json')
    if example['name']!='PLE080' or spec['brake']['unitKg']*2!=ledger['brakesKg']:
        raise ValueError('Changed comparison')
    rows = []
    for i,key in enumerate(KEYS):
        if key=='gear':
            mm = [80,150.5,80]
            weights = [v['gearsKg'] for v in example['endpoints']]
        elif key=='brake':
            mm = [120,74.5,120]
            weights = [ledger['brakesKg']]*2
        else:
            old = boxes[[0,1,2,None,6,7,8][i]]
            mm,weights = old['mm'],[old['kg']]*2
        rows.append(dict(key=key,mm=mm,qty=2 if i<4 else 1,kg=weights))
    for j,v in enumerate(pair):
        total = sum(r['kg'][j] for r in rows)
        if v['family']!='PLE080' or abs(total+v['split'][0]['upperSpaceKg']-24)>1e-9:
            raise ValueError('Changed allowance')
    return rows


def occupancy(ids=IDS,meshes=MESH,frames=None):
    raw = subprocess.run(['node',GRID],input=json.dumps(dict(ids=ids,meshes=meshes,frames=frames)).encode(),
                         cwd=ROOT,capture_output=True,timeout=120,check=True)
    mask = np.frombuffer(raw.stdout,np.uint8).reshape(SIZE).copy()
    # Also exclude the entire central depth band, leaving only front and rear.
    mask[:,:,33:51] = 1
    return mask


def candidates(mask,row):
    pair = row['qty']==2
    choices = []
    # Exact counts of marked grid cells in candidate cuboids by prefix sums.
    prefix = np.pad(mask,((1,0),)*3).astype(np.int32)
    for axis in range(3):
        prefix = prefix.cumsum(axis,dtype=np.int32)
    for mm in sorted(set(permutations(row['mm']))):
        # Reserve at least 2 mm on every outer face. A single spans the midline.
        extent = np.array(mm)
        if not pair:
            extent = extent.astype(float)
            extent[0] /= 2
        dims = np.ceil((extent+[4 if pair else 2,4,4])/10).astype(int)
        counts = prefix
        for k,d in enumerate(dims):
            left,right = [slice(None)]*3,[slice(None)]*3
            left[k],right[k] = slice(None,-d),slice(d,None)
            counts = counts[tuple(right)]-counts[tuple(left)]
        if not pair:
            counts = counts[:1]
        lo = np.argwhere(counts==0)
        mid = (lo+dims/2)*10+OFFSET
        if not pair:
            mid[:,0] = 0
        choices.append(np.column_stack((lo,lo+dims,mid,np.broadcast_to(mm,lo.shape))))
    choices = np.vstack(choices)
    # Prefer forward centres, breaking ties by closeness to the model height and midline.
    return choices[np.lexsort((choices[:,6],abs(choices[:,7]-280),-choices[:,8]))]


def place(options,rows,order,mode):
    taken,by_group = [],{}
    for i in order:
        candidates = options[i]
        allowed = candidates[:,8]<0 if mode=='rear' else np.ones(len(candidates),bool)
        for offset in range(0,len(candidates),1024):
            block = candidates[offset:offset+1024]
            valid = allowed[offset:offset+1024].copy()
            if not valid.any():
                continue
            for start,end in taken:
                valid &= np.any((block[:,:3]>=end)|(block[:,3:6]<=start),axis=1)
            good = np.flatnonzero(valid)
            if len(good):
                c = block[good[0]]
                break
        else:
            return None
        taken.append((c[:3],c[3:6]))
        by_group[i] = c[6:9],c[9:12]
    out = []
    for i,row in enumerate(rows):
        pos,mm = by_group[i]
        for sign in ([-1,1] if row['qty']==2 else [0]):
            out.append(dict(index=len(out),key=row['key'],mm=mm.tolist(),
                            centre=(pos*[sign,1,1]).tolist(),kg=[v/row['qty'] for v in row['kg']]))
    return out


def design(mask=None):
    rows = inventory()
    if mask is None:
        mask = occupancy()
    options = [candidates(mask,r) for r in rows]
    # Reorder major groups first. Keep the smaller electrical pair last.
    ranked = {}
    for mode in MODES:
        scores = []
        for sequence in permutations(range(5)):
            order = [*sequence,5,6]
            items = place(options,rows,order,mode)
            if items is None:
                continue
            moments = [sum(v['kg'][1]*v['centre'][k] for v in items)/23.46 for k in (1,2)]
            scores.append((abs(moments[1]),abs(moments[0]-280),order,items))
        if not scores:
            raise ValueError('No placement')
        z,y,order,items = min(scores)
        ranked[mode] = dict(order=order,complete=len(scores),items=items)
    return dict(ids=IDS,meshes=MESH,gridHash=sha256(mask.tobytes()).hexdigest(),groups=rows,layouts=ranked)


OUTPUT = 'project/cargo-choices.json'


def report():
    before = hashes()
    mask = occupancy()
    initial = design(mask)
    _,raw = trials.frame_trials.frames()
    sample = [q for _,i,q in raw if i%12==0]
    if len(sample)!=662:
        raise ValueError('Sample changed')
    with ThreadPoolExecutor(max_workers=6) as pool:
        for surface in pool.map(lambda pair:occupancy([pair[0]],[pair[1]],sample),
                                [(p,n) for p in IDS for n in MESH]):
            mask |= surface
    replay = design(mask)
    if hashes()!=before:
        raise ValueError('Source changed')
    return dict(sources=before,selection=initial,sampled=replay)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
