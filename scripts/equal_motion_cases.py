"""Virtual comparison of independent and ideally coupled travel under shared commands."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import wide_contact as prior
from simulation.src.odm_sim import e04_split_drive as drive

wide,READ,ROOT = prior.wide,prior.READ,prior.ROOT
PLAN = dict(kg=[60,120],steps=[.0005,.00025],signs=[0,1,-1],
            change='Ideal equal travel. Use the mean line load in the two identical drive equations only.',
            unchanged='Body forces, feedback, shared command, both drive models, equipment mass, disturbance.',
            stop='Original deadline or first numerical or fault stop. Reject unequal rotation or disconnect.')
ORIGINAL = drive.SplitPhysics.axis_update
SIDES = ('left','right')


def sources():
    if READ(prior.OUTPUT)['sources']!=prior.sources():
        raise ValueError('Changed independent-travel reference')
    return {**prior.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            (prior.OUTPUT,'scripts/equal_motion_cases.py','simulation/src/odm_sim/e04_split_drive.py',
             'simulation/src/odm_sim/stage12a2_energy_ports.py','simulation/src/odm_sim/stage12a2_owned_kernel.py')}}


class Coupled:
    def __init__(self):
        self.audit = dict(calls=0,maxForceDifferenceN=0.,maxNetWorkJ=0.,totalAbsNetWorkJ=0.,
                          maxAngleMismatch=0.,maxSpeedMismatch=0.,maxTravelMismatchM=0.)
        self.first = None

    def apply(self,physics,s,axis,tension,brake_fraction,bus_voltage,dt):
        w = physics.owner
        axes = w.state.axes
        k = self.audit['calls']%2
        side = SIDES[k]
        if axis is not axes[side] or w.index!=self.audit['calls']//2:
            raise ValueError('Different integration order')
        forces = [w.evaluation.lines[key]['tension'] for key in SIDES]
        if tension!=forces[k] or not axis.clutch_locked or axis.limiter_tripped:
            raise ValueError('Invalid load or unavailable channel')
        if not k:
            for field in ('phase_command_a','phase_current_a','omega_rad_per_s','retrieved_m'):
                if getattr(axes['left'],field)!=getattr(axes['right'],field):
                    raise ValueError('Unequal drive inputs',field)
        # Equal angular acceleration for two identical drive equations. Their
        # opposite constraint torques do no net work at the shared displacement.
        mean = sum(forces)/2
        result = ORIGINAL(physics,s,axis,mean,brake_fraction,bus_voltage,dt)
        if not axis.clutch_locked or axis.limiter_tripped or axis.fault_code!='NONE':
            raise ValueError('Drive assumptions failed')
        angle = result['energy_port']['angle_rad']
        radius = s.i21.a5b.capstan_radius_m
        work = (mean-tension)*radius*angle
        if not k:
            self.first = angle,work,forces
        else:
            other,first_work,prev = self.first
            if prev!=forces:
                raise ValueError('Changed cable loads between updates')
            net = abs(work+first_work)
            speed = abs(axes['left'].omega_rad_per_s-axis.omega_rad_per_s)
            travel = abs(axes['left'].retrieved_m-(axis.retrieved_m+result['mean_omega_rad_per_s']*radius*dt))
            a = self.audit
            a['maxForceDifferenceN'] = max(a['maxForceDifferenceN'],abs(forces[0]-forces[1]))
            a['maxNetWorkJ'] = max(a['maxNetWorkJ'],net)
            a['totalAbsNetWorkJ'] += net
            a['maxAngleMismatch'] = max(a['maxAngleMismatch'],abs(other-angle))
            a['maxSpeedMismatch'] = max(a['maxSpeedMismatch'],speed)
            a['maxTravelMismatchM'] = max(a['maxTravelMismatchM'],travel)
            if axes['left'].phase_current_a!=axis.phase_current_a:
                raise ValueError('Unequal currents')
            if net>1e-10 or speed or other!=angle or travel>1e-12:
                raise ValueError('Constraint violation')
        self.audit['calls'] += 1
        return result


def run(payload):
    _,job = payload
    probe = Coupled()
    def apply(physics,*args,**kwargs):
        return probe.apply(physics,*args,**kwargs)
    with patch.object(drive.SplitPhysics,'axis_update',apply):
        wide.run(payload)
    path = job[0]/wide.cases.r.runs.name(job[1])
    with path.with_suffix('.coupled').open('x',encoding='utf-8') as fp:
        json.dump(probe.audit,fp,allow_nan=False)


def generate(original,folder):
    hashes,grid,_ = wide.cases.r.runs.inputs()
    identity = sources()
    folder.mkdir()
    sub = folder/'shared'
    sub.mkdir()
    jobs = [(original,(sub,j,hashes,identity,'shared')) for j in grid]
    if len(jobs)!=12:
        raise ValueError('Changed cases')
    with ProcessPoolExecutor(max_workers=12) as pool:
        list(pool.map(run,jobs,timeout=wide.cases.r.runs.PLAN['batchSeconds']))
    if identity!=sources() or hashes!=wide.cases.r.runs.inputs()[0]:
        raise ValueError('Changed sources')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['original','folder']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)
