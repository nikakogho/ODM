"""Deliver the virtual first-contact event 20 ms after it is observed."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_contact as prior

base, read, ROOT, require = prior.cases, prior.read, prior.ROOT, prior.require
DELAY = .020
clock = base.phase


def sources():
    pin = prior.sources()
    require(pin==read(prior.OUTPUT)['sources'],'Changed first-contact comparison')
    return {**pin, **{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
                      (prior.OUTPUT,'scripts/nine_delay_cases.py')}}


def arrival(first,dt):
    if first is None:
        return None
    require(abs(round(DELAY/dt)*dt-DELAY)<1e-12,'Off-grid event')
    return (round(first/dt)+round(DELAY/dt))*dt


def phase(t,first,dt):
    delivered = arrival(first,dt)
    # Schedule is evaluated before each floor observation. An event delivered
    # on this tick can only change the schedule on the next tick.
    return clock(t,delivered if delivered is not None and t>delivered else None)


def run(job):
    folder,kg,dt,setup,target = job
    with patch.object(base,'phase',lambda t,first:phase(t,first,dt)):
        base.run((folder,kg,'slower',dt,setup,target))


def generate(folder):
    pin = sources()
    setups = {kg:base.prepare(kg) for kg in base.MODELS}
    targets = {kg:base.light.cases.experiment.targets(v)[base.light.cases.K] for kg,v in setups.items()}
    folder.mkdir()
    for kg in base.MODELS:
        base.path(folder,kg,'slower').mkdir()
    jobs = [(folder,kg,dt,setups[kg],targets[kg]) for dt in sorted(base.STEPS) for kg in base.MODELS]
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,jobs,timeout=1200))
    require(pin==sources(),'Changed delayed replay inputs')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    generate(parser.parse_args().folder)
