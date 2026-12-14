"""Unoccupied virtual interruption of the straight return. No physical interface."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import return_trip as trip

cases,READ,ROOT = trip.cases,trip.READ,trip.ROOT
wide = cases.wide
pc = wide.cases.r.pc
PLAN = dict(event='dual_drive_power_loss',kg=[60,120],steps=[.0005,.00025],
            timing='First controller sample at peak downward speed of the matched straight return.',
            observation='Continue the modeled fault until the kernel stops. Preserve numerical failures.',
            limits='Original contact and energy checks. Compare both integration steps.')


def sources():
    if READ(trip.OUTPUT)['sources']!=trip.sources():
        raise ValueError('Changed round trip')
    return {**trip.sources(),**{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in
            (trip.OUTPUT,'scripts/descent_loss_cases.py','scripts/contact_assisted_screen.py')}}


def reference(kg,dt):
    r, = [v for v in READ(trip.OUTPUT)['rows'] if v['kg']==kg and v['dt']==dt]
    if not r['passed'] or not r['returnS']<r['peakDownS']<r['targetS']:
        raise ValueError('Incomplete comparison')
    return r


class Captured(Exception):
    pass


def interrupted(payload):
    # Use the same shared requests as the pulse study, but observe the full fault
    # through the campaign runner, which has its own time limit and fault logic.
    folder,task,hashes,identity,mode = payload
    kg,sign,dt = task[1][1][:3]
    if mode!='shared' or sign!=0:
        raise ValueError('Expected straight shared run')
    ref = reference(kg,dt)
    screen = wide.model.screen
    integrate = screen.run_case
    path = folder/pc.runs.name(task)
    def capture(d,x,eyes,c,name,fault,when,step,world_class):
        if (fault,when,step)!=('none',None,dt):
            raise ValueError('Unexpected original fault')
        raw = integrate(d,x,eyes,c,name,PLAN['event'],ref['peakDownS'],dt,world_class=world_class)
        with path.open('x',encoding='utf-8') as fp:
            json.dump(dict(raw=raw,plan=PLAN,hashes=hashes,sources=identity),fp,allow_nan=False)
        print(path.name,raw['failure'],raw.get('summary',{}).get('terminal_state'),flush=True)
        raise Captured()
    def save(args):
        with patch.object(screen,'run_case',capture),patch.object(pc.runs.study,'Disturbed',pc.runs.Roll):
            try:
                pc.runs.a.run(task)
            except Captured:
                return
            raise ValueError('No saved trajectory')
    with patch.object(pc.runs,'run',save),patch.object(pc.runs.study,'wave',pc.pulse), \
            patch.object(pc.runs.study,'integral',pc.integral):
        pc.cases.run((folder,task,hashes,identity))


def run(payload):
    _,job = payload
    log = {}
    world = wide.model.SharedWorld
    act = cases.supervisor(world._step,log)
    def monitor(w):
        t = w.dt*w.index
        if t==w.case.fault_time_s:
            log.update(before=cases.frame(w),observationS=w.s.fault_observation_duration_s)
        act(w)
        if w.fault!='NONE':
            log.setdefault('faultAt',t)
            log.setdefault('post',[]).append([t,w.rise,w.kin['com_v'][1],w.brake_fraction,
                max(wide.V.norm(w.kin[k]) for k in ('wl','wu')),wide.V.norm(w.kin['com_v'])])
    with patch.object(world,'_step',monitor),patch.object(pc,'run',interrupted):
        wide.run(payload)
    path = job[0]/pc.runs.name(job[1])
    with path.with_suffix('.loss').open('x',encoding='utf-8') as fp:
        json.dump(log,fp,allow_nan=False)


def generate(original,folder):
    hashes,grid,_ = pc.runs.inputs()
    identity = sources()
    folder.mkdir()
    jobs = [(original,(folder,j,hashes,identity,'shared')) for j in grid if j[1][1][1]==0]
    if len(jobs)!=4:
        raise ValueError('Unexpected grid')
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,jobs,timeout=pc.runs.PLAN['batchSeconds']))
    if sources()!=identity or pc.runs.inputs()[0]!=hashes:
        raise ValueError('Changed inputs')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['original','folder']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)
