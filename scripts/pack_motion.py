"""Pair enlarged inert blocks with the same virtual drawings at two ring resolutions."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from scripts import space_trials as run, rig_coverage

ROOT = run.ROOT
KEYS = ('viewer','smallest','turned','leastDepth')
MODES = ('pivot','trunk')


def hashes():
    files = ('scripts/pack_motion.py','scripts/rig_coverage.py')
    return {**run.hashes(),**{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in files}}


def flags(row):
    return set(row['body']+row['harness'])


def summary(rows,mode,key):
    items = [r[mode][key] for r in rows]
    hit = [flags(v) for v in items]
    prior = [flags(r[mode]['viewer']) for r in rows]
    return dict(n=len(items),any=sum(map(bool,hit)),body=sum(bool(v['body']) for v in items),
                harness=sum(bool(v['harness']) for v in items),
                byName=dict(sorted(Counter(k for v in hit for k in v).items())),
                added=sum(bool(a) and not b for a,b in zip(hit,prior,strict=True)),
                cleared=sum(bool(b) and not a for a,b in zip(hit,prior,strict=True)))


def matched(left,right):
    if len(left)!=len(right):
        raise ValueError('Missing pair')
    a = {i for i,v in enumerate(left) if v}
    b = {i for i,v in enumerate(right) if v}
    return dict(firstOnly=len(a-b),secondOnly=len(b-a),common=len(a&b))


def summarize(data):
    all_rows = {'28':{},'56':{}}
    for before,grids in data:
        if before!=run.hashes():
            raise ValueError('Changed sources')
        for n,groups in all_rows.items():
            for name,rows in grids[n].items():
                if name in groups or len(rows)!=(8606 if name=='recorded' else 5428):
                    raise ValueError('Wrong sample')
                groups[name] = rows
    profile = run.source.survey()
    schedule,frames = run.relax_run.rig_replay.sample()
    clips = [c for c,_,_ in frames]*13
    out = dict(sources=hashes(),schedule=schedule,grids={},sampling={})
    for n,groups in all_rows.items():
        if set(groups)!={'standing','step','recorded'}:
            raise ValueError('Missing sample')
        result = out['grids'][n] = {}
        for name,rows in groups.items():
            result[name] = {m:{k:summary(rows,m,k) for k in KEYS} for m in MODES}
            result[name]['motion'] = {k:matched(*[[flags(r[m][k]) for r in rows] for m in MODES]) for k in KEYS}
            result[name]['turnBox'] = {m:matched(*[[flags(r[m][k]) for r in rows] for k in ('smallest','turned')])
                                      for m in MODES}
        result['byClip'] = {tag:{k:summary([r for r,t in zip(groups['recorded'],clips,strict=True) if t==tag],
                                         'pivot',k)['any'] for k in KEYS} for tag in schedule}
        result['byMass'] = []
        paired = list(zip(profile,groups['standing'],groups['step'],strict=True))
        for low,high in rig_coverage.BANDS:
            records = [(s,t) for p,s,t in paired if low<=p['mass']<=high]
            totals = {k:sum(bool(flags(s['pivot'][k])|flags(t['pivot'][k])) for s,t in records) for k in KEYS}
            result['byMass'].append(dict(minKg=low/10,maxKgInclusive=high/10,n=len(records),**totals))
        if sum(v['n'] for v in result['byMass'])!=5428:
            raise ValueError('Unmatched masses')
    for name,rows in all_rows['28'].items():
        out['sampling'][name] = {m:{k:matched([flags(r[m][k]) for r in rows],
                                                [flags(r[m][k]) for r in all_rows['56'][name]])
                                     for k in KEYS} for m in MODES}
    if before!=run.hashes():
        raise ValueError('Changed inputs')
    return out


def report():
    before = hashes()
    result = summarize([run.compute('survey'),run.compute('replay')])
    if hashes()!=before:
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
