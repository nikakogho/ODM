"""Match the frozen right-hip drawing to the independent 60-pose sample."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_region_joint as earlier, nine_trim_holdout as hold

ROOT,read,require=hold.ROOT,hold.read,hold.require
OUTPUT='project/nine-holdout-joint.json'
trial=earlier.trial
WORKER=trial.WORKER.split('   const original=together.measure')[0]+(ROOT/'scripts/nine_holdout_joint.js').read_text()
HASH=sha256(WORKER.encode()).hexdigest()


def batches():
    profiles=hold.sample()
    _,first=next(hold.study.batches())
    _,rest=next(earlier.complete.batches())
    turns=first['turns']+rest['turns']
    require(len(turns)==60 and turns[0] is None and first['layout']==rest['layout'],'Changed schedule')
    for start in range(0,128,4):
        yield start,dict(tasks=profiles[start:start+4],turns=turns[1:],layout=first['layout'])


def run(args):
    return json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,text=True,
                      input=json.dumps(args,allow_nan=False),timeout=350))


def generate(folder):
    folder.mkdir()
    def one(job):
        start,args=job
        baseline=run(args)
        with (folder/f'{start}.json').open('x',encoding='utf8') as fp:
            json.dump(dict(worker=HASH,digest=earlier.digest(args),baseline=baseline),fp,allow_nan=False)
        print(start,flush=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(one,batches()))


def count(gear,harness):
    pair=earlier.pair
    g,h=pair.ids(gear),pair.ids(harness)
    return dict(drawings=128,gear=len(g),harness=len(h),both=len(g&h),geometryClear=128-len(g|h),
                gearLabels=pair.details(gear),harnessLabels=pair.details(harness))


def combine(geometry,storage,scores):
    ids=set(range(128))
    require(geometry<=ids and storage['original']<=storage['trimmed']<=ids,'Changed populations')
    passing=[]
    rows=[]
    for design in ('original','trimmed'):
        require(len(scores[design])==len(ids),'Missing standing records')
        standing={i for i in ids if scores[design][i][0]==60}
        store=storage[design]
        matched=geometry&store
        hits=matched&standing
        passing.append(hits)
        rows.append(dict(case=design,storage60=len(store),geometry60=len(geometry),
                         standing=len(standing),matched60=len(matched),joint60=len(hits),
                         missGeometry=len(ids-geometry),missStorage=len(geometry-store),
                         missStanding=len(matched-standing),withoutGeometry=len(standing&store)))
    old,new=passing
    return dict(rows=rows,retained=len(old&new),lost=len(old-new),gained=len(new-old))


def classifications(folder,inputs,sample):
    gear,harness=set(),set()
    for start,args in inputs:
        raw=json.loads((folder/f'{start}.json').read_bytes())
        require(raw['worker']==HASH and raw['digest']==earlier.digest(args),'Wrong baseline batch')
        for i,(p,r) in enumerate(zip(args['tasks'],raw['baseline'],strict=True),start):
            require(sample[i]['profile']==p and r['plane']==sample[i]['planeMm'] and
                    r['minCos']>0 and r['maxEdge']>=0 and r['maxAreaChange']>=0,'Changed geometry')
            for n in ('28','56'):
                require(len(r[n])==60,'Incomplete pose coverage')
                for j,entry in enumerate(r[n]):
                    gear.update((i,j,label) for label in entry['hits'])
                    harness.update((i,j,label) for label in earlier.pair.select(entry))
    keep=set(range(128))-earlier.pair.ids(gear)-earlier.pair.ids(harness)
    first=[{e for e in events if e[1]==0 or e[1]>=10} for events in (gear,harness)]
    extra=[{e for e in events if 1<=e[1]<10} for events in (gear,harness)]
    return keep,dict(baseline=count(gear,harness),original51=count(*first),additional9=count(*extra))


def verify(turns,inputs):
    """Cross-check the shorter worker on positive development cases, never select by holdout."""
    original,dig=earlier.pair.load(turns)
    previous=read(earlier.pair.OUTPUT)
    require(dig==previous['rawHash'] and previous['sources']==earlier.pair.sources(),'Changed turn evidence')
    sample=trial.prior.sample()
    k=trial.VARIANTS.index('right')
    # One drawing and pose for every distinct original positive label, and standing.
    chosen={}
    for i,r in enumerate(original):
        for n in ('28','56'):
            for j,pose in enumerate(r[n]):
                for label in sorted(earlier.pair.select(pose[k])|set(pose[k]['hits'])):
                    chosen.setdefault(label,(i,j))
    chosen=set(chosen.values())|{(0,0)}
    require(len(chosen)>1,'Lost positive controls')
    args=inputs[0][1]
    checks=0
    for i in sorted({i for i,_ in chosen}):
        poses=[0]+sorted(j for index,j in chosen if index==i and j)
        # Worker prepends standing and our additional nine poses precede step and turns.
        selected=[args['turns'][j+8] for j in poses[1:]]
        row,=run(dict(tasks=[sample[i]['profile']],turns=selected,layout=args['layout']))
        require(row['plane']==original[i]['plane'],'Lost equipment control')
        for n in ('28','56'):
            for state,j in zip(row[n],poses,strict=True):
                old=original[i][n][j][k]
                require(all(sorted(state[t])==sorted(old[t]) for t in ('labels','hits')) and
                        state['L']==old['L'] and state['R']==old['R'],'Lost baseline positive control')
                checks+=1
    reference,=[r for r in previous['rows'] if r['sample']=='pooled' and r['group']=='all'
                and r['variant']=='right']
    labels=previous['pairs']['all']['right']
    require(reference['geometryClear']==read(earlier.OUTPUT)['rows']['all']['geometry51'],
            'Different earlier geometry')
    return checks,dict(geometryClear=reference['geometryClear'],gear=reference['gear'],
                       harness=reference['harness'],gearLabels=labels['gear'],harnessLabels=labels['harness'])


def sources():
    from scripts import nine_holdout_complete as store, nine_holdout_stance as stance
    keys=(hold.OUTPUT,store.OUTPUT,stance.OUTPUT,earlier.OUTPUT,earlier.pair.OUTPUT,
          'scripts/nine_turn_pair_cases.py','scripts/nine_turn_pair.py','scripts/nine_bands_together.js',
          'scripts/nine_holdout_complete.py','scripts/nine_holdout_stance.py','scripts/nine_trim_holdout.py',
          'scripts/nine_holdout_joint.py','scripts/nine_holdout_joint.js')
    return {path:sha256((ROOT/path).read_bytes()).hexdigest() for path in keys}


def prepare(ten,paired):
    from scripts import nine_holdout_complete as store, nine_holdout_stance as stance
    pin=sources()
    original=read(earlier.OUTPUT)
    archive=read(store.OUTPUT)
    previous=read(stance.OUTPUT)
    require(archive['sources']==store.sources() and previous['sources']==stance.sources()
            and original['sources']==earlier.sources(),'Unmatched controls')
    require(archive['selectionDigest']==hold.FROZEN and archive['drawings']==128 and
            archive['poses']==original['poses']==earlier.complete.poses(),'Changed ordered poses')
    raw=paired.read_bytes()
    require(sha256(raw).hexdigest()==archive['pairedHash'],'Wrong storage masks')
    masks=json.loads(raw)
    sample,part,scores=stance.evaluate(ten)
    require(all(previous[k]==v for k,v in stance.combine(part,scores).items()),'Changed floor comparison')
    storage={}
    for name in stance.DESIGNS:
        values=masks[name]
        require(len(values)==128 and all(type(v) is bool for v in values),'Invalid paired storage masks')
        storage[name]={i for i,v in enumerate(values) if v}
        require(storage[name]<=part[name] and len(storage[name])==archive['rows'][-1][name]['clear'],
                'Unexpected storage classification')
    inputs=list(batches())
    require(len(inputs)==32 and [p for _,args in inputs for p in args['tasks']]==
            [r['profile'] for r in sample],'Changed profile order')
    return inputs,sample,storage,scores,pin


def report(folder,turns,context):
    from scripts import nine_holdout_stance as stance
    inputs,sample,storage,scores,pins=context
    controls,reference=verify(turns,inputs)
    geometry,analysis=classifications(folder,inputs,sample)
    joint=combine(geometry,storage,scores)
    floor=read(stance.OUTPUT)
    require(sources()==pins,'Changed matched evidence')
    return dict(sources=pins,workerHash=HASH,selectionDigest=hold.FROZEN,
                poses=read(earlier.OUTPUT)['poses'],drawings=len(sample),controlMeshPoses=controls,
                reference51=reference,wearerKg=floor['wearerKg'],gearKg=floor['gearKg'],
                **analysis,**joint,physicalFit=None,actualPacking=None,loadedMotion=None,
                adjustmentVerified=None,
                scope='Same independent 128 drawings on 60 selected poses. Static checks are separate '
                      'from geometry. No adjustment tuning or claims about the full recordings.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('folder','turns','ten','paired','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--generate',action='store_true')
    args=parser.parse_args()
    if args.output.exists():
        parser.error('Use a new output path')
    if args.generate:
        generate(args.folder)
    result=report(args.folder,args.turns,prepare(args.ten,args.paired))
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
    print(result['rows'],result['baseline'])
