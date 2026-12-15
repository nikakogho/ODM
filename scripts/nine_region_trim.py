"""Trim one fixed mirrored component using the 60-pose survey exclusions."""
import argparse
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import subprocess

from scripts import nine_region as field, nine_region_joint as joint

study,complete,direct=joint.study,joint.complete,joint.direct
ROOT,read,require=study.ROOT,study.read,study.require
OUTPUT='project/nine-region-trim.json'
DEMAND=338


def subset(region,exclude):
    dims=region['dims']
    nx,ny,_=dims
    left,right=study.mirrored(region['cells'],dims)
    require(not exclude&~(left|right),'Unexpected exclusion')
    blocked=((1<<prod(dims))-1)^(left|right)
    cells=field.largest(dims,blocked|exclude)
    require(cells,'No surviving region')
    removed=[]
    for x,y,z in region['cells']:
        offset=nx*(y+ny*z)
        if (exclude>>(offset+x)|exclude>>(offset+nx-1-x))&1:
            removed.append([x,y,z])
    grid={k:region[k] for k in ('dims','offsets','originMm','stepMm')}
    return dict(**grid,cells=cells,removedCells=removed,perSideL=len(cells)*grid['stepMm']**3/1e6,
                orphanCells=len(region['cells'])-len(removed)-len(cells))


def surfaces(ten,folder,region):
    left,right=study.mirrored(region['cells'],region['dims'])
    target=left|right
    collided=[]
    pooled=0
    profiles=[]
    turns=[]
    for start,path,source in ((0,ten,study),(10,folder,complete)):
        current=[]
        for group,args in source.batches():
            if group==0:
                turns.extend(args['turns'])
            batch=json.loads((path/f'{group}.json').read_bytes())
            require(batch['worker']==study.HASH and batch['digest']==joint.digest(args),'Changed replay')
            for p,row in zip(args['tasks'],batch['rows'],strict=True):
                i=len(current)
                current.append(p)
                frames=study.decode(row)
                require(len(frames)==len(args['turns']) and row.get('shape')==p.get('id'),'Changed order')
                for j,both in enumerate(frames,start):
                    by={k:(both[0][k]|both[1][k])&target for k in study.KINDS[:-1]}
                    hit=by['body']|by['ends']|by['gear']|by['harness']
                    if hit:
                        require(i>=3,'Unexpected control hit')
                        pooled|=hit
                        collided.append((i-3,j,by,[mesh['guard']&target for mesh in both]))
        require(len(current)==131 and (not start or current==profiles),'Missing survey')
        profiles=current
    require(len(turns)==60 and len({i for i,*_ in collided})==26,'Lost old exclusions')
    return pooled,collided,profiles[3:],turns


def solve(ten,folder):
    region=read(study.REGION)
    surface,hits,profiles,turns=surfaces(ten,folder,region)
    left,right=study.mirrored(region['cells'],region['dims'])
    # Remove each surface crossing and its reflection even on disconnected fragments.
    nx,ny,_=region['dims']
    admissible=0
    for x,y,z in region['cells']:
        base=nx*(y+ny*z)
        pair=(1<<(base+x))|(1<<(base+nx-1-x))
        if not pair&surface:
            admissible|=pair
    jobs=[]
    for i,j,by,guards in hits:
        for n,guard in zip((28,56),guards,strict=True):
            if guard&admissible:
                jobs.append([i,j,n,direct.indices(guard&admissible)])
    grid={k:region[k] for k in ('dims','stepMm','originMm')}
    args=dict(grid=grid,profiles=profiles,turns=turns,jobs=jobs)
    checks=json.loads(subprocess.check_output(['node','-e',direct.WORKER],cwd=ROOT,text=True,
                      input=json.dumps(args,allow_nan=False),timeout=120))
    counts=dict(inside=0,outside=0,unresolved=0)
    inside=ambiguous=0
    for (_,_,_,indices),(yes,maybe,totals) in zip(jobs,checks,strict=True):
        require(set(yes+maybe)<=set(indices) and sum(totals.values())>=len(indices),'Invalid check')
        for k in counts:
            counts[k]+=totals[k]
        inside|=sum(1<<i for i in yes)
        ambiguous|=sum(1<<i for i in maybe)
    require(not (inside|ambiguous)&~admissible,'Unexpected interior')
    shape=subset(region,surface|inside|ambiguous)
    details=dict(frames=len(hits),meshFrames=len(jobs),cellTests=sum(len(r[-1]) for r in jobs),
                 queries=counts,inside=inside.bit_count(),unresolved=(ambiguous&~inside).bit_count(),
                 leftSurface=(surface&left).bit_count(),rightSurface=(surface&right).bit_count())
    return shape,details,hits


