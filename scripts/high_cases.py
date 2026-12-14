"""Repeat the unoccupied lateral pulse with the validated 450 mm start coordinates."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import high_start as start

prior = start.prior
r, V, ROOT = prior.r, start.V, start.ROOT
PLAN = dict(r.PLAN,riseMm=450,adjustment='Recreate the 450 mm positions from the matched startup study.')


def sources():
    if start.READ(start.OUTPUT)['sources']!=start.sources():
        raise ValueError('Changed startup')
    return {**r.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                             for k in ['scripts/high_cases.py',start.OUTPUT]}}


def reference(kg):
    ref, = [row for row in start.READ(start.OUTPUT)['rows']
            if (row['kg'],row['riseMm'],row['settleMs'])==(kg,450,1)]
    return ref


def adjust(cfg,original):
    kg = int(cfg['person']['mass_kg'])
    f,_ = prior.reference(original,kg)
    ref = reference(kg)
    changed = prior.move(cfg,f,0,0,1)
    q = V.quat_normalize(f['body_state_26'][3:7])
    for side,target in zip(prior.SIDES,ref['referenceM'],strict=True):
        key = side+'_eye_lower_local_m'
        shift = np.array(target)-f['lines'][side]['eye_m']
        delta = V.rotate(V.quat_conjugate(q),tuple(map(float,shift)))
        changed['geometry'][key] = list(V.add(cfg['geometry'][key],delta))
    if prior.DIGEST(changed)!=ref['inputHash']:
        raise ValueError('Input differs from matched 450 mm start')
    return changed


def preflight(payload):
    path,job = payload
    with patch.object(r,'adjust',lambda cfg:adjust(cfg,path)):
        row = r.preflight(job)
    ref = reference(row['kg'])
    if not row['ready'] or row['startFault']!='NONE' or min(row['loads'])<=0 or row['wrenchError']>1e-7:
        raise ValueError('Startup failed')
    for k in ['initialHash','inputHash','startHash']:
        if row[k]!=ref[k]:
            raise ValueError('Different '+k)
    return row


def run(payload):
    path,job = payload
    with patch.object(r,'adjust',lambda cfg:adjust(cfg,path)):
        r.run(job)


def generate(folder,original):
    identity = sources()
    inputs,grid,_ = r.runs.inputs()
    folder.mkdir()
    with ProcessPoolExecutor(max_workers=12,mp_context=mp.get_context('spawn')) as pool:
        initial = list(pool.map(preflight,[(original,j) for j in grid if j[1][1][1]==0]))
        if len(initial)!=4:
            raise ValueError('Changed start grid')
        with (folder/'starts.json').open('x',encoding='utf-8') as stream:
            json.dump(dict(inputs=inputs,sources=identity,plan=PLAN,starts=initial),stream,allow_nan=False)
        print('Matched four starts',flush=True)
        for mode in PLAN['modes']:
            (folder/mode).mkdir()
        jobs = [(original,(folder/m,t,inputs,identity,m)) for t in grid for m in PLAN['modes']]
        jobs.sort(key=lambda j:j[1][1][1][1][2])
        if len(jobs)!=PLAN['maxCases']:
            raise ValueError('Changed grid')
        list(pool.map(run,jobs,timeout=r.runs.PLAN['batchSeconds']))
    if identity!=sources() or inputs!=r.runs.inputs()[0]:
        raise ValueError('Changed sources')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['folder','original']:
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    generate(args.folder,args.original)
