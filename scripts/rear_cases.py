"""Replay the most forward and the height-aware candidates from each grid."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from scripts import rear_bound as bound

search = bound.search
maps = search.maps
ROOT = maps.ROOT
OUTPUT = 'project/rear-cases.json'


def hashes():
    return {**maps.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            ('scripts/rear_search.py','scripts/rear_bound.py','scripts/rear_cases.py')}}


def report(folder):
    before = hashes()
    grid,masks = maps.load(folder)
    rows = []
    for margin in (0,1,2):
        for slope in (0.,bound.SLOPE):
            _,row = search.greedy(grid,margin,slope)
            # Use the existing drawing replay, whose progress log expects gap.
            row['gap'] = 2*margin
            rows.append(row)
    maps.ex.replay(rows)
    if hashes()!=before:
        raise ValueError('Changed inputs')
    return dict(sources=before,masks=masks,cases=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
