"""Virtual round trip from the four-contact climb. No hardware or motion interface."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import wide_contact as prior
from simulation.scripts.run_e04_campaign import frame

wide,READ,ROOT = prior.wide,prior.READ,prior.ROOT
PLAN = dict(kg=[60,120],steps=[.0005,.00025],signs=[0],returnBudgetS=14,
            reference='Cubic easing over 1.5 times commanded rise divided by cruise speed',
            comparison='Shared current and four contacts. No reset after the first hold.',
            gate='Both holds, no fault, numerical and contact checks. No post-fault assessment.')


def sources():
    if READ(prior.OUTPUT)['sources']!=prior.sources():
        raise ValueError('Changed four-point reference')
    return {**prior.sources(),**{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in
            (prior.OUTPUT,'scripts/return_cases.py','simulation/src/odm_sim/stage12a2_owned_kernel.py',
             'simulation/scripts/run_e04_campaign.py')}}


def remaining(t,duration):
    u = min(1.,max(0.,t/duration))
    return (1-u)**2*(1+2*u)


def supervisor(step,log):
    # Let the original first hold reach one second without terminating the timeline.
    def advance(w):
        i = w.index
        t = i*w.dt
        if i==0:
            if w.s.final_hold_duration_s!=1 or w.s.duration_s!=14 or w.s.commanded_rise_m!=.5:
                raise ValueError('Unexpected outward task')
            w.s = replace(w.s,duration_s=14+PLAN['returnBudgetS'],final_hold_duration_s=2.)
            w.steps = round(w.s.duration_s/w.dt)
            log.update(period=w.s.controller_period_s,release=w.s.brake_release_duration_s,
                       duration=1.5*w.s.commanded_rise_m/w.s.cruise_speed_m_per_s,
                       gates=w.s.gates,track=[])
        control = i%w.controller_stride==0
        if control and w.fault=='NONE':
            if 'top' not in log:
                if t>14:
                    raise ValueError('Ascent timeout')
                if w.phase=='BRAKE_HOLD' and w.final_hold_s+w.s.controller_period_s>=1:
                    log['candidate'] = frame(w)
            elif 'releaseS' not in log:
                log['releaseS'] = t
                w.s = replace(w.s,final_hold_duration_s=1.)
                w.phase,w.phase_start = 'BRAKE_RELEASE',t
                w.final_hold_s = w.target_settle_s = 0.
            elif w.phase=='BRAKE_RELEASE' and t-w.phase_start>=w.s.brake_release_duration_s:
                log['returnS'] = t
                w.phase,w.phase_start = 'TARGET_SETTLE',t
            if 'returnS' in log:
                # Move the reference only. Existing forces determine the actual trajectory.
                elapsed = t-log['returnS']
                w.target_y = w.initial_com[1]+w.s.commanded_rise_m*remaining(elapsed,log['duration'])
                if elapsed<log['duration']:
                    w.target_settle_s = 0.
                else:
                    log.setdefault('targetS',t)
        step(w)
        if control:
            if 'candidate' in log:
                point = log.pop('candidate')
                if w.final_hold_s>=1 and w.fault=='NONE':
                    log.update(top=point,topHold=w.final_hold_s)
            if 'returnS' in log and 'targetS' not in log:
                if w.phase=='BRAKE_HOLD':
                    raise ValueError('Premature hold')
                w.target_settle_s = 0.
            log['track'].append([t,w.phase,w.target_y-w.initial_com[1],w.rise,w.final_hold_s,
                                 w.kin['com_v'][1],w.brake_fraction,w.state.battery_soc])
        if w.finished:
            log.update(finalHold=w.final_hold_s,completed=w.completed,final=frame(w))
    return advance


def run(payload):
    original,job = payload
    log = {}
    world = wide.model.SharedWorld
    with patch.object(world,'_step',supervisor(world._step,log)):
        wide.run(payload)
    path = job[0]/wide.cases.r.runs.name(job[1])
    with path.with_suffix('.trip').open('x',encoding='utf-8') as fp:
        json.dump(log,fp,allow_nan=False)


def generate(original,folder):
    hashes,grid,_ = wide.cases.r.runs.inputs()
    identity = sources()
    folder.mkdir()
    jobs = [(original,(folder,j,hashes,identity,'shared')) for j in grid if j[1][1][1] in PLAN['signs']]
    if len(jobs)!=4:
        raise ValueError('Unexpected case count')
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,jobs,timeout=wide.cases.r.runs.PLAN['batchSeconds']))
    if sources()!=identity or wide.cases.r.runs.inputs()[0]!=hashes:
        raise ValueError('Changed inputs')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['original','folder']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)
