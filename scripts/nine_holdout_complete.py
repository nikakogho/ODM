"""Finish the 60-pose storage-only screen on the frozen independent drawings."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_trim_holdout as prior, nine_region_complete as earlier

ROOT,read,require,study = prior.ROOT,prior.read,prior.require,prior.study
OUTPUT = 'project/nine-holdout-complete.json'


def batches():
    profiles = prior.sample()
    a,b = earlier.trial.scheduled()
    step, = [r for r in read('project/rig-poses.json')['poses'] if r['id']=='right-step']
    poses = [step]+[r['pose'] for r in a+b]
    require(len(poses)==50 and len(profiles)==128,'Changed pose or profile count')
    for block in range(5):
        args = study.base.args_for('short',poses[block*10:block*10+10])
        for start in range(0,128,16):
            yield block,start,dict(args,tasks=profiles[start:start+16])


def generate(folder):
    folder.mkdir()
    for block in range(5):
        (folder/str(block)).mkdir()
    def one(job):
        block,start,args = job
        result = json.loads(subprocess.check_output(['node','-e',study.WORKER],cwd=ROOT,text=True,
                            input=json.dumps(args,allow_nan=False),timeout=240))
        with (folder/str(block)/f'{start}.json').open('x',encoding='utf8',newline='\n') as fp:
            json.dump(dict(worker=study.HASH,digest=study.replay.DIGEST(args),rows=result),fp,allow_nan=False)
        print(block,start,len(result),flush=True)
    with ThreadPoolExecutor(max_workers=4) as workers:
        list(workers.map(one,batches()))


def sources():
    pins = prior.sources()
    require(pins==read(prior.OUTPUT)['sources'] and earlier.sources()==read(earlier.OUTPUT)['sources'],
            'Changed geometry or pose controls')
    for name in (prior.OUTPUT,earlier.OUTPUT,'scripts/nine_region_complete.py',
                 'scripts/nine_holdout_complete.py','scripts/nine_turn_pair_cases.py','project/rig-poses.json'):
        pins[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    return pins


def union(rows,indices):
    return [[set.union(*(row[j][k] for j in indices)) for k in (0,1)] for row in rows]


def summarize(flags):
    require(len(flags)==128 and all(len(r)==60 and all(len(p)==2 for p in r) for r in flags),
            'Missing paired drawing or pose')
    def combine(name,indices):
        return prior.summarize(name,*zip(*union(flags,indices),strict=True))
    rows = [combine(j,[j]) for j in range(60)]
    rows.append(combine('all',range(60)))
    return (rows,combine('additional',range(10,60)),combine('original51',[0,*range(10,60)]),
            combine('all',range(10)))


def compare(folder,ten):
    require((ten/'selection.txt').read_text().strip()==prior.FROZEN,'Different cohort')
    old,new = read(study.REGION),read(prior.TRIM)
    grid = {k:old[k] for k in ('dims','originMm','stepMm')}
    require(all(v==new[k] for k,v in grid.items()) and old['offsets']==new['offsets'],'Different fields')
    pairs = [study.mirrored(r['cells'],r['dims']) for r in (old,new)]
    require(all(a!=b and not b&~a for a,b in zip(*pairs,strict=True)),'Not a strict subset')
    original = dict(prior.batches())
    jobs = [(ten,i,args) for i,args in original.items()]
    for block,i,args in batches():
        require(all(original[i][k]==args[k] for k in ('tasks','layout','tests')),'Changed survey order')
        jobs.append((folder/str(block),i,args))
    def one(job):
        path,i,args = job
        return prior.classify(path,(i,args),pairs,grid)
    flags = [[] for _ in range(128)]
    first,queries = Counter(),Counter()
    with ThreadPoolExecutor(max_workers=4) as workers:
        for (path,i,args),(items,totals) in zip(jobs,workers.map(one,jobs),strict=True):
            require(len(items)==16 and all(len(row)==11 for row in items),'Changed batch size')
            for j,item in enumerate(items,i):
                flags[j].extend(item[:10])
            if path==ten:
                first.update(totals)
            queries.update(totals)
    require(dict(first)==read(prior.OUTPUT)['queries'],'Different earlier direct checks')
    return flags,queries


def evaluate(folder,ten):
    pin = sources()
    old = read(prior.OUTPUT)
    poses = earlier.poses()
    require(old['poses']==poses[:10] and poses==read(earlier.OUTPUT)['poses'] and
            old['selectionDigest']==prior.FROZEN,'Incomplete schedule or different survey')
    flags,queries = compare(folder,ten)
    rows,additional,first,baseline = summarize(flags)
    require(rows[:10]+[baseline]==old['rows'],'Lost original control')
    require(all(row['paired']['newlyLost']==0 for row in rows),'Unexpected new exclusions')
    joint = union(flags,range(60))
    paired = {key:[bool(prior.direct.status(r[k])['clear']) for r in joint]
              for k,key in enumerate(('original','trimmed'))}
    require(all(sum(v)==rows[-1][key]['clear'] for key,v in paired.items()),'Different pairing')
    private = (json.dumps(paired,separators=(',',':'))+'\n').encode()
    require(pin==sources(),'Changed inputs')
    result = dict(sources=pin,poses=poses,drawings=128,selectionDigest=prior.FROZEN,
                  pairedHash=sha256(private).hexdigest(),workerHash=study.HASH,
                  directHash=sha256(prior.direct.WORKER.encode()).hexdigest(),
                  originalCells=old['originalCells'],trimmedCells=old['trimmedCells'],
                  rows=rows,additional=additional,original51=first,queries=queries,
                  scope='Same independent drawings, frozen regions and 60 distinct poses. '
                        'Direct checks for guard cells on every pose with no surface hit. '
                        'Storage only. No inference about balance or population fit.',
                  baseline=None,standingBalance=None,loadedMotion=None,physicalFit=None,actualPacking=None)
    return result,private


def report(folder,ten):
    return evaluate(folder,ten)[0]


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('folder','ten','output','paired'):
        parser.add_argument('--'+name,type=Path,required=name=='folder')
    args = parser.parse_args()
    if args.output is None:
        generate(args.folder)
    else:
        if args.output.exists() or not args.ten:
            parser.error('Supply the original ten-pose folder and a fresh output path')
        if args.paired and (args.paired.exists() or args.paired.resolve().parent!=args.folder.resolve()
                            or not args.paired.resolve().is_relative_to((ROOT/'tmp').resolve())):
            parser.error('Save private pairing only inside the local batch folder under tmp')
        result,private = evaluate(args.folder,args.ten)
        if args.paired:
            with args.paired.open('xb') as fp:
                fp.write(private)
        with args.output.open('x',encoding='utf8',newline='\n') as fp:
            json.dump(result,fp,allow_nan=False,indent=2)
            fp.write('\n')
