"""Pair the chest and belt results for the same two survey poses on the same models."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from scripts import chest_sample as run, chest_rim as analysis


def hashes():
    return {**analysis.hashes(),**run.hashes(),'scripts/rim_sample.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def summarize(data):
    before,rows = data
    if before!=run.hashes() or len(rows)!=5428 or any(len(r)!=2 for r in rows):
        raise ValueError('Survey mismatch')
    expected = {'R front / fold','L front / Waist','R front / Waist'}
    cases = [r for _,r in rows if r['original']['hits']]
    if len(cases)!=1 or set(cases[0]['original']['hits'])!=expected:
        raise ValueError('Lost original right-step exception')
    out = dict(sources=hashes(),standing=analysis.summary([a for a,_ in rows]),
               step=analysis.summary([b for _,b in rows]))
    for key in run.chest_run.KEYS:
        row = cases[0][key]
        out['step'][key]['priorException'] = dict(hits=sorted(row['hits']),crossing=sorted(row['crossing']),
                                                 worstEdge=abs(row['edge']-out['step'][key]['edge']['worst'])<1e-5)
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
