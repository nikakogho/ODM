"""Compare fixed translations on persistent conflicts and the full reference pose set."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess

from scripts import nine_second as second

first, motion = second.first, second.motion
ROOT, read, require = first.ROOT, first.read, first.require
JS = 'scripts/nine_shift.js'
OUTPUT = 'project/nine-shift.json'
SHIFTS = dict(base=(0,0),up5=(5,0),back5=(0,5),up10=(10,0),back10=(0,10))
REF = ['stand']+[v['id'] for v in read('project/rig-poses.json')['poses']]


def sources():
    pin = second.sources()
    require(pin==read(second.OUTPUT)['sources'],'Changed second recording')
    files = [JS,'scripts/nine_shift.py',second.OUTPUT]
    return {**pin,**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def select():
    indices,poses,_,_ = motion.markers.paired()
    # Raw indices of every persistent case from the first clip. Recover these
    # by joining the hits on (profile, time) across both meshes and both waists.
    keys = [294,295,296,1383,1385]
    values = list(map(int,indices))
    require(len(values)==3224 and len(poses)==2*len(values) and len(set(values))==len(values),
            'Changed input coverage')
    return keys,[poses[values.index(k)+offset] for offset in (0,len(values)) for k in keys]


def run(frames):
    def task(key):
        name,n = key
        payload = dict(id=name,n=n,frames=frames,reference=True,
                       shifts=[dict(up=u,back=b) for u,b in SHIFTS.values()])
        raw = subprocess.check_output(['node',JS],cwd=ROOT,input=json.dumps(payload,allow_nan=False),
                                      text=True,timeout=100)
        rows = json.loads(raw)
        require(len(rows)==len(REF)+len(frames) and all(len(r)==len(SHIFTS) and
                all(len(x)==len(motion.MODES) for x in r) for r in rows),'Short screen')
        return key,rows

    with ThreadPoolExecutor(max_workers=10) as pool:
        return dict(pool.map(task,product(motion.IDS,motion.GRIDS),timeout=300))


def flags(data,slots,index,mode):
    # A separate channel per mesh and waist estimate. Preserve individual
    # new box/surface pairs even if another crossing was already present.
    return {(n,j):{(name,t,kind,i,part)
                   for name in motion.IDS for t,slot in slots[j].items()
                   for kind in ('body','harness') for i,part in data[name,n][slot][index][mode][kind]}
            for n,j in product(motion.GRIDS,slots)}


def summarize(current,base):
    require(current.keys()==base.keys(),'Unpaired channels')
    def drawings(hits):
        return {(name,t) for name,t,*_ in hits}
    def pairs(hits):
        return dict(sorted(Counter(f'{i} / {part}' for _,_,_,i,part in hits).items()))
    any_hits = set.union(*current.values())
    old = set.union(*base.values())
    additions = set.union(*(current[k]-base[k] for k in current))
    newly_flagged = set.union(*(drawings(current[k])-drawings(base[k]) for k in current))
    every = set.intersection(*(drawings(h) for h in current.values()))
    return dict(every=len(every),any=len(drawings(any_hits)),cleared=len(drawings(old)-drawings(any_hits)),
                new=len(newly_flagged),newPairs=pairs(additions),pairs=pairs(any_hits),
                body=len(drawings({h for h in any_hits if h[2]=='body'})),
                channels={f'{j}-{n}':len(drawings(v)) for (n,j),v in current.items()})


def check(data,times):
    previous = read(first.OUTPUT)['matched']['agreement']
    for i,mode in enumerate(motion.MODES):
        for (name,n),rows in data.items():
            for t,key in enumerate(REF):
                expected = [[1,'Waist']] if (name,key)==('heavy','left-turn') else []
                require(rows[t][0][i]==dict(body=[],harness=expected),'Lost reference control')
        recorded = {k:[row[0] for row in rows[len(REF):]] for k,rows in data.items()}
        r = first.compare(recorded,times,[0,len(times)],motion.IDS)[mode]
        for k in ('consistent','samePair','pairs'):
            require(r[k]==previous[mode][k],'Lost persistent conflicts')


def report():
    pin = sources()
    times,poses = select()
    data = run(poses)
    check(data,times)
    saved = read(motion.trial.OUTPUT)
    slots = dict(reference=dict(poses=dict(zip(REF,range(len(REF))))),
                 recorded={k:{t:len(REF)+j*len(times)+i for i,t in enumerate(times)}
                           for j,k in enumerate(('three','four'))})
    results = {}
    for i,mode in enumerate(motion.MODES):
        layout = saved['layouts'][mode]
        planes = saved['planesMm'].values()
        variants = results[mode] = {}
        for idx,(key,(up,back)) in enumerate(SHIFTS.items()):
            record = variants[key] = dict(upMm=up,backMm=back,
                rearEdgeMm=[round(p+back+layout['depthMm'],4) for p in (min(planes),max(planes))],
                centreRearMm={k:[round(p+back+d,4) for p in (min(planes),max(planes))]
                              for k,d in layout['centreBehindPlaneMm'].items()})
            for label,group in slots.items():
                record[label] = summarize(flags(data,group,idx,i),flags(data,group,0,i))
    require(pin==sources(),'Sources changed')
    return dict(sources=pin,referenceDrawings=len(REF)*len(motion.IDS),
                recordedDrawings=len(times)*len(motion.IDS),rawIndices=times,layouts=results,
                loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(result+'\n')
