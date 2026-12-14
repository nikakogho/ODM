"""Report overlap on selected poses without publishing survey rows."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from scripts import pack_screen as run, pack_motion as motion


def hashes():
    return {**run.hashes(),'scripts/pack_pose.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def totals(rows):
    out = {m:{k:motion.summary(rows,m,k) for k in motion.KEYS} for m in motion.MODES}
    out['turnBox'] = {m:motion.matched(*[[motion.flags(r[m][k]) for r in rows] for k in ('smallest','turned')])
                      for m in motion.MODES}
    return out


def summarize(data):
    before,examples,survey = data
    if before!=run.hashes():
        raise ValueError('Changed sources')
    out = dict(sources=hashes(),examples={},survey={},sampling={})
    profiles = run.order_run.source.survey()
    selected = {k for g in examples.values() for k,rows in g.items() if any(
        motion.flags(r[m][s]) for r in rows for m in motion.MODES for s in motion.KEYS)}
    for n in ('28','56'):
        if len(examples[n])!=16 or set(survey[n])!=selected or any(len(v)!=13 for v in examples[n].values()):
            raise ValueError('Selection mismatch')
        out['examples'][n] = {k:{m:{s:motion.summary(rows,m,s)['any'] for s in motion.KEYS}
                                 for m in motion.MODES} for k,rows in examples[n].items()}
        group = out['survey'][n] = {}
        for k,rows in survey[n].items():
            if len(rows)!=5428:
                raise ValueError('Incomplete survey')
            entry = group[k] = totals(rows)
            entry['byMass'] = []
            for low,high in motion.rig_coverage.BANDS:
                subset = [r for p,r in zip(profiles,rows,strict=True) if low<=p['mass']<=high]
                v = {s:motion.summary(subset,'pivot',s)['any'] for s in motion.KEYS}
                entry['byMass'].append(dict(minKg=low/10,maxKgInclusive=high/10,n=len(subset),**v))
            if sum(r['n'] for r in entry['byMass'])!=len(rows):
                raise ValueError('Check mass strata')
    for pose in sorted(selected):
        out['sampling'][pose] = {m:{k:motion.matched(*[[motion.flags(r[m][k]) for r in survey[n][pose]]
                                                       for n in ('28','56')]) for k in motion.KEYS}
                                 for m in motion.MODES}
    return out


def report():
    before = hashes()
    result = summarize(run.compute())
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
