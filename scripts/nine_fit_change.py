"""Frozen development-only bilateral upper-edge comparison in the right-hip scene."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_chest_turn_cases as pilot, nine_region_joint as previous

ROOT,read,require=pilot.ROOT,pilot.read,pilot.require
OUTPUT='project/nine-fit-change.json'
REGION='project/nine-region-trim.json'
DROP=3.9375
WORKER=pilot.WORKER.split('   return [measure(original)')[0].replace(
    'const {tasks,turns,layout}', 'const {tasks,turns,layout,topMm}').replace(
    'const out={joins:0','const out={verticalGapMm:Infinity,joins:0')+(ROOT/'scripts/nine_fit_change.js').read_text()
HASH=sha256(WORKER.encode()).hexdigest()


def settings(turns):
    raw,digest=pilot.pair.load(turns)
    require(digest==read(pilot.pair.OUTPUT)['rawHash'],'Changed original turns')
    initial=pilot.pilots(raw)
    require(len(initial)==5 and pilot.SHIFT==2.625,'Lost earlier pilots')
    _,a=next(previous.study.batches())
    _,b=next(previous.complete.batches())
    require(a['layout']==b['layout'] and a['turns'][0] is None,'Changed layout')
    sample=pilot.pair.cases.prior.sample()
    region=read(REGION)
    top=region['originMm'][1]+region['stepMm']*(region['offsets'][1]+1+max(c[1] for c in region['cells']))
    tasks=[dict(p=row['profile'],drop=DROP) for row in sample]
    shared=dict(layout=a['layout'],turns=a['turns'][1:]+b['turns'],topMm=top)
    require(len(tasks)==128 and len(shared['turns'])==59,'Changed schedule')
    return initial,tasks,shared


def contacts(state):
    return set(state['labels']+state['gear'])


def generate(folder,turns):
    initial,tasks,shared=settings(turns)
    folder.mkdir()
    def run(ids):
        args=dict(tasks=[tasks[i] for i in ids],**shared)
        batch=json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,text=True,
                         input=json.dumps(args,allow_nan=False),timeout=240))
        removed=added=0
        for i,row in zip(ids,batch,strict=True):
            key=previous.digest([HASH,tasks[i],shared])
            with (folder/f'{i}.json').open('x',encoding='utf8') as fp:
                json.dump(dict(key=key,row=row),fp,allow_nan=False)
            if row['verticalGapMm']<=0:
                added+=1
            for mesh in ('28','56'):
                for old,prior,new in row[mesh]:
                    added+=len(contacts(new)-contacts(old))
                    removed+=len(contacts(old)-contacts(new))
        return removed,added
    removed,added=run(initial)
    print('Pilot mesh contacts removed and added',removed,added,flush=True)
    if added or not removed:
        return
    rest=[i for i in range(128) if i not in initial]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for start in range(0,len(rest),24):
            tasks_now=[rest[i:min(i+8,start+24)] for i in range(start,min(start+24,len(rest)),8)]
            outcomes=list(pool.map(run,tasks_now))
            print(start+sum(map(len,tasks_now)),outcomes,flush=True)
            if any(b for _,b in outcomes):
                break


def sources():
    paths=(REGION,previous.OUTPUT,'project/nine-trim-stance.json','project/nine-chest-turn.json',
           pilot.pair.OUTPUT,'scripts/nine_contact_groups.py','scripts/nine_fit_change.py',
           'scripts/nine_fit_change.js','scripts/nine_chest_turn_cases.py','scripts/nine_chest_turn.py',
           'scripts/nine_trim_stance.py','scripts/nine_region_joint.py','scripts/nine_turn_pair_cases.py')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}


def report(folder,turns,survey,cache,chest):
    from scripts import nine_contact_groups as groups, nine_chest_turn as reference
    pins=sources()
    initial,tasks,shared=settings(turns)
    original,_=pilot.pair.load(turns)
    old,key,valid=reference.load(chest,original)
    control=read(reference.OUTPUT)
    require(key==control['rawHash'] and valid and control['complete'],'Changed pilot references')
    ids={int(p.stem) for p in folder.glob('[0-9]*.json')}
    require(set(initial)<=ids<=set(range(128)),'Lost initial controls')
    records=[]
    variants=[{n:set() for n in ('28','56')} for _ in range(3)]
    for i in sorted(ids):
        raw=json.loads((folder/f'{i}.json').read_bytes())
        require(raw['key']==previous.digest([HASH,tasks[i],shared]),'Changed inputs')
        row=raw['row']
        records.append(row)
        require(row['minCos']>0 and row['joins']<=1e-8,'Changed joins or collapsed triangles')
        for n in ('28','56'):
            require(len(row[n])==60,'Missing pose')
            for j,states in enumerate(row[n]):
                if j==0 or j>=10:
                    k=j-9 if j else 0
                    require(states[:2]==old[i][n][k],'Changed original chest or comparison')
                else:
                    require(not contacts(states[0]),'Changed nine added controls')
                for masks,state in zip(variants,states,strict=True):
                    masks[n].update((i,j,label) for label in contacts(state))
    gap=min(row['verticalGapMm'] for row in records)
    union=[set.union(*v.values()) for v in variants]
    flag=any(v[n]-variants[0][n] for v in variants[1:] for n in v)
    complete=len(records)==128 and gap>0 and not flag
    stop=None if complete else ('unstated storage clearance' if gap<=0 else
                                'new mesh contact' if flag else 'partial sample')
    rows=[]
    if complete:
        flags,eligible=groups.development(turns,survey,cache)
        baseline={i for i in eligible if not flags[i]}
        affected={i for i,j,label in union[0]}
        require(affected=={i for i,row in enumerate(flags) if any('Chest' in v for v in row)},
                'Changed chest intersection')
        blocked={i for i,row in enumerate(flags) if any('Chest' not in label for label in row)}
    def change(before,after):
        return dict(events=len(after),added=len(after-before),removed=len(before-after))
    for k,drop in enumerate((0,pilot.SHIFT,DROP)):
        masks=variants[k]
        by_mesh={n:change(variants[0][n],events) for n,events in masks.items()}
        negatives={i for i,j,label in union[k]}
        data=dict(geometryClear=None,joint=None,gained=None,lost=None)
        if complete:
            clear=ids-blocked-negatives
            passes=clear&eligible
            data=dict(geometryClear=len(clear),joint=len(passes),
                      gained=len(passes-baseline),lost=len(baseline-passes))
        rows.append(dict(drop=drop,byMesh=by_mesh,**change(union[0],union[k]),
                         affected=len(negatives),**data))
    require(pins==sources(),'Changed evidence')
    return dict(sources=pins,workerHash=HASH,pilot=len(initial),tested=len(records),poses=60,
                complete=complete,stop=stop,rows=rows,minCos=min(r['minCos'] for r in records),
                maxEdge=max(r['maxEdge'] for r in records),verticalGapMm=gap,
                maxAreaChange=max(r['maxAreaChange'] for r in records),joins=max(r['joins'] for r in records),
                physicalFit=None,actualPacking=None,loadedMotion=None,materialResponse=None,
                adjustmentVerified=None,
                scope='Development group only. One fixed bilateral drop at all poses and wearer masses. '
                      'Unchanged non-chest flags and static ledger. Gap compares vertical ranges only.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('folder','turns','survey','cache','chest','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--generate',action='store_true')
    args=parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    if args.generate:
        generate(args.folder,args.turns)
    result=report(args.folder,args.turns,args.survey,args.cache,args.chest)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
    print(result['rows'])
