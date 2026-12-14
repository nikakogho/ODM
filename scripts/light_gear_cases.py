"""Change only the four-contact model's carried equipment from 30 to 25 kg."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import wide_contact as prior

wide,ROOT,READ = prior.wide,prior.ROOT,prior.READ
cases = wide.cases
runs = cases.r.runs
PLAN = dict(wide.PLAN,equipmentKg=25,lowerKg=5,upperKg=20,
            comparison='Repeat settling and contact fit at 25 kg. Keep the original drive and 20 percent lower share.',
            gate='Both starts required per wearer. Report any individual contact loss.')
original_adjust = cases.adjust


def sources():
    if prior.sources()!=READ(prior.OUTPUT)['sources']:
        raise ValueError('Changed four-contact comparison')
    return {**prior.sources(),**{p:sha256((ROOT/p).read_bytes()).hexdigest()
            for p in (prior.OUTPUT,'scripts/light_gear_cases.py')}}


def adjust(cfg,original):
    before = original_adjust(cfg,original)
    if before['equipment']!=dict(mass_kg=30.,lower_fraction=.2):
        raise ValueError('Unexpected reference distribution')
    return dict(before,equipment=dict(mass_kg=25.,lower_fraction=.2))


def start(payload):
    probe = wide.Probe()
    with patch.object(cases,'adjust',adjust),patch.object(wide.model.SharedWorld,'__init__',wide.checked_init(probe)):
        row = cases.preflight(payload)
    if row['ready'] and probe.stats['calls']!=1:
        raise ValueError('Missing point check')
    return dict(row,points=probe.stats if probe.stats['calls'] else None)


def run(payload):
    with patch.object(cases,'adjust',adjust):
        wide.run(payload)


def generate(original,folder):
    hashes,grid,_ = runs.inputs()
    identity = sources()
    folder.mkdir()
    sub = folder/'shared'
    sub.mkdir()
    with ProcessPoolExecutor(max_workers=12) as pool:
        starts = list(pool.map(start,[(original,j) for j in grid if j[1][1][1]==0]))
        ready = cases.eligible(starts)
        with (folder/'starts.json').open('x',encoding='utf-8') as fp:
            json.dump(dict(sources=identity,inputs=hashes,plan=PLAN,starts=starts),fp,allow_nan=False)
        print('Eligible',ready,flush=True)
        jobs = [(original,(sub,j,hashes,identity,'shared')) for j in grid if j[1][1][0] in ready]
        list(pool.map(run,jobs,timeout=runs.PLAN['batchSeconds']))
    if identity!=sources() or hashes!=runs.inputs()[0]:
        raise ValueError('Changed inputs')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['original','folder']:
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)
