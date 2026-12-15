"""Matched, unoccupied 120 kg floor replays with a prescribed drive interruption."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import numpy as np

from scripts import second_reading as active
from simulation.src.odm_sim.stage12a2_energy_ports import PhysicsPorts
from simulation.src.odm_sim.stage12a2_owned_kernel import _smoothstep

study = active.study
replay,read,ROOT,require = study.replay,active.read,active.ROOT,active.require
SCENARIO = 'simulation/scenarios/integration_i2_supported_ascent_3d.json'
PLAN = dict(kg=120,gearKg=30,profile='middle',events=[16,20],observeS=3,capNm=32,
            step=.00025,period=.005,ramp=.75,caseSeconds=600)
COLUMNS = ('s','comM','gapM','floorN','wallN','weakN','pullN','speed','lowerRate','spin',
           'floorWorkJ','foreN','rearN','brakeJ','travelRad','appliedNm','current','rotorErrorJ')


def sources():
    require(read(active.OUTPUT)['sources']==active.sources(),'Changed active returns')
    keys = [active.OUTPUT,SCENARIO,'project/return-clearance.json','project/lower-stop.json',
            'scripts/floor_interrupt_cases.py','scripts/landing_check.py',
            'simulation/src/odm_sim/stage12a2_energy_ports.py',
            'simulation/src/odm_sim/stage12a2_owned_kernel.py']
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in keys}


def run(job):
    folder,event,pin = job
    started = perf_counter()
    kg,dt = PLAN['kg'],PLAN['step']
    original = read('project/lower-stop.json')
    ramp = read(SCENARIO)['runtime']['fault_brake_apply_duration']['value']
    require(ramp==PLAN['ramp'] and original['intervention']['dt']==dt
            and original['rows'][-1]['limitNm']==PLAN['capNm'],'Different response')
    ref, = [r for r in read(active.OUTPUT)['runs'] if (r['kg'],r['dt'])==(kg,dt)]
    prefix = [r for r in ref['trace'] if r['s']<=event]
    tick = -1
    start = round(event/dt)
    last = start+round(PLAN['observeS']/dt)
    advance,command,axis_step = study.floor.advance,replay.drive.request,PhysicsPorts.axis_update
    fraction = 0.
    history = []
    first = None
    checked = 0
    brake = 0.
    sole = None

    def observe(ctx,m,q,v,paid,speed,step,mu):
        nonlocal tick,checked,sole
        tick += 1
        if tick%100==0 and perf_counter()-started>PLAN['caseSeconds']:
            raise TimeoutError('10 minute case budget')
        out,r = advance(ctx,m,q,v,paid,speed,step,mu)
        scene,state,ports,_ = ctx
        if tick==0:
            require(step==dt and scene.controller_period_s==PLAN['period'] and ports.mode=='consistent'
                    and abs(scene.i21.a5b.drive.brake_output_torque_n_m-144.256)<1e-9,
                    'Different drive assumptions')
            sole = r['com'],paid
        if tick<=start and tick%round(.1/dt)==0:
            row = dict(s=tick*dt,riseMm=1000*(r['com']-sole[0]),gapMm=r['gap']*1000,
                       loadN=r['floor'],wallN=r['wall'],pullN=r['pull'],
                       actualMm=(sole[1]-paid)*1000)
            require(all(prefix[checked][k]==v for k,v in row.items()),'Active approach mismatch')
            checked += 1
        if tick>=start:
            history.append([tick*dt,r['com'],r['gap'],r['floor'],r['wall'],r['weak'],r['pull'],
                            speed,v[0],max(abs(v[2:])),r['work'],r['front'],r['rear']])
        return out,r

    def request(scene,ports,axis,pull,rate,error,trim):
        nonlocal fraction
        if tick<start:
            return command(scene,ports,axis,pull,rate,error,trim)
        axis.phase_command_a = 0.
        fraction = _smoothstep((tick-start)*dt/ramp)

    def step(ports,scene,axis,pull,unused,bus,delta):
        nonlocal first,brake
        require(unused==0 and delta==dt,'Unexpected original brake request')
        capacity = scene.i21.a5b.drive.brake_output_torque_n_m
        applied = min(fraction*capacity,PLAN['capNm'])
        if applied==PLAN['capNm'] and first is None:
            first = (tick-start)*dt
        diag = axis_step(ports,scene,axis,pull,applied/capacity,bus,dt)
        if tick>=start:
            port = diag['energy_port']
            work = port['brake_work_j']
            brake += 2*work
            history[-1].extend([2*work,port['angle_rad'],applied,axis.phase_current_a,port['residual_j']])
            # The original replay's heat accumulator omits the brake. Include it only in
            # that local sum, without changing the axis, gearbox state or battery demand.
            diag = dict(diag,gearbox_loss=diag['gearbox_loss']+work/dt)
        return diag

    with patch.object(study.floor,'advance',observe),patch.object(replay.drive,'request',request), \
            patch.object(PhysicsPorts,'axis_update',step),patch.object(replay,'DURATION',last*dt):
        result = replay.run((kg,PLAN['profile'],dt))
    require(checked==len(prefix) and history,'No matched event')
    trace = result.pop('trace')
    matched = [r for r in trace if r['s']<=event and round(r['s']/dt)%round(.1/dt)==0]
    require(len(matched)==len(prefix) and all(all(x[k]==v for k,v in p.items())
                for x,p in zip(matched,prefix,strict=True)),'Active energy history mismatch')
    require(len(history[-1])==13 and result['end']==history[-1][0],'Missing terminal state')
    # Last state is an observation, with no outgoing integration step.
    history[-1].extend([0.]*5)
    data = np.asarray(history)
    require(data.shape==(len(history),len(COLUMNS)) and np.isfinite(data).all(),'Invalid trace')
    record = dict(plan=PLAN,event=event,prefix=checked,result=result,brakeJ=brake,
                  firstCapS=first,traceHash=sha256(data.tobytes()).hexdigest(),sources=pin)
    with (folder/(str(event)+'.npz')).open('xb') as stream:
        np.savez_compressed(stream,trace=data,columns=COLUMNS,record=json.dumps(record,allow_nan=False))
    print(event,result['stop'],result['end'],result['stats'],brake,perf_counter()-started,flush=True)


def generate(folder):
    pin = sources()
    folder.mkdir()
    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(run,[(folder,event,pin) for event in PLAN['events']],timeout=660))
    require(pin==sources(),'Source drift')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    generate(parser.parse_args().folder)
