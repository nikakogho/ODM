"""One paired half-step check of the heavy case after the coarse energy failure."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from scripts import descent_loss_cases as loss

trip,READ,ROOT = loss.trip,loss.READ,loss.ROOT
PLAN = dict(kg=120,dt=.000125,previous=.00025,triggerS=14.735,
            scope='One matched quiet and interrupted return. Keep original limits and event time.')


def sources():
    p = 'scripts/descent_refine.py'
    return {**loss.sources(),p:sha256((ROOT/p).read_bytes()).hexdigest()}


def task():
    hashes,grid,_ = loss.pc.runs.inputs()
    original, = [t for t in grid if t[1][1][:3]==(PLAN['kg'],0,PLAN['previous'])]
    scale,(lower,job) = original
    return hashes,(scale,(lower,(*job[:2],PLAN['dt'],*job[3:])))


def run(payload):
    original,folder,interrupted = payload
    hashes,j = task()
    ref = loss.reference(PLAN['kg'],PLAN['previous'])
    if ref['peakDownS']!=PLAN['triggerS']:
        raise ValueError('Changed interruption time')
    sub = folder/('loss' if interrupted else 'control')
    sub.mkdir()
    job = (original,(sub,j,hashes,sources(),'shared'))
    if interrupted:
        with patch.object(loss,'reference',return_value=ref):
            loss.run(job)
    else:
        trip.cases.run(job)


def generate(original,folder):
    identity = sources()
    folder.mkdir()
    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(run,[(original,folder,b) for b in (True,False)],timeout=loss.pc.runs.PLAN['batchSeconds']))
    if identity!=sources():
        raise ValueError('Changed sources')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ['original','folder']:
        parser.add_argument('--'+k,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)
