"""Can alternate thigh directions separate the mannequin legs at the adverse time?"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from scripts import turn_steps as trial, hip_cases

control, ROOT, JS = trial.control, trial.ROOT, Path(__file__).with_suffix('.js')


def hashes():
    names = ('scripts/turn_direction.js','scripts/turn_direction.py','project/turn-steps.json')
    return {**trial.hashes(), **hip_cases.hashes(),
            **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def summary(rows, index):
    new = [set(r['cases'][index])-set(r['cases'][0]) for r in rows]
    clear = [v for r,v in zip(rows,new,strict=True) if not r['thighs']]
    return dict(thighsApart=len(clear), anyNew=sum(map(bool,new)),
                gained=dict(sorted(Counter(k for v in new for k in v).items())),
                anyNewApart=sum(map(bool,clear)),
                gainedApart=dict(sorted(Counter(k for v in clear for k in v).items())),
                after=sum(bool(r['cases'][index]) for r in rows))


def report():
    before = hashes()
    frames,indices,_ = control.recover()
    i, = indices
    target = frames[i]
    sample, = [r for r in hip_cases.frames()
               if r['clip']==target['clip'] and r['poses']['waist']==target['pose']]
    rows = control.batches(control.selected(),'screen',[sample],size=6,script=JS)
    if len(rows[0])!=8:
        raise ValueError('Missing directions')
    prior = json.loads((ROOT/'project/turn-steps.json').read_bytes())
    result = dict(sources=before,builds=len(rows))
    for index,key in [(1,'five'),(2,'end')]:
        variants = result[key] = {}
        for name in rows[0]:
            variants[name] = {n:summary([r[name][n] for r in rows],index) for n in control.GRIDS}
        for n in control.GRIDS:
            for metric in ('gained','after'):
                if variants['waist-fixed'][n][metric]!=prior[key][n][metric]:
                    raise ValueError('Changed control')
        grouped = [[case[n] for case in r.values() for n in control.GRIDS] for r in rows]
        result[key+'Agreement'] = dict(
            alwaysCross=sum(all(c['thighs'] for c in g) for g in grouped),
            everNewApart=sum(any(not c['thighs'] and set(c['cases'][index])-set(c['cases'][0])
                                 for c in g) for g in grouped),
            alwaysNewHip=sum(all(trial.PAIR in set(c['cases'][index])-set(c['cases'][0])
                                 for c in g) for g in grouped))
    if before!=hashes():
        raise ValueError('Changed sources')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    with_path = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(json.dumps(with_path,indent=2,allow_nan=False),file=dest)
