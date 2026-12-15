"""Recovered misses and scheduled recordings. Publish paired aggregate counts only."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from time import monotonic

from scripts import nine_boxes as trial, pack_markers as markers

ROOT, read, require = trial.ROOT, trial.read, trial.require
JS = 'scripts/nine_motion.js'
OUTPUT = 'project/nine-motion.json'
GRIDS, MODES = trial.GRIDS, trial.MODES
IDS = [p['id'] for p in read('project/rig-profiles.json')['profiles']]


def sources():
    require(trial.sources()==read(trial.OUTPUT)['sources'],'Changed nine-box study')
    require(markers.hashes()==read('project/pack-markers.json')['sources'],'Changed old frames')
    files = [JS,'scripts/nine_motion.py',trial.OUTPUT,'project/pack-markers.json']
    return {**trial.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def schedule():
    counts,rows = markers.run.frames()
    prior = read('project/pack-frames.json')
    require(counts==prior['schedule'],'Changed sample selection')
    witness = read('project/pack-markers.json')
    events = witness['grids']['28']['events']
    require(events==witness['grids']['56']['events'],'Changed historical keys')
    by_time = {(c,i):q for c,i,q in rows}
    missed = [by_time[witness['clip'],v['index']] for v in events]
    require(len(missed)==3 and all(v['index']%12 for v in events),'Invalid missed set')
    _,sample = markers.run.original.replay.sample()
    require([(c,q) for c,i,q in rows if i%12==0]==[(c,q) for c,k,q in sample],'Changed replay order')
    turns = [q for c,k,q in sample if k=='left-turn']
    rest = [q for c,k,q in sample if k!='left-turn']
    require(len(turns)==25 and len(rest)==637,'Changed turn selection')
    return events,missed,turns,rest


def replay(frames,history=False,paired=True):
    def part(task):
        key,n = task
        payload = json.dumps(dict(id=key,n=n,frames=frames,history=history,paired=paired),allow_nan=False)
        rows = json.loads(subprocess.check_output(['node',JS],input=payload,text=True,cwd=ROOT,timeout=300))
        require(len(rows)==len(frames),'Incomplete batch')
        return task,rows
    with ThreadPoolExecutor(max_workers=10) as pool:
        return dict(pool.map(part,[(key,n) for key in IDS for n in GRIDS],timeout=540))


def controls(events,results):
    prior = read('project/pack-frames.json')
    for n in GRIDS:
        old = prior['grids'][str(n)]
        for mode in ('pivot','trunk'):
            for name in IDS:
                rows = [r[mode] for r in results[name,n]]
                require(markers.full.counts(rows)==old['byBuild'][name][mode]['bottom'],'Lost archived crossing')
            counts = [sum(bool(results[k,n][i][mode]) for k in IDS) for i in range(len(events))]
            require(counts==[v['original'][mode] for v in events],'Changed timing')
    require(all(results[k,28]==results[k,56] for k in IDS),'Historical grid disagreement')
    return dict(instants=len(events),shoulder=sum(v['original']['pivot'] for v in events),
                belt=sum(v['original']['trunk'] for v in events),syntheticWaist=1)


def summarize(results,indices):
    samples = [(k,i) for k in IDS for i in indices]
    report = dict(times=len(indices),samples=len(samples))
    flags = {}
    for j,name in enumerate(MODES):
        row = report[name] = {}
        for n in GRIDS:
            flagged = flags[name,n] = set()
            pairs = Counter()
            categories = Counter()
            for k,i in samples:
                v = results[k,n][i][j]
                belt = any(a=='Waist' for _,a in v['harness'])
                other = any(a!='Waist' for _,a in v['harness'])
                if v['body'] or v['harness']:
                    flagged.add((k,i))
                categories.update(dict(body=int(bool(v['body'])),belt=int(belt),other=int(other)))
                pairs.update(f'{idx} / {part}' for idx,part in v['body']+v['harness'])
            row[str(n)] = dict(any=len(flagged),pairs=dict(sorted(pairs.items())),**categories)
        both = flags[name,28]&flags[name,56]
        either = flags[name,28]|flags[name,56]
        row.update(both=len(both),either=len(either),times=len({i for k,i in either}),
                   byShape=dict(sorted(Counter(k for k,i in either).items())))
    for n in GRIDS:
        a,b = flags['flat',n],flags['stack',n]
        report[str(n)] = dict(shared=len(a&b),flatOnly=len(a-b),stackOnly=len(b-a))
    return report


def report():
    pin = sources()
    events,missed,turns,rest = schedule()
    original = controls(events,replay(missed,history=True))
    require(original['shoulder']==18 and original['belt']==1,'Changed old controls')
    start = monotonic()
    pilot = replay(missed+turns)
    print(f'Paired pilot took {monotonic()-start:.2f}s',flush=True)
    start = monotonic()
    other = replay(rest)
    print(f'Remaining scheduled poses took {monotonic()-start:.2f}s',flush=True)
    selected = {key:pilot[key][len(missed):]+other[key] for key in pilot}
    require(sources()==pin,'Inputs changed')
    return dict(sources=pin,controls=original,missed=summarize(pilot,range(3)),
                turn=summarize(selected,range(25)),scheduled=summarize(selected,range(662)),
                fullReplay=None,loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    text = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
