"""Compare uniform and lengthwise targets. Choose once from standing, then replay."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from scripts import axis_run as source

ROOT, menu = source.ROOT, source.span.menu
KEYS = dict(original=('10','together'),half20=('20','half'),quarter20=('20','quarter'),quarter30=('30','quarter'))


def hashes():
    return {**source.hashes(),'scripts/path_axis.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def evaluate(rows,name,criterion):
    raw = [r[name] for r in rows]
    selection = np.array([r[criterion]['standing'] for r in raw])
    if selection.shape!=(len(rows),9) or not np.isfinite(selection).all():
        raise ValueError('Missing settings')
    idx = menu.pick(selection)
    def scores(m,p):
        values = np.array([v[m][p] for v in raw])
        if values.shape!=selection.shape or not np.isfinite(values).all():
            raise ValueError('Missing scores')
        return values[np.arange(len(idx)),idx]
    return {m:{p:scores(m,p) for p in ('standing','motion')} for m in ('path','edge')}


def summarize(data):
    before,rows = data
    prior = json.loads((ROOT/'project/path-span.json').read_bytes())
    if before!=source.hashes() or len(rows)!=prior['n']:
        raise ValueError('Stale run')
    result = dict(sources=hashes(),n=len(rows))
    for criterion in ('path','edge'):
        other = 'edge' if criterion=='path' else 'path'
        baseline = evaluate(rows,'originalUniform',criterion)
        block = result[criterion] = {}
        for name,(span,rule) in KEYS.items():
            uniform = evaluate(rows,name+'Uniform',criterion)
            axis = evaluate(rows,name+'Axis',criterion)
            for m,p,k in [(criterion,'standing','standing'),(criterion,'motion','motion'),(other,'standing','otherStanding')]:
                old = prior[criterion][span][rule][k]
                now = menu.stats(uniform[m][p])
                if any(old[key]!=v for key,v in now.items()):
                    raise ValueError('Changed control '+name+' '+m+' '+p)
            for suffix,candidate in [('Uniform',uniform),('Axis',axis)]:
                report = block[name+suffix] = {}
                for phase in ('standing','motion'):
                    record = report[phase] = {}
                    for m in ('path','edge'):
                        v = candidate[m][phase]
                        record[m] = dict(**menu.stats(v),vsOriginal=menu.compare(v,baseline[m][phase]),
                                          vsUniform=menu.compare(v,uniform[m][phase]))
                    delta = np.stack([candidate[m][phase]-baseline[m][phase] for m in ('path','edge')])
                    record['bothBetter'] = int(np.all(delta < -menu.EPS,axis=0).sum())
                    record['eitherWorse'] = int(np.any(delta > menu.EPS,axis=0).sum())
    return result


def report():
    before = hashes()
    result = summarize(source.compute())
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
