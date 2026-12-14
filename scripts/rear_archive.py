"""Aggregate rear surface across both resolutions and three shapes, without individual frames."""
import argparse
from itertools import groupby
import json
from pathlib import Path
import numpy as np
from scripts import rear_maps as maps

OUTPUT = 'project/rear-envelope.json'


def encode(grid):
    return [[int(z),len(list(group))] for z,group in groupby(grid.ravel())]


def decode(rows):
    flat = np.repeat([v[0] for v in rows],[v[1] for v in rows])
    if np.any(flat> -60) or np.any(flat< -420):
        raise ValueError('Invalid surface')
    return flat.astype(np.int16).reshape(maps.SHAPE)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    grid,masks = maps.load(args.folder)
    result = dict(masks=masks,rows=encode(grid))
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,separators=(',',':')),file=stream)
