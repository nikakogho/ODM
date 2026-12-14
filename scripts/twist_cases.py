"""Observe the four shared 60 kg pulse cases past the original deadline. Virtual only."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import high_response as prior

trial = prior.trial
runs = trial.r.runs
ROOT,READ = prior.ROOT,prior.READ
PLAN = dict(originalS=14,stopS=28,kg=60,signs=[-1,1],mode='shared',steps=list(prior.STEPS),
            stop='First completion, fault, numerical stop or 28 seconds. Preserve the 14 s verdict.')


def sources():
    if READ(prior.OUTPUT)['sources']!=prior.sources():
        raise ValueError('Changed baseline')
    return {**trial.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                              for k in [prior.OUTPUT,'scripts/twist_cases.py']}}


def jobs():
    inputs,grid,_ = runs.inputs()
    tasks = [j for j in grid if j[1][1][0]==PLAN['kg'] and j[1][1][1] in PLAN['signs']]
    if sorted(j[1][1][1:3] for j in tasks)!=sorted((s,dt) for s in PLAN['signs'] for dt in PLAN['steps']):
        raise ValueError('Unexpected tasks')
    return inputs,tasks


def run(payload):
    path,(folder,job,_,_,_) = payload
    series = []
    class Longer(runs.Roll):
        def __init__(self,dynamic,*args,**kwargs):
            if dynamic.duration_s!=PLAN['originalS']:
                raise ValueError('Changed previous horizon')
            longer = replace(dynamic,duration_s=float(PLAN['stopS']))
            if not all(getattr(longer,k) is v for k,v in vars(dynamic).items() if k!='duration_s'):
                raise ValueError('Changed dynamics')
            super().__init__(longer,*args,**kwargs)

        def _step(self):
            tick = self.index
            observe = tick%self.controller_stride==0
            if observe:
                y = tuple(self.state.body_state_26)
            super()._step()
            if observe and self.phase=='BRAKE_HOLD':
                series.append([tick*self.dt,*y[10:13],*y[23:26],self.brake_fraction,
                               self.hold_ready,self.final_hold_s])

    with patch.object(runs,'Roll',Longer):
        trial.run(payload)
    with (folder/(runs.name(job)+'.hold')).open('x',encoding='utf-8') as stream:
        json.dump(series,stream,allow_nan=False)


def generate(folder,original):
    identity = sources()
    inputs,tasks = jobs()
    sub = folder/PLAN['mode']
    folder.mkdir()
    sub.mkdir()
    with (folder/'plan.json').open('x',encoding='utf-8') as stream:
        json.dump(dict(sources=identity,plan=PLAN,inputs=inputs),stream,allow_nan=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,[(original,(sub,j,inputs,identity,PLAN['mode'])) for j in tasks],
                      timeout=runs.PLAN['batchSeconds']))
    if sources()!=identity or jobs()[0]!=inputs:
        raise ValueError('Changed inputs')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['folder','original']:
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    generate(args.folder,args.original)
