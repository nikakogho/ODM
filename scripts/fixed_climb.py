"""Carry the frozen four-point geometry from preparation through a straight virtual climb."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
from unittest.mock import patch

from scripts import replay_entry as replay

fixed,entry = replay.fixed,replay.entry
ROOT,READ,require,prior,wide,V = entry.ROOT,entry.READ,entry.require,entry.prior,entry.wide,entry.V
inputs,screen = prior.inputs,wide.model.screen
pc = wide.cases.r.pc
PLAN = dict(modes=['allocated','reference'],kg=[60,90,120],steps=[.0005,.00025],
            settleStep=.001,targetM=.5,speed=.135,scope='Straight ascent with both line positions and frame fixed.')
OUTPUT = 'project/fixed-ascent.json'


def sources():
    d = READ(fixed.OUTPUT)
    require(fixed.sources()==d['sources'],'Changed preparation')
    files = [fixed.OUTPUT,replay.INPUTS,'scripts/replay_entry.py','scripts/fixed_climb.py',
             'scripts/contact_assisted_screen.py','simulation/src/odm_sim/e04_split_drive.py',
             'simulation/src/odm_sim/stage12a2_owned_kernel.py','simulation/src/odm_sim/stage12a2_energy_ports.py']
    return {**d['sources'],**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def prepare(mode,kg):
    captured = []
    original = inputs.prepare
    def capture(*args):
        result = original(*args)
        captured.append(result)
        return result
    with patch.object(inputs,'prepare',capture):
        record = replay.replay('both',mode,kg,PLAN['settleStep'])
    (dynamic,state,eyes,init), = captured
    require(record['continuous'] and prior.DIGEST(state.body_state_26)==record['endHash'],
            'Failed to recover the exact hold')
    require(dynamic.commanded_rise_m==PLAN['targetM'] and abs(.9*dynamic.cruise_speed_m_per_s-PLAN['speed'])<1e-12,
            'Changed ascent command')
    return (replace(dynamic,cruise_speed_m_per_s=.9*dynamic.cruise_speed_m_per_s),state,eyes,init),record


class Shared(screen.AuditWorld):
    """Apply the existing shared-current command once before each advance."""
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        self.calls = self.sent = self.shared = 0
        self.evaluate = self.physics.evaluate
        self.physics.evaluate = self.observe
        self.update = self.physics.axis_update
        self.physics.axis_update = self.verify

    def observe(self,s,state,values,context,paid_transport_offset_s=0.):
        tick,stage = divmod(self.calls,5)
        require(tick==self.index,'Unexpected stage')
        if stage==0:
            axes = [state.axes[k] for k in ('left','right')]
            eligible = self.fault=='NONE' and self.motor_active and all(
                a.clutch_locked and not a.limiter_tripped and a.fault_code=='NONE' for a in axes)
            self.expected = pc.cases.command(tuple(a.phase_command_a for a in axes),eligible)
            if eligible:
                self.shared += 1
                for a,v in zip(axes,self.expected,strict=True):
                    a.phase_command_a = v
        self.calls += 1
        return self.evaluate(s,state,values,context,paid_transport_offset_s)

    def verify(self,s,axis,*args,**kw):
        side = self.sent%2
        require(axis is self.state.axes[('left','right')[side]] and axis.phase_command_a==self.expected[side],
                'Drive command mismatch')
        self.sent += 1
        return self.update(s,axis,*args,**kw)

    def _step(self):
        super()._step()
        require(self.fault=='NONE' and all(self.energy[k]<=v for k,v in pc.prior.LIMITS.items()),
                'Fault or numerical stop')


def run(job):
    folder,mode,kg,dt = job
    prepared,record = prepare(mode,kg)
    dyn,state,eyes,init = prepared
    tips = tuple(map(tuple,READ(entry.mid.source.OUTPUT)['meanTips']))
    soft = replace(dyn.i22b,wall_stiffness_n_per_m=dyn.i22b.wall_stiffness_n_per_m*entry.PLAN['ratio'])
    a = dict(calls=0,minPointN=1e9,minShare=1.,peakUse=0.,maxPowerError=0.,peakSpanError=0.,firstBad=None)
    worlds = []
    def world(*args,**kw):
        w = Shared(*args,**kw)
        # The kernel checks contact twice before stepping, for the interlock and initial sample.
        require(a['calls']==2,'Changed initial evaluation count')
        worlds.append(w)
        return w
    def contact(scene,context,body,force,moment):
        require(scene is dyn.i22b and not context.ground_contact_enabled and
                not context.brace_fraction and context.wall_contact_enabled,'Unexpected support')
        kin = V._kinematics(scene.i21.a5b.body,body)
        wall,loads,error = wide.split(soft,kin,tips)
        points = wide.model.world_points(kin,tips)
        a['peakSpanError'] = max(a['peakSpanError'],abs(math.dist(*points)-math.dist(*tips)))
        a['minPointN'] = min(a['minPointN'],min(loads))
        a['minShare'] = min(a['minShare'],prior.share(loads))
        a['peakUse'] = max(a['peakUse'],wall.utilization)
        a['maxPowerError'] = max(a['maxPowerError'],error)
        if a['calls']==0:
            a['startN'] = loads
        if not entry.acceptable(loads,wall.saturated) and a['firstBad'] is None:
            a['firstBad'] = a['calls']
        a['calls'] += 1
        zero = wide.rows.ZERO
        ground = wide.rows.transition.ContactWrench(
            force_n=zero,torque_about_lower_n_m=zero,moment_about_com_n_m=zero,
            cop_world_m=(kin['com'][0],scene.ground_plane_y_m,kin['com'][2]),
            normal_n=0.,penetration_m=0.,utilization=0.,saturated=False)
        return zero,zero,ground,wall,0.,0.

    print(mode,kg,dt,'prepared',flush=True)
    with patch.object(inputs,'prepare',return_value=prepared), \
         patch.object(wide.rows.transition,'_contact_wrenches',contact):
        raw = screen.run_case(dyn,state,eyes,dict(adjustedHash=record['adjustedHash']),
                              'fixed-ascent','none',None,dt,world_class=world)
    if not worlds:
        raise ValueError(raw['failure'])
    w, = worlds
    checks = screen.assess(raw)['checks']
    start = raw['frames'][0]
    checks.update(start=prior.DIGEST(start['body_state_26'])==record['endHash'],
                  complete=a['calls']==w.calls+2 and w.calls==5*w.index+1,
                  commands=w.sent==2*w.index and w.shared>0,contact=a['firstBad'] is None,
                  power=a['maxPowerError']<1e-9,usage=a['peakUse']<.8,span=a['peakSpanError']<=wide.model.LIMITS['maximum_span_error_m'])
    lower,upper = sum(a['startN'][:2]),sum(a['startN'][2:])
    checks['handoff'] = max(abs(lower-record['samples'][-1][1]),abs(upper-record['samples'][-1][2]))<5.01e-6
    summary = raw.get('summary',{})
    result = dict(mode=mode,kg=kg,dt=dt,preparedHash=record['endHash'],adjustedHash=record['adjustedHash'],
                  passed=all(checks.values()),checks=checks,failure=raw['failure'],contact=a,ticks=w.index,
                  shared=w.shared,sent=w.sent,energy={k:w.energy[k] for k in pc.prior.LIMITS},
                  riseM=summary.get('achieved_rise_m'),peakRiseM=summary.get('maximum_rise_m'),
                  peakN=summary.get('maximum_tension_n'),endS=w.dt*w.index,framesHash=prior.DIGEST(raw['frames']))
    path = folder/f'{mode}-{kg}-{round(1e6*dt)}.json'
    with path.open('x',encoding='utf8') as stream:
        json.dump(dict(result=result,raw=raw),stream,allow_nan=False)
    print(mode,kg,dt,result['passed'],raw['failure'],w.index,w.calls,a['calls'],checks,flush=True)
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--remaining',action='store_true')
    args = parser.parse_args()
    identity = sources()
    folder = args.folder
    if not args.remaining:
        folder.mkdir()
        (folder/'identity.json').write_text(json.dumps(identity),encoding='utf8')
    else:
        require(READ(folder/'identity.json')==identity,'Changed pilot sources')
        pilot = []
        for dt in PLAN['steps']:
            data = READ(folder/f'allocated-60-{round(1e6*dt)}.json')
            require(data['result']['passed'],'Pilot failed')
            pilot.append(dict(data['raw'],kg=60,input_hash=data['result']['adjustedHash'],
                              decision=screen.assess(data['raw'])))
        require(pilot[0]['frames'][0]==pilot[1]['frames'][0] and wide.rows.baseline.pair(*pilot)['agreement'],
                'Pilot steps disagree')
    jobs = [(folder,m,k,t) for m,k,t in product(PLAN['modes'],PLAN['kg'],PLAN['steps'])
            if ((m,k)!=('allocated',60))==args.remaining]
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        results = list(pool.map(run,jobs,timeout=1200))
    require(sources()==identity,'Changed inputs')
