"""Complete the unchanged region check across the original step and turns."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_region_transfer as prior

ROOT,read,require = prior.ROOT,prior.read,prior.require
OUTPUT = 'project/nine-region-complete.json'
trial = prior.survey.audit.joint.pair.cases
BLOCK = 11


def batches():
    a,b = trial.scheduled()
    step, = [r for r in read('project/rig-poses.json')['poses'] if r['id']=='right-step']
    args = prior.base.args_for('short',[step]+[r['pose'] for r in a+b])
    profiles = [prior.base.args_for(name,[])['tasks'][0] for name in prior.replay.SHAPES]
    profiles.extend(r['profile'] for r in trial.prior.sample())
    require(len(profiles)==131 and len(args['turns'])==50,'Changed drawings or poses')
    for i in range(0,len(profiles),BLOCK):
        yield i,dict(args,tasks=profiles[i:i+BLOCK])


def generate(folder):
    folder.mkdir()
    def run(item):
        i,args = item
        result = json.loads(subprocess.check_output(['node','-e',prior.WORKER],cwd=ROOT,timeout=300,
                            input=json.dumps(args,allow_nan=False),text=True))
        with (folder/f'{i}.json').open('x',encoding='utf8',newline='\n') as fp:
            json.dump(dict(digest=prior.replay.DIGEST(args),worker=prior.HASH,rows=result),fp,allow_nan=False)
        print(i,len(result),flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,batches()))


def raw(folder):
    data = []
    for i,args in batches():
        batch = json.loads((folder/f'{i}.json').read_bytes())
        require(batch['worker']==prior.HASH and batch['digest']==prior.replay.DIGEST(args),
                'Changed replay inputs')
        for p,row in zip(args['tasks'],batch['rows'],strict=True):
            require(row.get('shape')==p.get('id') and set(row['byMesh'])=={'28','56'},'Changed drawing')
            frames = prior.decode(row)
            require(len(frames)==50,'Missing step or turn')
            data.append(frames)
    require(len(data)==131,'Lost survey or control')
    return data


def poses():
    scheduled,_ = prior.base.transfer.sample.scheduled()
    groups = [r for name in ('left-turn','right-turn') for kind,r in scheduled
              if kind=='turn' and r['group']==name]
    a,b = trial.scheduled()
    require([r['pose'] for r in groups]==[r['pose'] for r in a+b],'Changed turn schedule')
    keys = prior.POSES+[('synthetic',1)]+[(r['clip'],r['index']) for r in groups]
    require(len(set(keys))==len(keys)==60,'Repeated or missing poses')
    return [dict(clip=c,frame=f) for c,f in keys]


def summarize(old,new,good,region):
    pair = prior.mirrored(region['cells'],region['dims'])
    labels = [[prior.classify(pair,*frame) for frame in a+b] for a,b in zip(old,new,strict=True)]
    require(len(labels)==131 and len(good)==108 and all(len(row)==60 for row in labels),
            'Missing data')
    def combine(name,indices):
        hits = [prior.combined([row[j] for j in indices]) for row in labels]
        return dict(pose=name,controls=prior.count(hits[:3]),all=prior.count(hits[3:]),
                    prior=prior.count([hits[3+i] for i in good]))
    rows = [combine(i,[i]) for i in range(60)]
    rows.append(combine('all',range(60)))
    additional = combine('additional',range(10,60))
    first = combine('original51',[0,*range(10,60)])
    baseline = combine('all',range(10))
    return rows,additional,first,baseline


def sources():
    old = read(prior.OUTPUT)
    require(old['sources']==prior.sources() and old['workerHash']==prior.HASH,'Stale ten-pose check')
    paths = [prior.OUTPUT,prior.REGION,prior.survey.audit.joint.pair.OUTPUT,'project/rig-poses.json',
             'scripts/nine_region_complete.py','scripts/nine_region_transfer.py','scripts/nine_region_transfer.js',
             'scripts/nine_pose_holdout.py','scripts/nine_turn_pair_cases.py','scripts/nine_lower_map.js']
    return {path:sha256((ROOT/path).read_bytes()).hexdigest() for path in paths}


def report(folder,ten,turns):
    pins = sources()
    previous = read(prior.OUTPUT)
    region = read(prior.REGION)
    keys = poses()
    require(keys[:10]==previous['poses'],'Different earlier pose order')
    old,good,_ = prior.raw(ten,turns)
    new = raw(folder)
    rows,additional,first,baseline = summarize(old,new,good,region)
    require(rows[:10]+[baseline]==previous['rows'],'Lost ten-pose controls')
    require(rows[-1]['controls']['surface']==0,'Reference drawing intersection')
    require(pins==sources(),'Inputs changed')
    return dict(sources=pins,poses=keys,workerHash=prior.HASH,
                perSideL=region['perSideL'],cellsPerSide=len(region['cells']),
                rows=rows,additional=additional,original51=first,
                scope='The same storage region in 60 distinct poses. First ten from the earlier check. '
                      'The 50 new poses are the right step and 49 recorded turns. Counts are per drawing. '
                      'Matching cell and class in the same pose on both meshes confirm a surface flag. '
                      'Guard flags alone do not establish containment.',
                adjustmentVerified=None,physicalFit=None,actualPacking=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('folder','ten','turns','output'):
        parser.add_argument('--'+name,type=Path,required=name=='folder')
    args = parser.parse_args()
    if args.output is None:
        generate(args.folder)
    else:
        if args.output.exists() or not args.ten or not args.turns:
            parser.error('Use original ten-pose and turn folders and a fresh output path')
        result = report(args.folder,args.ten,args.turns)
        with args.output.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(result,stream,allow_nan=False,indent=2)
            stream.write('\n')
