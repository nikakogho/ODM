"""Compare the same nine choices with different upper and lower size ranges."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from scripts import path_menu as menu

ROOT = menu.ROOT
SPANS = (10,20,30,40)


def hashes():
    parts = ('scripts/path_span.py','project/path-menu.json','work/fit-forms-v1/protocol.json')
    return {**menu.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in parts}}


def options(span):
    d = np.linspace(-1,1,9)*span/100
    def linked(k):
        return 1+np.column_stack([d,d*k])
    return dict(together=linked(1),half=linked(.5),quarter=linked(.25),fixedHip=linked(0),
                separate=np.array([[1+t,h] for t in d[::4] for h in menu.THREE]))


def costs(b,levels):
    return menu.loss(b,levels.T[None,:,:]).max(axis=1)


def chosen(b,levels,key):
    if key=='separate':
        # Match the family tie break of the earlier split comparison exactly.
        u,h = levels[::3,0],levels[:3,1]
        return np.column_stack([u[menu.pick(menu.loss(b,u)[:,0])],h[menu.pick(menu.loss(b,h)[:,1])]])
    return levels[menu.pick(costs(b,levels))]


def summarize(data):
    if menu.summarize(data)!=json.loads((ROOT/'project/path-menu.json').read_bytes()):
        raise ValueError('Original menu comparison changed')
    rows = data[1]
    output = dict(sources=hashes(),n=len(rows))
    for metric in ('path','edge'):
        standing = menu.bounds(rows,metric,'standing')
        ideal = standing.mean(axis=2)
        other = 'edge' if metric=='path' else 'path'
        motion = menu.bounds(rows,metric,'motion')
        other_standing = menu.bounds(rows,other,'standing')
        reference = menu.settings(standing)['linked9']
        group = output[metric] = dict(outside={k:dict(below=int((v<.9).sum()),above=int((v>1.1).sum()))
                          for k,v in zip(('upper','lower'),ideal.T,strict=True)})
        for span in SPANS:
            block = group[str(span)] = {}
            for key,levels in options(span).items():
                pick = chosen(standing,levels,key)
                if not np.allclose(menu.score(standing,pick),costs(standing,levels).min(axis=1),rtol=0,atol=menu.EPS):
                    raise ValueError('Wrong selection')
                part = block[key] = {}
                for name,values in [('standing',standing),('motion',motion),('otherStanding',other_standing)]:
                    scores = menu.score(values,pick)
                    part[name] = dict(**menu.stats(scores),vsOriginal=menu.compare(scores,menu.score(values,reference)))
    return output


def report():
    before = hashes()
    result = summarize(menu.source.compute(menu.source.survey()))
    if before!=hashes():
        raise ValueError('Changed sources')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
