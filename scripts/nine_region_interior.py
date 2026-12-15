"""Resolve only the bounding-box flags of the frozen ten-pose survey transfer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_region_transfer as study

ROOT,read,require=study.ROOT,study.read,study.require
OUTPUT='project/nine-region-interior.json'
DIRECT='project/nine-direct-field.json'
WORKER="""
const {run}=require('./scripts/nine_direct_field');
const {profiles,turns,grid,jobs}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const checks=jobs.map(([i,j,n,indices])=>{
  const r=run({...grid,profile:profiles[i],poses:[turns[j]],n,indices});
  if(r.poses!==1||r.tubes!==18||r.n!==n||JSON.stringify(indices)!==JSON.stringify(r.eligible))
    throw Error('Different tube or candidate coverage');
  return [r.inside,r.unresolved,r.counts];
});
process.stdout.write(JSON.stringify(checks));
"""


def status(flags):
    surface='surface' in flags
    guard='guardOnly' in flags and not surface
    inside=guard and 'inside' in flags
    unresolved=guard and not inside and 'unresolved' in flags
    clear=not (surface or inside or unresolved)
    return dict(surface=int(surface),guardOnly=int(guard),inside=int(inside),
                confirmedInterior=int(inside and 'confirmedInterior' in flags),
                unresolved=int(unresolved),released=int(guard and clear),clear=int(clear))


def indices(mask):
    cells=[]
    while mask:
        low=mask&-mask
        cells.append(low.bit_length()-1)
        mask^=low
    return cells


def sources():
    old=read(study.OUTPUT)
    require(study.sources()==old['sources'] and old['workerHash']==study.HASH,'Changed survey')
    direct=read(DIRECT)
    paths=(DIRECT,study.OUTPUT,study.REGION,'scripts/nine_region_interior.py',
           'scripts/nine_direct_field.js','desk/rig-model.js')
    pins={path:sha256((ROOT/path).read_bytes()).hexdigest() for path in paths}
    for k in paths[-2:]:
        require(pins[k]==direct['sources'][k],'Changed direct test '+k)
    return pins


def report(folder,turns):
    pins=sources()
    old=read(study.OUTPUT)
    region=read(study.REGION)
    pair=study.mirrored(region['cells'],region['dims'])
    data,prior,earlier=study.raw(folder,turns)
    require(study.summarize(data,prior,region)==old['rows'],'Different archived exclusions')
    _,first=next(study.batches())
    profiles=first['tasks'][:3]+earlier['tasks']
    require(first['tasks']==profiles[:len(first['tasks'])] and len(profiles)==len(data)
            and len(prior)==108 and len(study.POSES)==10 and
            old['poses']==[dict(clip=c,frame=f) for c,f in study.POSES],'Different drawing or pose')
    grid={k:region[k] for k in ('dims','originMm','stepMm')}
    jobs=[]
    flags=[]
    for i,frames in enumerate(data):
        row=[]
        for j,both in enumerate(frames):
            result=study.classify(pair,*both)
            row.append(result)
            if 'guardOnly' in result:
                for n,mesh in zip((28,56),both,strict=True):
                    candidate=(pair[0]|pair[1])&mesh['guard']
                    if candidate:
                        jobs.append([i,j,n,indices(candidate)])
        flags.append(row)
    args=dict(grid=grid,turns=first['turns'],profiles=profiles,jobs=jobs)
    checks=json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,text=True,
                      input=json.dumps(args,allow_nan=False),timeout=150))
    witnesses={}
    counts=dict(inside=0,outside=0,unresolved=0)
    tested=0
    for (i,j,n,cells),(inside,unsure,totals) in zip(jobs,checks,strict=True):
        require(set(inside+unsure)<=set(cells) and sum(totals.values())>=len(cells),'Unexpected query')
        tested+=len(cells)
        for key in counts:
            counts[key]+=totals[key]
        if inside:
            flags[i][j].add('inside')
            if witnesses.setdefault((i,j),set()).intersection(inside):
                flags[i][j].add('confirmedInterior')
            witnesses[i,j].update(inside)
        if unsure:
            flags[i][j].add('unresolved')
    for row in flags:
        row.append(set.union(*row))
    groups={'controls':range(3),'all':range(3,131),'prior':[i+3 for i in sorted(prior)]}
    results=[]
    for j,base in enumerate(old['rows']):
        checks=[status(row[j]) for row in flags]
        row=dict(pose=base['pose'])
        for group,ids in groups.items():
            total={k:sum(checks[i][k] for i in ids) for k in checks[0]}
            require(all(total[k]==base[group][k] for k in ('surface','guardOnly')) and
                    total['clear']==base[group]['clear']+total['released'],'Changed control')
            row[group]=dict(drawings=len(ids),**total)
        results.append(row)
    require(pins==sources(),'Changed input')
    result=dict(sources=pins,poses=old['poses'],cellsPerSide=old['cellsPerSide'],perSideL=old['perSideL'],
                meshFrames=len(jobs),cellTests=tested,tubeQueries=counts,rows=results,
                scope='Guard-only pairs of drawing and pose. Any surface hit still excludes a drawing. '
                      'Only ten poses were checked, with no further margin or geometry changes.',
                actualPacking=None,adjustmentVerified=None,loadedMotion=None,physicalFit=None)
    return result,checks[3:]


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('folder','turns','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh output path')
    result,_=report(args.folder,args.turns)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
    print(result['rows'][-1])