def causes(hits,eligible,region,kept):
    """Count a drawing once per category and a cell once per mirrored pair."""
    nx,ny,_=region['dims']
    touched={}
    for i,j,by,_ in hits:
        if i not in eligible:
            continue
        for source,mask in by.items():
            for q in direct.indices(mask):
                x,y,z=q%nx,q//nx%ny,q//(nx*ny)
                cell=(min(x,nx-1-x),y,z)
                side='left' if x<nx//2 else 'right'
                half='outer' if cell[0]<nx//4 else 'inner'
                tags=(source,side,half,'all','pose'+str(j))
                for tag in tags:
                    touched.setdefault(tag,{}).setdefault(cell,set()).add(i)
    def group(key):
        cells=touched.get(key,{})
        ids=set().union(*cells.values())
        return dict(drawings=len(ids),pairs=len(cells))
    def limits(key):
        cells=touched.get(key,{})
        return [[min(axis),max(axis)] for axis in zip(*cells)]
    groups={k:group(k) for k in ('all','left','right','outer','inner',*study.KINDS[:-1])}
    require(not set(touched['all']).intersection(map(tuple,kept['cells'])),'Retained collision')
    poses=[dict(pose=j,**group('pose'+str(j))) for j in range(60)]
    heat=[len(touched['all'].get(tuple(p),())) for p in kept['removedCells']]
    return dict(groups=groups,cellRange=limits('all'),poses=poses,drawingsPerRemovedPair=heat)


def sources():
    files=(study.REGION,joint.OUTPUT,direct.OUTPUT,complete.OUTPUT,joint.stance.OUTPUT,
           'scripts/nine_region_trim.py','scripts/nine_region.py','scripts/nine_region_joint.py',
           'scripts/nine_region_interior.py','scripts/nine_direct_field.js','scripts/nine_region_complete.py',
           'scripts/nine_region_transfer.py')
    return {path:sha256((ROOT/path).read_bytes()).hexdigest() for path in files}


def report(ten,folder,turns,survey,cache):
    pins=sources()
    previous=read(joint.OUTPUT)
    ten_case=read(direct.OUTPUT)
    full=read(complete.OUTPUT)
    require(previous['sources']==joint.sources() and ten_case['sources']==direct.sources()
            and full['sources']==complete.sources(),'Changed earlier evidence')
    require(previous['poses']==full['poses']==complete.poses()
            and previous['poses'][:10]==ten_case['poses'],'Changed 60-pose schedule')
    require(all(x['inside']==x['unresolved']==0 and x['outside']>0
                for x in (previous['queries'],ten_case['tubeQueries'])),
            'Prior containment flags need individual rechecking')
    region=read(study.REGION)
    require(len(region['cells'])==881 and region['unknown'] and region['neighbors']==6,
            'Changed reference region')
    demand=[r for r in region['comparisons'] if r['carriedM']==10 and r['cellsPerSide']==DEMAND]
    require(len(demand)==2,'Changed 10 m comparisons')
    shape,details,hits=solve(ten,folder)
    prior,storage10,clear,standing,extra=joint.controls(ten,turns,survey,cache)
    geometry=clear-set.union(*extra.values())
    ids=set(range(128))
    old=ids-{i for i,*_ in hits}
    require(old==storage10 and len(geometry-old)==23,'Different storage exclusions')
    diagnosis=dict(all=causes(hits,ids,region,shape),
                   eligible=causes(hits,geometry,region,shape))
    require(details['frames']==sum(r['all']['surface'] for r in full['rows'][:-1])
            and [r['drawings'] for r in diagnosis['all']['poses']]==
                [r['all']['surface'] for r in full['rows'][:-1]],'Changed contact counts')
    rows={}
    for name,group in (('all',ids),('prior',prior)):
        before=previous['rows'][name]
        require(len(group&geometry)==before['geometry60'] and len(group&old)==before['storage60']
                and len(group&geometry&standing&old)==before['joint60'],'Lost earlier comparison')
        rows[name]=dict(drawings=len(group),geometry60=len(group&geometry),storage60=len(group),
                        previousJoint=before['joint60'],referenceJoint=len(group&geometry&standing),
                        recovered=len((group&geometry&standing)-old),matched60=len(group&geometry))
    require(pins==sources(),'Changed inputs')
    return dict(sources=pins,**shape,details=details,diagnosis=diagnosis,rows=rows,
                demandCells=DEMAND,roomCells=len(shape['cells'])-DEMAND,
                surveyPoses=len(full['poses']),cellsPerSide=len(shape['cells']),
                actualPacking=None,adjustmentVerified=None,loadedMotion=None,physicalFit=None,
                scope='One mirrored subset fitted to the same 128 drawings and 60 poses. '
                      'Reference standing retains the previous centre. No held-out survey or '
                      'additional margin around survey exclusions.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('ten','folder','turns','survey','cache','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result=report(args.ten,args.folder,args.turns,args.survey,args.cache)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
    print(result['rows'],result['details'],result['diagnosis']['eligible']['groups'])
