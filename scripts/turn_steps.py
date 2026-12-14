"""Freeze a small set of intermediate virtual band positions, then test the adverse turn."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from scripts import turn_check as control

ROOT, JS = control.ROOT, Path(__file__).with_suffix('.js')
GRIDS = ('28','56','112')
PAIR = 'R hip / R thigh'


def hashes():
    names = ('scripts/turn_panel.js','scripts/turn_steps.js','scripts/turn_steps.py','desk/thigh-step.js',
             'project/turn-check.json')
    return {**control.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def settings(row):
    choices = row['28']['settings']
    return dict(start=0,quarter=1,half=2,threeQuarters=3,end=4,three=choices['three'],five=choices['five'])


def changes(row,n,key):
    cases = row[n]['cases']
    a,b = set(cases[0]),set(cases[settings(row)[key]])
    return a,b,b-a,a-b


def summary(rows):
    result = dict(n=len(rows))
    for key in settings(rows[0]):
        scores = result[key] = {}
        scores['used'] = dict(sorted(Counter(settings(r)[key] for r in rows).items()))
        scores['standingBlocked'] = sum(r['28']['settings']['blocked'][settings(r)[key]] for r in rows)
        for n in GRIDS:
            pairs = [changes(r,n,key) for r in rows]
            gained = Counter(v for _,_,new,_ in pairs for v in new)
            lost = Counter(v for _,_,_,removed in pairs for v in removed)
            scores[n] = dict(before=sum(map(lambda v:bool(v[0]),pairs)),after=sum(map(lambda v:bool(v[1]),pairs)),
                added=sum(bool(b) and not a for a,b,_,_ in pairs),cleared=sum(bool(a) and not b for a,b,_,_ in pairs),
                anyNew=sum(bool(new) for _,_,new,_ in pairs),gained=dict(sorted(gained.items())),lost=dict(sorted(lost.items())),
                rightHip=sum(PAIR in b for _,b,_,_ in pairs),
                newHipWithThighsApart=sum(PAIR in v[2] and not r[n]['thighs'] for r,v in zip(rows,pairs,strict=True)),
                standingBlocked=sum(r[n]['settings']['blocked'][settings(r)[key]] for r in rows))
        hits = [[changes(r,n,key)[2] for n in GRIDS] for r in rows]
        scores['anyGrid'] = sum(any(v) for v in hits)
        scores['allGridsHip'] = sum(all(PAIR in c for c in v) for v in hits)
    result['thighsCross'] = {n:sum(r[n]['thighs'] for r in rows) for n in GRIDS}
    return result


def report():
    before = hashes()
    frames,indices,_ = control.recover()
    tasks = control.selected()
    rows = control.batches(tasks,'screen',[frames[j] for j in indices],size=8,script=JS)
    result = summary(rows)
    prior = json.loads((ROOT/'project/turn-check.json').read_bytes())['switched']
    for n in control.GRIDS:
        if result['end'][n]['gained']!=prior[n]['original']['pairs']['gained']:
            raise ValueError('Changed end reference')
    if hashes()!=before:
        raise ValueError('Sources changed')
    return dict(sources=before,**result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(json.dumps(result,indent=2,allow_nan=False),file=dest)
