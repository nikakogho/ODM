"""Record the existing virtual return's energy terms without changing its trajectory."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import descent_loss as loss

trip,READ,ROOT,require = loss.trip,loss.READ,loss.ROOT,loss.require
runs = loss.cases.pc.runs
PLAN = dict(modes=['control','loss'],steps=[.0005,.00025],fineStep=.000125,kg=[60,120],
            limit='Recorded 30 kg straight trips and interruptions, including the earlier failed run.')
PORTS = ('load_work_j','tail_work_j','motor_work_j','brake_work_j','gearbox_loss_j',
         'motor_friction_j','kinetic_change_j','drive_work_j')
SIDES = ('left','right')
AXIS = PORTS+('copper','controller','dc','angle','tension')
COLUMNS = ('time','battery','heat','bus','bodyWork','soc','current')+tuple(
    s+'_'+key for s in SIDES for key in AXIS)


def sources():
    require(READ(loss.OUTPUT)['sources']==loss.sources(),'Changed interruption study')
    return {**loss.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            [loss.OUTPUT,'scripts/return_energy_cases.py','simulation/src/odm_sim/stage12a2_energy_ports.py',
             'simulation/src/odm_sim/e04_split_drive.py']}}


def observe(step,history):
    def record(w):
        tick,work = w.index,w.actuator_work
        step(w)
        if w.index==tick:
            return
        dt = w.dt
        row = [tick*dt,w.battery_ocv*w.battery_current*dt,w.battery_loss*dt,
               w.bus_voltage*w.battery_current*dt,w.actuator_work-work,w.state.battery_soc,w.battery_current]
        for side in SIDES:
            diag = w.axis_diag[side]
            port = diag['energy_port']
            row.extend(port[k] for k in PORTS)
            axis = w.state.axes[side]
            row.extend([w.base.i21.a5b.drive.motor_resistance_ohm*axis.phase_current_a**2*dt,
                        diag['esc_loss']*dt,diag['dc_power']*dt,port['angle_rad'],
                        w.evaluation.lines[side]['tension']])
        history.append(row)
    return record


def run(payload):
    original,folder,mode,task,hashes,identity = payload
    history = []
    world = trip.cases.wide.model.SharedWorld
    with patch.object(world,'_step',observe(world._step,history)):
        if task[1][1][2]==PLAN['fineStep']:
            loss.extra.run((original,folder/'fine',mode=='loss'))
            sub = folder/'fine'/mode
        else:
            sub = folder/mode
            fn = loss.cases.run if mode=='loss' else trip.cases.run
            fn((original,(sub,task,hashes,identity,'shared')))
    path = sub/runs.name(task)
    raw = READ(path)['raw']
    require(raw['execution_completed'] and history,'Incomplete replay: '+str(raw['failure']))
    with path.with_suffix('.energy.npz').open('xb') as output:
        np.savez_compressed(output,columns=COLUMNS,identity=json.dumps(identity),trace=np.asarray(history),
                            raw=sha256(path.read_bytes()).hexdigest())


def generate(original,folder):
    identity = sources()
    hashes,grid,_ = runs.inputs()
    tasks = [loss.extra.task()[1]]+[j for j in grid if j[1][1][1]==0]
    folder.mkdir()
    for key in ['fine',*PLAN['modes']]:
        (folder/key).mkdir()
    jobs = [(original,folder,m,t,hashes,identity) for t in tasks for m in PLAN['modes']]
    require(len(jobs)==10,'Unexpected comparison grid')
    with ProcessPoolExecutor(max_workers=10) as pool:
        list(pool.map(run,jobs,timeout=runs.PLAN['batchSeconds']))
    require(sources()==identity and hashes==runs.inputs()[0],'Inputs changed')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original',type=Path,required=True)
    parser.add_argument('--folder',type=Path,required=True)
    args = parser.parse_args()
    generate(args.original,args.folder)
