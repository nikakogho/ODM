"""Check smaller changes and how well the 16 pooled poses anticipate reversals."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from scripts import path_clips as study

ROOT = study.ROOT
NAMES = ('original','quarter','half','threeQuarters','extra')


def hashes():
    return {**study.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            ('scripts/path_blend.py','project/path-clips.json')}}


def delta(segment,index):
    return [segment[k]['values'][index]-segment[k]['values'][0] for k in study.METRICS]


def better(segment,index):
    return max(delta(segment,index)) < -study.EPS


def worse(segment,index):
    return max(delta(segment,index)) > study.EPS


def summarize_choice(rows,index,screen):
    selected = [r for r in rows if better(r['standing'],index) and
                (not screen or better(r['representative'],index))]
    return dict(selected=len(selected),
        libraryGain=sum(better(r['representative'],index) for r in selected),
        libraryLoss=sum(worse(r['representative'],index) for r in selected),
        pooledGain=sum(better(r['all'],index) for r in selected),
        pooledLoss=sum(worse(r['all'],index) for r in selected),
        gainBothClips=sum(all(better(c,index) for c in r['clips'].values()) for r in selected),
        lossEitherClip=sum(any(worse(c,index) for c in r['clips'].values()) for r in selected),
        largestIncrease=round(max([0]+[max(delta(c,index)) for r in selected for c in r['clips'].values()]),5))


def summarize(data):
    if study.summarize(data)!=json.loads((ROOT/'project/path-clips.json').read_bytes()):
        raise ValueError('Changed full step comparison')
    result = dict(sources=hashes())
    for group,rows in data[2].items():
        part = result[group] = {}
        for screen,name in [(False,'standing'),(True,'library')]:
            part[name] = {NAMES[i]:summarize_choice(rows,i,screen) for i in range(1,len(NAMES))}
        if part['standing']['extra']['selected']!=len(rows):
            raise ValueError('Standing control changed')
        part['anyTestedGain'] = sum(any(better(r['standing'],i) and
            all(better(c,i) for c in r['clips'].values()) for i in range(1,len(NAMES))) for r in rows)
    return result


def report():
    before = hashes()
    out = summarize(study.clip_run.compute())
    if before!=hashes():
        raise ValueError('Changed sources')
    return out


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new destination')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
