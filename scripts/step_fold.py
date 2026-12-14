"""Confirm the new left hip fold at both grids and check its sensitivity to solver passes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from scripts import step_replay as replay

ROOT, control, JS = replay.ROOT, replay.control, Path(__file__).with_suffix('.js')


def hashes():
    files = ('scripts/step_fold.py','scripts/step_fold.js','project/step-replay.json')
    return {**replay.hashes(),**{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in files}}


def summarize(data):
    sources = hashes()
    if replay.summarize_all(data)!=json.loads((ROOT/'project/step-replay.json').read_bytes()):
        raise ValueError('Changed replay')
    _,rows,j = data
    def added(n):
        return [(i,k) for i,a in enumerate(rows) for k,b in enumerate(a[n])
                if 'fold L hip' in set(b['small']['issues'])-set(b['current']['issues'])]
    if added('28')!=added('56'):
        raise ValueError('Different cases')
    (i,k), = added('28')
    if k<17 or k==j or rows[i]['pick']!=1:
        raise ValueError('Unexpected sample')
    p = control.selected()[i]
    frames,_,_ = control.recover()
    result = control.call(dict(p=p,q=frames[k-17]['pose']),script=JS)
    for n in control.GRIDS:
        if result[n]['cross']!=rows[i][n][k]['cross'] or not result[n]['0.25']['12']:
            raise ValueError('Changed control')
    if hashes()!=sources:
        raise ValueError('Changed source')
    return dict(sources=sources,samples=1,clip=frames[k-17]['clip'],grids=result)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    report = summarize(replay.step_run.compute())
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(report,indent=2,allow_nan=False),file=f)
