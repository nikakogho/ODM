"""Virtual contact-width sensitivity on the 30 kg shared-command comparison."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import light_pulse_response as prior

cases,ROOT,READ = prior.cases,prior.ROOT,prior.READ
model = cases.r.runs.study.nominal
rows,V = model.rows,model.V
ORIGINAL = rows.evaluate_rows
FIXTURE = 'simulation/configs/contact-fixture-v1.json'
WIDTH = READ(FIXTURE)['roller_half_width_m']
PLAN = dict(cases.PLAN,halfWidthM=WIDTH,points=4,
            comparison='Split each virtual row symmetrically. Keep total stiffness, damping and cap.',
            gate='Match the original start. Log loss of any point separately from row loss.')


def sources():
    if READ(prior.OUTPUT)['sources']!=prior.sources():
        raise ValueError('Changed two-point comparison')
    return {**prior.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                                 for k in (FIXTURE,prior.OUTPUT,'scripts/wide_contact_cases.py')}}


def split(s,kin,tips,width=WIDTH):
    """Each point receives half of a former row's force. Normalized utilization is unchanged by scaling."""
    if len(tips)!=2 or width<0:
        raise ValueError('Unexpected contact geometry')
    points = [(x+dx,y,z) for x,y,z in tips for dx in (-width,width)]
    wall,forces,error = ORIGINAL(s,kin,points)
    wall = replace(wall,normal_n=.5*wall.normal_n,force_n=V.scale(wall.force_n,.5),
                   torque_about_lower_n_m=V.scale(wall.torque_about_lower_n_m,.5),
                   moment_about_com_n_m=V.scale(wall.moment_about_com_n_m,.5))
    return wall,[.5*f for f in forces],.5*error


class Probe:
    def __init__(self):
        self.stats = dict(calls=0,missing=[0]*4,missingAny=0,minimumN=[1e10]*4,
                          maxPowerError=0.,peakYawNm=0.)

    def __call__(self,s,kin,tips):
        wall,loads,error = split(s,kin,tips)
        a = self.stats
        a['calls'] += 1
        a['missingAny'] += min(loads)<=0
        for i,f in enumerate(loads):
            a['missing'][i] += f<=0
            a['minimumN'][i] = min(a['minimumN'][i],f)
        a['peakYawNm'] = max(a['peakYawNm'],abs(wall.moment_about_com_n_m[1]))
        a['maxPowerError'] = max(a['maxPowerError'],error)
        return wall,[sum(loads[:2]),sum(loads[2:])],error


def checked_init(probe):
    # Preserve the exact centre fit, then independently evaluate the four-point start.
    init = model.SharedWorld.__init__
    def prepare(world,*args,**kwargs):
        with patch.object(model,'EVALUATE',ORIGINAL):
            init(world,*args,**kwargs)
        wall,loads,_ = probe(world.base,world.initial_kin,world.tips)
        error = rows.wrench_error(world.last_eval.wall,wall)
        if error>rows.LIMITS['initial_wrench_tolerance_si'] or min(probe.stats['minimumN'])<=0:
            raise ValueError('Changed start wrench or unloaded point')
        probe.stats.update(wrenchError=error,loads=loads)
    return prepare


def start(payload):
    probe = Probe()
    with patch.object(model.SharedWorld,'__init__',checked_init(probe)):
        row = cases.preflight(payload)
    old, = [v for v in READ(prior.OUTPUT)['starts'] if (v['kg'],v['dt'])==(row['kg'],row['dt'])]
    if (any(old[k]!=row[k] for k in ['startHash','initialHash','inputHash'])
            or [list(t) for t in row['tips']]!=old['tips'] or probe.stats['calls']!=1):
        raise ValueError('Start changed',row,probe.stats)
    return dict(row,points=probe.stats)


def run(payload):
    original,job = payload
    folder,task = job[:2]
    probe,initial = Probe(),Probe()
    with patch.object(model,'EVALUATE',probe),patch.object(model.SharedWorld,'__init__',checked_init(initial)):
        cases.run((original,job))
    path = folder/cases.r.runs.name(task)
    with path.with_suffix('.audit').open('x',encoding='utf-8') as fp:
        json.dump(dict(probe=probe.stats,initial=initial.stats,raw=sha256(path.read_bytes()).hexdigest()),
                  fp,allow_nan=False)


def generate(folder,original):
    hashes,grid,_ = cases.r.runs.inputs()
    identity = sources()
    folder.mkdir()
    sub = folder/'shared'
    sub.mkdir()
    with ProcessPoolExecutor(max_workers=12) as pool:
        starts = list(pool.map(start,[(original,j) for j in grid if j[1][1][1]==0]))
        if cases.eligible(starts)!=PLAN['kg']:
            raise ValueError('Not all starts ready')
        with (folder/'starts.json').open('x',encoding='utf-8') as fp:
            json.dump(dict(sources=identity,inputs=hashes,plan=PLAN,starts=starts),fp,allow_nan=False)
        print('Matched the four original starts',flush=True)
        jobs = [(original,(sub,j,hashes,identity,'shared')) for j in grid]
        list(pool.map(run,jobs,timeout=cases.r.runs.PLAN['batchSeconds']))
    if sources()!=identity or cases.r.runs.inputs()[0]!=hashes:
        raise ValueError('Inputs changed')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['folder','original']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    generate(args.folder,args.original)
