"""Replay clip 01_02 in bounded batches. Cache hits locally without saving poses."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
from time import monotonic

from scripts import nine_axes as axes

motion = axes.motion
ROOT, read, require = axes.ROOT, axes.read, axes.require
CACHE = ROOT/'tmp/nine-clip-cache'
CLIP = motion.markers.CLIP


def sources():
    require(axes.sources()==read(axes.OUTPUT)['sources'],'Changed sensitivity control')
    files = ['scripts/nine_batches.py',axes.OUTPUT]
    return {**motion.sources(),**axes.sources(),**{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files}}


def frames():
    indices,poses,_,_ = motion.markers.paired()
    common = list(map(int,indices))
    counts,all_frames = motion.markers.run.frames()
    original = {i:q for c,i,q in all_frames if c==CLIP}
    missing = sorted(set(original)-set(common))
    size = len(common)
    require(size==3224 and len(set(common))==size and len(missing)==504 and len(poses)==2*size and
            [original[i] for i in common]==poses[:size] and counts[CLIP]['incomplete']==618,'Changed frames')
    events = read('project/pack-markers.json')['grids']['28']['events']
    missed = [common.index(e['index']) for e in events]
    scheduled = [j for j,i in enumerate(common) if i%12==0]
    require(len(scheduled)==270 and len(missed)==3 and not set(missed)&set(scheduled),'Changed schedule')
    return common,missing,missed,scheduled,poses+[original[i] for i in missing]


def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()


def evaluate(poses,groups,pin,deadline):
    tasks = list(product(groups,motion.GRIDS,motion.IDS))
    output = {(key,n):{} for key in motion.IDS for n in motion.GRIDS}
    stamp = digest(pin)
    CACHE.mkdir(exist_ok=True,parents=True)
    def work(task):
        group,n,key = task
        payload = dict(id=key,n=n,paired=False,frames=[poses[i] for i in group])
        token = digest([stamp,group,payload])
        path = CACHE/(token+'.json')
        if path.exists():
            record = json.loads(path.read_bytes())
            rows = record['rows']
            require(record['digest']==digest([token,rows]),'Damaged checkpoint')
        else:
            remaining = deadline-monotonic()
            if remaining<=0:
                raise TimeoutError('Replay budget exhausted')
            data = json.dumps(payload,allow_nan=False)
            rows = json.loads(subprocess.check_output(['node',motion.JS],input=data,text=True,cwd=ROOT,
                                                       timeout=min(150,remaining)))
            require(len(rows)==len(group),'Short replay')
            tmp = path.with_suffix('.part')
            tmp.write_text(json.dumps(dict(rows=rows,digest=digest([token,rows]))),encoding='utf8')
            tmp.replace(path)
        require(len(rows)==len(group) and all(len(r)==2 for r in rows),'Changed batch size')
        return key,n,group,rows

    with ThreadPoolExecutor(max_workers=14) as pool:
        for j,(key,n,group,rows) in enumerate(pool.map(work,tasks),1):
            dst = output[key,n]
            require(not set(group)&dst.keys(),'Duplicate frame')
            dst.update(zip(group,rows,strict=True))
            if j%26==0:
                print(f'Checked {j} of {len(tasks)} batches',flush=True)
    return output


def assemble():
    start = monotonic()
    pin = sources()
    common,missing,missed,scheduled,poses = frames()
    size = len(common)
    test = [i+shift for shift in (0,size) for i in missed+scheduled]
    control = evaluate(poses,[test],pin,start+590)
    old = read(axes.OUTPUT)
    for label,subset in [('missed',missed),('scheduled',scheduled)]:
        require(axes.compare(control,size,subset)==old[label],'Lost earlier '+label+' cases')
    print('Controls recovered',flush=True)
    remaining = sorted(set(range(len(poses)))-set(test))
    groups = [remaining[i:i+420] for i in range(0,len(remaining),420)]
    other = evaluate(poses,groups,pin,start+590)
    for key,rows in control.items():
        rows.update(other[key])
        require(set(rows)==set(range(len(poses))),'Incomplete recording')
    require(pin==sources(),'Changed sources')
    print(f'First recording complete in {monotonic()-start:.1f}s',flush=True)
    return common,missing,control


if __name__=='__main__':
    assemble()
