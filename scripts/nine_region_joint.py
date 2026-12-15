"""Match a single storage region, baseline contacts, and floor balance by drawing."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_region_complete as complete, nine_region_stance as stance

direct,study=stance.interior,complete.prior
ROOT,read,require=study.ROOT,study.read,study.require
survey,trial=study.survey,complete.trial
pair=stance.joint.pair
digest=study.replay.DIGEST
OUTPUT='project/nine-region-joint.json'


def baseline_inputs():
    groups=list(study.batches())
    profiles=[p for _,args in groups for p in args['tasks']][3:]
    args=groups[0][1]
    require(study.POSES[2]==('01_04',3818) and len(profiles)==128,'Changed extension')
    for i in range(0,128,44):
        yield i,dict(tasks=profiles[i:i+44],layout=args['layout'],turns=[args['turns'][2]])


def generate(folder):
    folder.mkdir()
    def run(job):
        start,args=job
        result=json.loads(subprocess.check_output(['node','-e',trial.WORKER],cwd=ROOT,text=True,
                          input=json.dumps(args,allow_nan=False),timeout=180))
        with (folder/f'{start}.json').open('x',encoding='utf8') as fp:
            json.dump(dict(digest=digest(args),worker=sha256(trial.WORKER.encode()).hexdigest(),
                           baseline=result),fp,allow_nan=False)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run,baseline_inputs()))


def additional(batch,folder,region):
    start,args=batch
    raw=json.loads((folder/f'{start}.json').read_bytes())
    require(raw['worker']==study.HASH and raw['digest']==digest(args),'Changed transfer')
    target=study.mirrored(region['cells'],region['dims'])
    flags,jobs=[],[]
    for i,(p,entry) in enumerate(zip(args['tasks'],raw['rows'],strict=True)):
        require(entry.get('shape')==p.get('id'),'Changed drawing order')
        drawing=[]
        for j,both in enumerate(study.decode(entry)):
            labels=study.classify(target,*both)
            drawing.append(labels)
            if 'guardOnly' in labels:
                for n,mesh in zip((28,56),both,strict=True):
                    cells=direct.indices((target[0]|target[1])&mesh['guard'])
                    if cells:
                        jobs.append([i,j,n,cells])
        require(len(drawing)==50,'Missing extra pose')
        flags.append(drawing)
    grid={k:region[k] for k in ('dims','originMm','stepMm')}
    setup=dict(grid=grid,turns=args['turns'],profiles=args['tasks'],jobs=jobs)
    checks=json.loads(subprocess.check_output(['node','-e',direct.WORKER],cwd=ROOT,text=True,
                      input=json.dumps(setup,allow_nan=False),timeout=180))
    counts=dict(inside=0,outside=0,unresolved=0)
    seen={}
    for (i,j,n,cells),(yes,maybe,totals) in zip(jobs,checks,strict=True):
        require(set(yes+maybe)<=set(cells) and sum(totals.values())>=len(cells),'Bad queries')
        for k in counts:
            counts[k]+=totals[k]
        if maybe:
            flags[i][j].add('unresolved')
        if yes:
            flags[i][j].add('inside')
            if seen.setdefault((i,j),set()).intersection(yes):
                flags[i][j].add('confirmedInterior')
            seen[i,j].update(yes)
    return dict(flags=[direct.status(set.union(*draw)) for draw in flags],counts=counts,
                tested=sum(len(job[-1]) for job in jobs),jobs=len(jobs))


def cache_key(batch,folder,region):
    start,args=batch
    return digest([sha256((folder/f'{start}.json').read_bytes()).hexdigest(),args,
                   direct.WORKER,study.HASH,region,sha256((ROOT/'scripts/nine_direct_field.js').read_bytes()).hexdigest()])


def replay_more(folder,cache):
    region=read(study.REGION)
    def run(batch):
        start=batch[0]
        target=cache/f'guards-{start}.json'
        key=cache_key(batch,folder,region)
        if target.exists():
            require(json.loads(target.read_bytes())['key']==key,'Changed partial cache')
            return
        result=additional(batch,folder,region)
        with target.open('x',encoding='utf8') as fp:
            json.dump(dict(key=key,result=result),fp,allow_nan=False)
        print(start,result['counts'],flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run,complete.batches()))


def extra_hits(survey_folder,cache,original,profiles,layout,ten):
    band,hand,extension=set(),set(),set()
    def inspect(start,rows,items,target):
        require(len(rows)==len(items),'Incomplete hand control')
        for i,row in enumerate(rows,start):
            require(row['plane']==original[i]['plane'],'Changed plane')
            for n in ('28','56'):
                require(len(row[n])==2 and row[n][0]==original[i][n][0],'Changed standing')
                chosen=row[n][1][trial.VARIANTS.index('right')]
                if pair.select(chosen) or chosen['hits']:
                    target.add(i)
    for start in (0,64):
        tasks=profiles[start+3:start+67]
        baseline=dict(tasks=tasks,layout=layout,turns=[None]*51+ten[3:])
        band.update(survey.baseline_hits(survey_folder,str(start),baseline,original[start:start+64]))
        raw=json.loads((survey_folder/'transfer'/f'{start}.json').read_bytes())
        req=dict(tasks=(profiles[:3] if not start else [])+tasks,layout=layout,turns=[ten[1]],
                 tests=read(study.replay.OUTPUT)['chosen'])
        require(raw['digest']==digest(req) and
                raw['worker']==sha256((study.previous.WORKER+trial.WORKER).encode()).hexdigest(),
                'Changed 3817 control')
        inspect(start,raw['baseline'],tasks,hand)
    require(len(band)==read(survey.OUTPUT)['extraHarness']['affected'] and
            len(hand)==read(study.previous.OUTPUT)['extraHarness']['affected'],'Changed baseline replay')
    for start in range(0,128,44):
        raw=json.loads((cache/f'{start}.json').read_bytes())
        req=dict(tasks=profiles[start+3:start+47],layout=layout,turns=[ten[2]])
        require(raw['digest']==digest(req) and raw['worker']==sha256(trial.WORKER.encode()).hexdigest(),
                'Changed 3818 control')
        inspect(start,raw['baseline'],req['tasks'],extension)
    return dict(band=band,hand3817=hand,hand3818=extension)


def controls(ten,turns,survey_folder,cache):
    sample,masks=pair.masks(turns)
    original,_=pair.load(turns)
    profiles=[r['profile'] for r in sample]
    old,prior,setup=study.raw(ten,turns)
    require(profiles==setup['tasks'] and len(prior)==108,'Different survey order')
    batches=list(complete.batches())
    tasks=[p for _,batch in batches for p in batch['tasks']]
    require(tasks[3:]==profiles,'Additional drawing order')
    first=next(study.batches())[1]
    require(first['tasks']==tasks[:len(first['tasks'])],'Changed controls')
    layout=first['layout']
    require(layout==batches[0][1]['layout']==trial.prior.rows.geometry('LBD',10),'Changed layout')
    extra=extra_hits(survey_folder,cache,original,tasks,layout,first['turns'])
    region=read(study.REGION)
    target=study.mirrored(region['cells'],region['dims'])
    old_rows=study.summarize(old,prior,region)
    verified=read(direct.OUTPUT)
    require(old_rows==read(study.OUTPUT)['rows'] and
            verified['tubeQueries']['inside']==verified['tubeQueries']['unresolved']==0,
            'Old direct findings require individual reconciliation')
    # Every non-surface case was clear in the verified ten poses.
    storage={i for i,row in enumerate(old[3:]) if not any(
             'surface' in study.classify(target,*frame) for frame in row)}
    ids=set(range(128))
    gear,harness=masks['all','right']
    clear=ids-gear-harness
    checked,frames=stance.controls()
    cases=[stance.score(sample,f) for f in frames]
    standing={i for i in ids if all(case[i][0]==60 for case in cases)}
    ref=read(stance.OUTPUT)
    require(ref['controls']==checked and ref['sources']==stance.sources(),'Changed floor analysis')
    for label,group in dict(all128=ids,prior108=prior,geometry=clear,storage=storage,
                            matched=clear&storage,priorMatched=prior&storage).items():
        row=ref['rows'][-1][label]
        require(row['drawings']==len(group) and row['pass60']==len(group&standing),
                'Changed floor intersection')
    return prior,storage,clear,standing,extra


def sources():
    paths=(complete.OUTPUT,direct.OUTPUT,stance.OUTPUT,study.OUTPUT,study.REGION,
           pair.OUTPUT,survey.OUTPUT,study.previous.OUTPUT,'scripts/nine_region_joint.py',
           'scripts/nine_region_interior.py','scripts/nine_region_stance.py',
           'scripts/nine_region_complete.py','scripts/nine_direct_field.js')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}


def report(folder,cache,ten,turns,survey_folder):
    pins=sources()
    prior,old,clear,standing,extra=controls(ten,turns,survey_folder,cache)
    archive=read(complete.OUTPUT)
    require(archive['sources']==complete.sources() and archive['poses']==complete.poses()
            and read(direct.OUTPUT)['sources']==direct.sources(),'Changed archive')
    region=read(study.REGION)
    flags=[]
    queries=dict(inside=0,outside=0,unresolved=0)
    tested=jobs=0
    for batch in complete.batches():
        raw=json.loads((cache/f'guards-{batch[0]}.json').read_bytes())
        require(raw['key']==cache_key(batch,folder,region),'Changed direct replay')
        row=raw['result']
        require(len(row['flags'])==len(batch[1]['tasks']),'Missing profile')
        flags.extend(row['flags'])
        for k in queries:
            queries[k]+=row['counts'][k]
        tested+=row['tested']
        jobs+=row['jobs']
    ids=set(range(128))
    groups={'all':ids,'prior':prior}
    extension={}
    for label,indices in dict(controls=range(3),all=range(3,131),prior=[i+3 for i in prior]).items():
        total={k:sum(flags[i][k] for i in indices) for k in flags[0]}
        ref=archive['additional'][label]
        require(all(total[k]==ref[k] for k in ('surface','guardOnly')) and
                total['clear']==ref['clear']+total['released'],'Changed transferred flag')
        extension[label]=dict(drawings=len(indices),**total)
    require(extension['controls']['clear']==3,'Lost synthetic controls')
    storage=old&{i for i,r in enumerate(flags[3:]) if r['clear']}
    geometry=clear-set.union(*extra.values())
    rows={}
    for key,group in groups.items():
        rows[key]=dict(drawings=len(group),storage10=len(group&old),storage60=len(group&storage),
                       geometry51=len(group&clear),geometry60=len(group&geometry),standing=len(group&standing),
                       previousJoint=len(group&clear&old&standing),matched60=len(group&geometry&storage),
                       joint60=len(group&geometry&storage&standing),missGeometry=len(group-geometry),
                       missStorage=len(group&geometry-storage),missStanding=len(group&geometry&storage-standing))
    require(pins==sources(),'Changed sources')
    return dict(sources=pins,poses=archive['poses'],additional=extension,queries=queries,
                cellTests=tested,meshFrames=jobs,rows=rows,extra={k:len(v) for k,v in extra.items()},
                scope='The same drawing and gear plane throughout 60 poses. Fixed storage region, '
                      'right-hip variant and four floor ledger cases. No motion loads for survey drawings.',
                actualPacking=None,adjustmentVerified=None,physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('folder','cache','ten','turns','survey','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--generate',action='store_true')
    args=parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh output path')
    if args.generate:
        generate(args.cache)
        replay_more(args.folder,args.cache)
    result=report(args.folder,args.cache,args.ten,args.turns,args.survey)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
    print(result['rows'],result['queries'],result['additional'])
