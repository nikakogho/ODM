"""An unoccupied shared-motion comparison with one equivalent electrical channel."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict,replace
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import equal_motion as prior

cases,ROOT,READ = prior.cases,prior.ROOT,prior.READ
runs = cases.wide.cases.r.runs
HALF = ('motor_no_load_current_a','motor_phase_current_limit_a','motor_brake_current_limit_a',
        'esc_idle_power_w','motor_thermal_capacitance_j_per_k','esc_thermal_capacitance_j_per_k')
DOUBLE = ('motor_resistance_ohm','motor_thermal_resistance_k_per_w','esc_thermal_resistance_k_per_w')
PLAN = dict(kg=[60,120],steps=[.0005,.00025],signs=[0,1,-1],
            change='Represent one motor and controller by two synchronized half-current branches.',
            fixed='Two mechanical loads, both inertias, both braking paths, ideal constraint and 30 kg of equipment.',
            stop='Original disturbance, completion, time and numerical criteria.')
COLUMNS = ('time','current','command','angle','tension','brake','bus','dc','temperature','esc','motorWork',
           'copper','drag','driveWork','gearLoss','brakeWork')


def sources():
    if READ(prior.OUTPUT)['sources']!=prior.sources():
        raise ValueError('Different equal-travel comparison')
    files = [prior.OUTPUT,'scripts/single_motor_cases.py','simulation/src/odm_sim/stage05_control.py',
             'simulation/src/odm_sim/integration_i2_supported_transition_3d.py']
    return {**prior.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def branch(d):
    return replace(d,**{k:getattr(d,k)/2 for k in HALF},**{k:2*getattr(d,k) for k in DOUBLE})


def run(payload):
    _,job = payload
    folder,task = job[:2]
    path = folder/runs.name(task)
    inputs = cases.wide.model.screen.inputs
    prepare,original = inputs.prepare,cases.Coupled
    parameters,trace = {},[]

    def change(*a,**kw):
        dynamic,state,fit,init = prepare(*a,**kw)
        body = dynamic.i22b.i21.a5b
        unit = branch(body.drive)
        if parameters or any(state.axes[s].phase_current_a!=0 for s in cases.SIDES):
            raise ValueError('Expected a single zero-current starting state')
        parameters.update(base=asdict(body.drive),branch=asdict(unit))
        i21 = replace(dynamic.i22b.i21,a5b=replace(body,drive=unit))
        return replace(dynamic,i22b=replace(dynamic.i22b,i21=i21)),state,fit,init

    class Record(original):
        def apply(self,physics,s,axis,tension,brake_fraction,bus_voltage,dt):
            out = super().apply(physics,s,axis,tension,brake_fraction,bus_voltage,dt)
            w = physics.owner
            if axis is w.state.axes['right']:
                a = w.state.axes['left']
                delta = max(abs(a.motor_temperature_deg_c-axis.motor_temperature_deg_c),
                            abs(a.esc_temperature_deg_c-axis.esc_temperature_deg_c))
                self.audit['maxTemperatureGapK'] = max(self.audit.get('maxTemperatureGapK',0.),delta)
                if delta>1e-9:
                    raise ValueError('Unequal thermal states')
                port = out['energy_port']
                pair = sum(w.evaluation.lines[k]['tension'] for k in cases.SIDES)
                current = axis.phase_current_a*2
                trace.append((w.index*dt,current,axis.phase_command_a*2,port['angle_rad'],pair,
                              brake_fraction,bus_voltage,2*out['dc_power'],axis.motor_temperature_deg_c,
                              axis.esc_temperature_deg_c,2*port['motor_work_j'],
                              current**2*parameters['base']['motor_resistance_ohm']*dt,
                              2*port['motor_friction_j'],2*port['drive_work_j'],
                              2*port['gearbox_loss_j'],2*port['brake_work_j']))
            return out

    with patch.object(inputs,'prepare',change),patch.object(cases,'Coupled',Record):
        cases.run(payload)
    with path.with_suffix('.motor.npz').open('xb') as fp:
        np.savez_compressed(fp,columns=COLUMNS,values=np.array(trace),
                            parameters=json.dumps(parameters,allow_nan=False),
                            digest=sha256(path.read_bytes()).hexdigest())


def generate(original,folder):
    hashes,grid,_ = runs.inputs()
    identity = sources()
    folder.mkdir()
    sub = folder/'shared'
    sub.mkdir()
    jobs = [(original,(sub,j,hashes,identity,'shared')) for j in grid]
    if len(jobs)!=12:
        raise ValueError('Unexpected comparison')
    with ProcessPoolExecutor(max_workers=12) as pool:
        list(pool.map(run,jobs,timeout=runs.PLAN['batchSeconds']))
    if identity!=sources() or hashes!=runs.inputs()[0]:
        raise ValueError('Changed inputs')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['original','folder']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)
