"""Resolve possible whole-cell interior occupancy on the retained #624 surface field."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from math import prod
from pathlib import Path
import json
import subprocess

from scripts import nine_band_replay as replay

ROOT,read,require = replay.ROOT,replay.read,replay.require
INPUT = 'project/nine-free-frames.json'
OUTPUT = 'project/nine-direct-field.json'
JS = 'scripts/nine_direct_field.js'
SHAPES = ('short','middle','tall')
JOBS = [(name,n) for name in SHAPES for n in (28,56)]


def inputs():
    source=read(INPUT)
    _,rows,_=replay.setup()
    poses=[r['pose'] for r in replay.earlier(rows)+rows]
    require(len(poses)==source['gridPoses']==7912 and
            replay.DIGEST([[r['clip'],r['frame']] for r in rows])==source['omittedHash'],'Different poses')
    old,surface=(int(source[k],16) for k in ('blockedHex','surfaceHex'))
    indices=[i for i in range(prod(source['dims'])) if (old^surface)>>i&1]
    require(not surface&~old and len(indices)==3244,'Changed candidates')
    profiles={p['id']:p for p in read('project/rig-profiles.json')['profiles']}
    grid=dict(dims=source['dims'],originMm=read('project/nine-band-pair.json')['originMm'],
              stepMm=source['stepMm'],indices=indices)
    pose_hash=replay.DIGEST(poses)
    worker=sha256((ROOT/JS).read_bytes()).hexdigest()
    for shape,n in JOBS:
        args=dict(profile=profiles[shape],n=n,**grid)
        key=replay.DIGEST([worker,pose_hash,args])
        yield f'{shape}-{n}.json',key,dict(poses=poses,**args)


def generate(folder):
    folder.mkdir()
    def job(record):
        name,key,args=record
        result=json.loads(subprocess.check_output(['node',JS],cwd=ROOT,text=True,
                          input=json.dumps(args,allow_nan=False),timeout=420))
        (folder/name).write_text(json.dumps(dict(key=key,result=result)),encoding='utf8')
        print(name,result['tubes'],result['counts'],len(result['eligible']),flush=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(job,inputs()))


def sources():
    pins=dict(read(INPUT)['sources'])
    for k,v in pins.items():
        require(sha256((ROOT/k).read_bytes()).hexdigest()==v,'Changed input '+k)
    for k in (INPUT,JS,'scripts/nine_direct_field.py','desk/rig-model.js',
              'project/rig-profiles.json','project/rig-poses.json'):
        pins[k]=sha256((ROOT/k).read_bytes()).hexdigest()
    return pins


def report(folder):
    pins=sources()
    source=read(INPUT)
    base=read('project/nine-band-pair.json')
    require(sha256(replay.prior.base.WORKER.encode()).hexdigest()==source['worker'],'Changed surface worker')
    old,surface=(int(source[k],16) for k in ('blockedHex','surfaceHex'))
    maybe=old^surface
    dims=source['dims']
    require(dims==base['dims'] and source['stepMm']==base['stepMm'],'Different grid')
    rows=[]
    sets={name:{k:set() for k in ('eligible','inside','unresolved')} for name in SHAPES}
    for (shape,n),(name,key,args) in zip(JOBS,inputs(),strict=True):
        raw=json.loads((folder/name).read_bytes())
        r=raw['result']
        require(raw['key']==key and r['shape']==shape and r['n']==n,'Wrong worker or input')
        require(r['poses']==len(args['poses']) and r['tubes']==18*r['poses'],'Incomplete worker')
        counts=r['counts']
        require(set(counts)=={'inside','outside','unresolved'} and
                all(type(v) is int and v>=0 for v in counts.values()),'Malformed counts')
        masks=sets[shape]
        for k,acc in masks.items():
            indices=r[k]
            require(indices==sorted(set(indices)) and
                    all(type(i) is int and i in range(prod(dims)) for i in indices),'Malformed cells')
            require(set(indices)<=set(r['eligible']) and
                    len(indices)<=(counts[k] if k in counts else sum(counts.values())),'Counts disagree')
            acc.update(indices)
        rows.append(dict(**{k:r[k] for k in ('shape','n','poses','tubes','counts')},
                         **{k:len(r[k]) for k in masks},key=key))

    def mask(indices):
        return sum(1<<i for i in indices)

    by_shape={}
    eligible=inside=ambiguous=0
    for shape,groups in sets.items():
        earlier=int(base['individual'][shape],16)
        later=int(source['additions'][shape]['blockedHex'],16)
        hit,yes,unsure=(mask(groups[k]) for k in ('eligible','inside','unresolved'))
        require(hit==((earlier|later)&maybe),'Missing old guard '+shape)
        by_shape[shape]=dict(eligible=hit.bit_count(),inside=yes.bit_count(),
                             unresolved=(unsure&~yes).bit_count(),both=(unsure&yes).bit_count(),
                             outsideOnly=(hit&~(yes|unsure)).bit_count())
        eligible|=hit
        inside|=yes
        ambiguous|=unsure
    require(eligible==maybe,'Did not revisit all previous candidate cells')
    unresolved=ambiguous&~inside
    blocked=surface|inside|unresolved
    summary=dict(surface=surface.bit_count(),candidates=maybe.bit_count(),
                 inside=inside.bit_count(),unresolved=unresolved.bit_count(),
                 both=(inside&ambiguous).bit_count(),blocked=blocked.bit_count(),
                 released=(old&~blocked).bit_count(),open=prod(dims)-blocked.bit_count())
    return dict(sources=pins,gridPoses=source['gridPoses'],dims=dims,stepMm=source['stepMm'],
                originMm=base['originMm'],priorBlockedHex=source['blockedHex'],
                surfaceHex=source['surfaceHex'],insideHex=format(inside,'x'),
                unresolvedHex=format(unresolved,'x'),blockedHex=format(blocked,'x'),
                rows=rows,byShape=by_shape,summary=summary,
                physicalFit=None,actualPacking=None,loadedMotion=None,
                scope='Only surface-free cells previously excluded by the whole-cell body guard. '
                      'Capped tube parity for 7910 recorded frames and two synthetic poses. '
                      'Ambiguity stays excluded. No continuous motion, wall thickness or access.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--generate',action='store_true')
    args=parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh output path')
    if args.generate:
        generate(args.folder)
    result=report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
    print(result['summary'],result['byShape'])
