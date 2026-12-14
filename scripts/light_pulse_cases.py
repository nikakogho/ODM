"""Virtual comparison of 6 and 16 kg lower gear with the same upper allocation."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import high_response as base

trial,READ,ROOT = base.trial,base.READ,base.ROOT
r = trial.r
PLAN = dict(kg=[60,120],mode='shared',steps=list(base.STEPS),signs=[-1,0,1],deadlineS=14,
            equipmentKg=30,lowerKg=6,upperKg=24,
            comparison='Keep local force points. Repeat equilibrium and the usual two-contact fit.',
            gate='Require both ready starts for a wearer before simulating that wearer.')


def sources():
    if READ(base.OUTPUT)['sources']!=base.sources():
        raise ValueError('Changed 40 kg reference')
    return {**trial.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                              for k in [base.OUTPUT,'scripts/light_pulse_cases.py']}}


def adjust(cfg,original):
    aligned = trial.adjust(cfg,original)
    if aligned['equipment']!=dict(mass_kg=40,lower_fraction=.4):
        raise ValueError('Unexpected reference gear')
    return dict(aligned,equipment=dict(mass_kg=30.,lower_fraction=.2))


def preflight(payload):
    original,job = payload
    details = {}
    prepare = r.screen.inputs.prepare
    def measure(*args):
        d,x,eyes,init = prepare(*args)
        if d.duration_s!=PLAN['deadlineS']:
            raise ValueError('Different deadline')
        settle = init['settling']
        details.update(derived=init['derived'],speed=settle['final_com_speed_m_per_s'],
                       spin=settle['final_maximum_segment_angular_speed_rad_per_s'],
                       initialHash=base.low.DIGEST(init),inputHash=base.low.DIGEST(args[-1]),
                       gates=init['initialization_gates'])
        return d,x,eyes,init
    with patch.object(r,'adjust',lambda c:adjust(c,original)),patch.object(r.screen.inputs,'prepare',measure):
        try:
            row = r.preflight(job)
        except ValueError as error:
            if str(error)!='No positive unsaturated initial compression' or not details:
                raise
            row = dict(kg=job[1][1][0],dt=job[1][1][2],ready=False,reason=str(error))
    return dict(row,**details)


def eligible(initial):
    people = []
    if sorted((s['kg'],s['dt']) for s in initial)!=sorted((k,t) for k in PLAN['kg'] for t in PLAN['steps']):
        raise ValueError('Different start grid')
    for kg in PLAN['kg']:
        both = [v for v in initial if v['kg']==kg]
        if all(v['ready'] and v['startFault']=='NONE' and min(v['loads'])>0 and v['wrenchError']<=1e-7
               for v in both):
            if any(both[0][k]!=both[1][k] for k in ['inputHash','initialHash','startHash']):
                raise ValueError('Step-dependent start')
            people.append(kg)
    return people


def run(payload):
    original,job = payload
    with patch.object(r,'adjust',lambda c:adjust(c,original)):
        r.run(job)


def generate(folder,original):
    inputs,grid,_ = r.runs.inputs()
    identity = sources()
    folder.mkdir()
    sub = folder/PLAN['mode']
    sub.mkdir()
    with ProcessPoolExecutor(max_workers=12) as pool:
        initial = list(pool.map(preflight,[(original,j) for j in grid if j[1][1][1]==0]))
        people = eligible(initial)
        with (folder/'starts.json').open('x',encoding='utf-8') as fp:
            json.dump(dict(sources=identity,inputs=inputs,plan=PLAN,starts=initial),fp,allow_nan=False)
        print('Matched wearer starts',people,flush=True)
        jobs = [(original,(sub,j,inputs,identity,PLAN['mode'])) for j in grid if j[1][1][0] in people]
        list(pool.map(run,jobs,timeout=r.runs.PLAN['batchSeconds']))
    if sources()!=identity or r.runs.inputs()[0]!=inputs:
        raise ValueError('Inputs changed')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['folder','original']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    generate(args.folder,args.original)
