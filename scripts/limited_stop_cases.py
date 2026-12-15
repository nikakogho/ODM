"""Unoccupied interruption replay with one hypothetical output torque ceiling."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import return_energy as energy
from simulation.src.odm_sim.stage12a2_energy_ports import PhysicsPorts

loss,cases,read,ROOT,require = energy.loss,energy.cases,energy.READ,energy.ROOT,energy.require
LIMIT = 40.


def sources():
    require(read(energy.OUTPUT)['sources']==energy.sources(),'Changed baseline')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            ('scripts/limited_stop_cases.py',energy.OUTPUT,loss.OUTPUT,'project/stop-cost.json')}


def run(args):
    original,folder,fine = args
    hashes,grid,_ = cases.runs.inputs()
    task, = [j for j in grid if j[1][1][:3]==(120,0,.00025)]
    if fine:
        task = loss.extra.task()[1]
    dt = task[1][1][2]
    event = loss.extra.PLAN['triggerS']
    world = loss.cases.wide.model.SharedWorld
    history = []
    sample = cases.observe(world._step,history)
    axis_update = PhysicsPorts.axis_update
    clock = None
    clipped = []

    def record(w):
        nonlocal clock
        clock = w.index*w.dt
        sample(w)

    def limited(self,s,axis,tension,brake_fraction,bus_voltage,step):
        capacity = s.i21.a5b.drive.brake_output_torque_n_m
        if clock is not None and clock>=event and brake_fraction*capacity>LIMIT:
            clipped.append(clock)
            brake_fraction = LIMIT/capacity
        return axis_update(self,s,axis,tension,brake_fraction,bus_voltage,step)

    with patch.object(world,'_step',record),patch.object(PhysicsPorts,'axis_update',limited):
        if fine:
            loss.extra.run((original,folder,True))
        else:
            loss.cases.run((original,(folder,task,hashes,loss.cases.sources(),'shared')))
    path = (folder/'loss' if fine else folder)/cases.runs.name(task)
    require(len(history)>0 and clipped and min(clipped)>=event,'No valid intervention')
    with path.with_suffix('.cap.npz').open('xb') as stream:
        np.savez_compressed(stream,dt=dt,columns=cases.COLUMNS,trace=np.asarray(history),
                            clipped=np.asarray(clipped),identity=json.dumps(sources()),
                            raw=sha256(path.read_bytes()).hexdigest())


def generate(original,folder):
    identity = sources()
    folder.mkdir()
    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(run,[(original,folder,fine) for fine in (False,True)],
                      timeout=cases.runs.PLAN['batchSeconds']))
    require(sources()==identity,'Changed sources')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('original','folder'):
        parser.add_argument('--'+arg,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)
