"""Save compact intervals and the motion triangles that remove candidate translations."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import numpy as np
from scripts import front_cells as scan

layout,ROOT = scan.layout,scan.ROOT
JS = 'scripts/front_reduce.js'
OUTPUT = 'project/front-proof.json'


def sources():
    return {**scan.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (JS,'scripts/front_proof.py')}}


def survivors(row,triangles):
    # Repeat clipping independently with separating axes, shrinking every
    # common box by 1e-6 mm. Ignore cells already excluded by a prior face.
    total,rest = 0,[]
    for o in row['orientations']:
        lo = np.asarray(scan.proof.decode(o['runs']),float)
        if not len(lo):
            continue
        total += len(lo)
        mm = np.array(o['mm'])
        hi = np.minimum(lo+1,[310,420,350]-mm)
        if not row['pair']:
            hi[:,0] = 0
        if np.any(hi<lo):
            raise ValueError('Bad interval')
        c,h = (lo+hi+mm)/2,(mm-(hi-lo))/2
        if not row['pair']:
            c[:,0] = 0
        ids = np.arange(len(lo))
        for t in triangles:
            if not len(ids):
                break
            tri = t['vertices']
            blocked = scan.proof.intersects(tri,c[ids],h[ids])
            if row['pair']:
                blocked |= scan.proof.intersects(tri,c[ids]*[-1,1,1],h[ids])
            ids = ids[~blocked]
        rest.extend(dict(mm=o['mm'],low=lo[i].tolist(),high=hi[i].tolist(),pair=row['pair']) for i in ids)
    if total!=row['total']:
        raise ValueError('Missing cells')
    return rest


def reduce(folder):
    before = sources()
    meta = json.loads((folder/'metadata.json').read_bytes())
    if meta['sources']!=scan.sources():
        raise ValueError('Changed geometry')
    files = [dict(profile=p,n=n,file=f'{p}-{n}.json') for p in layout.IDS for n in layout.MESH]
    for name in ['cells.json',*[v['file'] for v in files]]:
        if sha256((folder/name).read_bytes()).hexdigest()!=meta['files'][name]:
            raise ValueError('Changed file')
    result = subprocess.run(['node','--max-old-space-size=4096',JS],cwd=ROOT,text=True,
              input=json.dumps(dict(folder=str(folder.resolve()),files=files)),capture_output=True,timeout=240)
    if result.returncode:
        raise ValueError(result.stderr)
    data = json.loads(result.stdout)
    rows = json.loads((folder/'cells.json').read_bytes())
    for row in rows:
        for o in row['orientations']:
            o['runs'] = scan.proof.encode(o.pop('cells'))
    _,raw = layout.trials.frame_trials.frames()
    poses = {}
    for v in data['witnesses']:
        i = v['index']
        if i>=17:
            clip,frame,q = raw[i-17]
            if [clip,frame]!=meta['keys'][i]:
                raise ValueError('Unmatched pose')
            poses[str(i)] = dict(key=[clip,frame],pose=q)
    print(data['counts'],len(data['witnesses']),len(poses),flush=True)
    if sources()!=before:
        raise ValueError('Changed inputs')
    return dict(sources=before,groups=rows,poses=poses,triangles=data['witnesses'],counts=data['counts'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    report = reduce(args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(report,separators=(',',':'),allow_nan=False),file=stream)
