"""Observe positive floor load only on controller ticks in a virtual replay."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_contact as prior

base, read, ROOT, require = prior.cases, prior.read, prior.ROOT, prior.require
PERIOD = .005


def sources():
    pin = prior.sources()
    require(pin == read(prior.OUTPUT)['sources'], 'Different paired returns')
    return {**pin, **{k:sha256((ROOT/k).read_bytes()).hexdigest()
                      for k in (prior.OUTPUT,'scripts/nine_sample_cases.py')}}


def run(job):
    folder,kg,dt,setup,target = job
    replay,clock = base.study.r.run,base.phase
    sampled = {}
    period = round(PERIOD/dt)
    require(abs(period*dt-PERIOD)<1e-12, 'Nonintegral sample clock')

    def timed(key):
        tick = 0
        advance = base.study.r.floor.advance

        def observe(ctx,*args):
            nonlocal tick
            out,values = advance(ctx,*args)
            if tick==0:
                require(ctx[0].controller_period_s==PERIOD,'Unexpected controller period')
            if not sampled and tick%period==0 and tick*dt>=12 and values['floor']>0:
                sampled.update(tick=tick, loadN=values['floor'])
            tick += 1
            return out,values

        with patch.object(base.study.r.floor,'advance',observe):
            return replay(key)

    def sampled_phase(t,_):
        # Ignore the solver-rate event retained by the parent for scoring.
        return clock(t,sampled['tick']*dt if sampled else None)

    with patch.object(base.study.r,'run',timed),patch.object(base,'phase',sampled_phase):
        base.run((folder,kg,'slower',dt,setup,target))
    path = base.path(folder,kg,'slower')/f'sample-{round(dt*1e6)}.json'
    path.write_text(json.dumps(sampled,allow_nan=False),encoding='utf8')


def generate(folder):
    pin = sources()
    setup = {kg:base.prepare(kg) for kg in base.MODELS}
    targets = {kg:base.light.cases.experiment.targets(s)[base.light.cases.K] for kg,s in setup.items()}
    folder.mkdir()
    for kg in setup:
        base.path(folder,kg,'slower').mkdir()
    jobs = [(folder,kg,dt,setup[kg],targets[kg]) for dt in base.STEPS for kg in setup]
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,jobs,timeout=1200))
    require(pin==sources(),'Inputs changed during replay')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    generate(parser.parse_args().folder)
