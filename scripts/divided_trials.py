"""Keep the 17 selection poses separate from the two recorded motion sequences."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import divided_cases as cases, frame_trials

ROOT = cases.ROOT
FILE = 'project/divided-cases.json'
JS = 'scripts/divided_replay.js'


def hashes():
    files = [FILE,JS,'scripts/divided_trials.py']
    return {**frame_trials.hashes(),**cases.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def layouts():
    data = json.loads((ROOT/FILE).read_bytes())
    if data['sources']!=cases.hashes():
        raise ValueError('Stale layouts')
    return {row['search']['margin']:row['layout']['items'] for row in data['runs'] if row['layout']}


def check(payload):
    raw = subprocess.run(['node',str(ROOT/JS)],input=json.dumps(payload,allow_nan=False),
                         text=True,capture_output=True,timeout=480,check=True)
    runs = json.loads(raw.stdout)
    if len(runs)!=(len(payload['frames']) if payload['frames'] else 17) or any(
            len(v)!=len(payload['layouts']) for v in runs):
        raise ValueError('Missing drawings')
    return runs


def summary(entries):
    hits = [(key,v) for key,v in entries.items() if v]
    count = lambda values:dict(sorted(Counter(values).items()))
    return dict(drawings=len(entries),overlap=len(hits),
                profiles=count(key[0] for key,v in hits),clips=count(key[1] for key,v in hits),
                parts=count(t for _,v in hits for t in sorted({part for i,part in v})),
                indices=count(str(j) for _,v in hits for j in sorted({i for i,part in v})),
                first=[dict(profile=key[0],clip=key[1],frame=key[2],hits=sorted(v)) for key,v in hits[:3]])


def run(folder,mode):
    before = hashes()
    ids = [p['id'] for p in json.loads(frame_trials.original.PROFILES.read_bytes())['profiles']]
    layouts_by_id = layouts()
    rows = None
    if mode!='selection':
        counts,rows = frame_trials.frames()
        rows = [(c,i,v) for c,i,v in rows if (i%12==0)==(mode=='sample')]
    keys = [(c,i) for c,i,_ in rows] if rows else [('poses',i) for i in range(17)]
    folder.mkdir(parents=True,exist_ok=False)
    def worker(task):
        n,key,index = task
        frames = [v for _,_,v in rows[index:index+500]] if rows else None
        result = check(dict(id=key,n=n,frames=frames,layouts=list(layouts_by_id.values()),direct=not rows))
        with (folder/f'{n}-{key}-{index}.json').open('x',encoding='utf-8') as file:
            print(json.dumps(result),file=file)
        return result

    summaries = {v:{} for v in layouts_by_id}
    combined = {v:{} for v in layouts_by_id}
    with ThreadPoolExecutor(max_workers=10) as pool:
        for n in (28,56):
            tasks = [(n,key,i) for i in range(0,len(keys),500) for key in ids]
            single = {v:{} for v in layouts_by_id}
            for (_,key,i),results in zip(tasks,pool.map(worker,tasks),strict=True):
                for offset,group in enumerate(results):
                    index = (key,*keys[i+offset])
                    for margin,hit in zip(layouts_by_id,group,strict=True):
                        single[margin][index] = set(map(tuple,hit))
                        combined[margin].setdefault(index,set()).update(single[margin][index])
            for k,entries in single.items():
                if len(entries)!=len(keys)*13:
                    raise ValueError('Drawing count changed')
                summaries[k][str(n)] = summary(entries)
                print(n,k,summaries[k][str(n)]['overlap'],flush=True)
    for k,entries in combined.items():
        summaries[k]['both'] = summary(entries)
    if before!=hashes():
        raise ValueError('Changed inputs')
    result = dict(sources=before,mode=mode,results=summaries)
    with (folder/'summary.json').open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2),file=stream)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--mode',choices=['selection','sample','between'],required=True)
    args = parser.parse_args()
    run(args.folder,args.mode)
