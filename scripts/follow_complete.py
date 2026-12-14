"""Audit all complete times under fitted panel movement and compare the two sampling masks."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import panel_follow as prior

ROOT = prior.ROOT
run = prior.run


def hashes():
    files = ('project/panel-follow.json','scripts/follow_complete.py')
    return {**prior.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def compute():
    before = hashes()
    _,frames = run.run.frames()
    ids = [p['id'] for p in json.loads(run.run.original.PROFILES.read_bytes())['profiles']]
    if len(ids)!=13 or len(frames)!=7910:
        raise ValueError('Selection changed')

    def batch(task):
        n,key,start = task
        subset = [v for _,_,v in frames[start:start+1200]]
        payload = json.dumps(dict(n=n,id=key,frames=subset),allow_nan=False)
        result = subprocess.run(['node',str(run.JS)],input=payload,text=True,capture_output=True,
                                check=True,timeout=480)
        out = json.loads(result.stdout)
        if len(out)!=len(subset):
            raise ValueError('Incomplete batch')
        return out

    grids = {}
    for n in run.run.GRIDS:
        tasks = [(n,k,i) for k in ids for i in range(0,len(frames),1200)]
        with ThreadPoolExecutor(max_workers=13) as pool:
            grids[str(n)] = [row for chunk in pool.map(batch,tasks) for row in chunk]
        print('Motion',n,flush=True)
    if before!=hashes():
        raise ValueError('Sources changed')
    return before,[(c,i) for c,i,_ in frames]*len(ids),grids


def evaluate(rows):
    table = prior.summarize_groups([rows])
    for key in prior.KEYS:
        hits = [r[key]['hits'] for r in rows if r[key]['hits']]
        table[key]['cases']['13'] = prior.rise.measure(hits,13)
    return dict(scores=prior.motion(rows),overlap=table)


def summarize(data):
    before,tags,grids = data
    study = json.loads((ROOT/'project/panel-follow.json').read_bytes())
    if before!=hashes() or study['sources']!=prior.hashes() or set(grids)!={'28','56'}:
        raise ValueError('Changed study inputs')
    out = dict(sources=before,grids={})
    for n,rows in grids.items():
        if len(rows)!=102830 or len(tags)!=len(rows):
            raise ValueError('Missing replay')
        old = study['recorded'][n]
        for key,stats,pick in [('sample','schedule',lambda c,i:i%12==0),
                              ('extra','added',lambda c,i:(c,i) in run.prior.run.TIMES)]:
            subset = [r for (c,i),r in zip(tags,rows,strict=True) if pick(c,i)]
            if prior.motion(subset)!=old[stats] or prior.summarize_groups([subset])!=old[key]:
                raise ValueError('Changed reference subset')
        out['grids'][n] = {'all':evaluate(rows)}
        for clip in ('01_02','01_04'):
            subset = [r for (c,i),r in zip(tags,rows,strict=True) if c==clip]
            out['grids'][n][clip] = evaluate(subset)
    return out


def report():
    return summarize(compute())


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
