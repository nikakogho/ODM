"""Displace prepared virtual bodies with all four wall points fixed in local coordinates."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from scripts import light_gear as gear

ROOT,READ,require = gear.ROOT,gear.READ,gear.require
wide = gear.prior.wide
rows,V,inputs = wide.rows,wide.V,wide.model.screen.inputs
DIGEST = gear.low.DIGEST
OUTPUT = 'project/start-shift.json'
PLAN = dict(modes=['reference','proportional','allocated'],kg=[60,120],dt=[.001,.0005],
            shiftsMm=[0,-.5,.5,-1,1,-2,2,-4,4],durationS=4,share=.1,
            scope='Translation along wall normal only. Positive is toward wall. No climb.')


def sources():
    previous = gear.sources()
    require(previous==READ(gear.OUTPUT)['sources'] and PLAN['share']==rows.LIMITS['minimum_row_share'],
            'Changed ascent studies')
    return {**previous,**{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in [
            gear.OUTPUT,'scripts/start_shift.py','simulation/src/odm_sim/stage09b3_changed_geometry_motion_3d.py',
            'simulation/src/odm_sim/stage12a_shared_timeline.py','simulation/scenarios/stage_12a1_shared_timeline.json',
            'simulation/scenarios/integration_i2_supported_transition_3d.json']}}


def translate(body,millimetres):
    require(len(body)==26,'Unexpected state')
    v = list(body)
    for i in (2,15):
        v[i] += millimetres/1000.
    return tuple(v)


def share(loads):
    lower,upper = sum(loads[:2]),sum(loads[2:])
    return min(lower,upper)/(lower+upper) if lower+upper else 0.


def prepare(args):
    original,folder,mode,kg = args
    prior = READ(gear.prior.OUTPUT) if mode=='reference' else READ(gear.OUTPUT)[mode]
    starts = [s for s in prior['starts'] if s['kg']==kg]
    require(len(starts)==2 and all(starts[0][k]==starts[1][k] for k in
            ['tips','inputHash','startHash','initialHash','points']),'Different archived starts')
    ref = starts[0]
    old, = [r for r in prior['rows'] if r['kg']==kg and r['sign']==0 and r['dt']==.00025]
    raw = READ(folder/'shared'/f'{kg}-0-250.json')['raw']
    cfg = raw['inputs']
    f = raw['frames'][0]
    require(ref['ready'] and old['passed'] and old['continuous'] and DIGEST(cfg)==ref['inputHash']
            and DIGEST(f)==ref['startHash'] and DIGEST(raw['frames'])==old['framesHash']
            and cfg['initialization']==dict(settle_duration_s=4.,settle_dt_s=.001),'Changed start')
    dyn,state,eyes,init = inputs.prepare(*original,cfg)
    require(DIGEST(init)==ref['initialHash'] and list(state.body_state_26)==f['body_state_26']
            and all(state.projectiles[k].paid_length_m==f['paid_length_m'][k] for k in ('left','right')),
            'Cannot reconstruct initial state')
    s = dyn.i22b
    kin = V._kinematics(s.i21.a5b.body,state.body_state_26)
    tips = tuple(map(tuple,ref['tips']))
    wall,loads,error = wide.split(s,kin,tips)
    np.testing.assert_allclose(loads,ref['points']['minimumN'],atol=1e-8,rtol=0)
    require(min(loads)>0 and share(loads)>=PLAN['share'] and not wall.saturated and error<1e-8,
            'Invalid baseline')
    depths = [(p[2]-s.wall_plane_z_m)*1000 for p in wide.model.world_points(kin,tips)]
    info = dict(kg=kg,mode=mode,gearKg=cfg['equipment']['mass_kg'],startHash=ref['startHash'],
                inputHash=ref['inputHash'],initialLoadsN=loads,depthMm=depths,
                stiffness=s.wall_stiffness_n_per_m,initialShare=share(loads))
    return info,(dyn,state,eyes,init['derived']),tips,cfg


class Stop(Exception):
    pass


def run(payload):
    start,step,mm = payload
    info,prepared,tips,cfg = start
    dyn,state,eyes,derived = prepared
    state = deepcopy(state)
    state.body_state_26 = translate(state.body_state_26,mm)
    cfg = dict(cfg,initialization=dict(settle_duration_s=PLAN['durationS'],settle_dt_s=step))
    # The four-point comparison uses the original row kernel with half force per point.
    audit = dict(evaluations=0,maximum_utilization=0.,max_abs_lateral_offset_m=0.,
                 max_abs_yaw_moment_Nm=0.,max_power_difference_W=0.,minimum_normal_N=[float('inf')]*2,
                 loss_evaluations=[0,0],minimum_share=1.,below_share_evaluations=0)
    holder = SimpleNamespace(tips=tips,audit=audit)
    last = round(PLAN['durationS']/step)*5
    record = dict(mode=info['mode'],kg=info['kg'],dt=step,mm=mm,calls=0,
                  minShare=1.,minPointN=1e9,first=None,firstState=None,maxPowerError=0.,
                  peakUse=0.,ready=None,gates=None)
    def measure(s,kin,local):
        wall,loads,error = wide.split(s,kin,local)
        i = record['calls']
        record['calls'] += 1
        if i<=last:
            tick,stage = divmod(i,5)
            low = min(loads)
            fraction = share(loads)
            record['minShare'] = min(record['minShare'],fraction)
            record['minPointN'] = min(record['minPointN'],low)
            record['peakUse'] = max(record['peakUse'],wall.utilization)
            record['maxPowerError'] = max(record['maxPowerError'],error)
            if i==0:
                record.update(startN=loads,startShare=fraction)
            if low<=0 or fraction<PLAN['share'] or wall.saturated:
                event = dict(tick=tick,stage=stage,pointN=low,share=fraction,
                             reason='separation' if low<=0 else 'share' if fraction<PLAN['share'] else 'saturation')
                if record['first'] is None:
                    record['first'] = event
                if stage==0:
                    record['firstState'] = event
                    raise Stop()
        return wall,[sum(loads[:2]),sum(loads[2:])],error

    def contact(*args):
        return rows.RowWorld.contact(holder,*args)

    with patch.object(rows,'evaluate_rows',measure),patch.object(rows.transition,'_contact_wrenches',contact), \
         patch.object(inputs,'adapt',return_value=(dyn,state,eyes,derived)):
        try:
            _,_,_,init = inputs.prepare(dyn,state,eyes,cfg)
        except Stop:
            require(record['firstState'] and record['calls']==5*record['firstState']['tick']+1,'Wrong stop')
        else:
            require(record['calls']==last+14 and audit['evaluations']==record['calls'],'Incomplete preparation')
            settle = init['settling']
            record.update(ready=init['ready'],gates=init['initialization_gates'],
                          endSpeed=settle['final_com_speed_m_per_s'],endSpin=settle['final_maximum_segment_angular_speed_rad_per_s'])
    require(record['maxPowerError']<1e-7,'Power mismatch')
    if mm==0:
        np.testing.assert_allclose(record['startN'],info['initialLoadsN'],atol=1e-8,rtol=0)
    record['passed'] = record['first'] is None and bool(record['ready'])
    return record


def batch(job):
    folder,mode,kg,step = job
    p = inputs.p
    original = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))[:3]
    start = prepare((original,folder,mode,kg))
    block = []
    for mm in PLAN['shiftsMm']:
        block.append(run((start,step,mm)))
        if mm==0:
            print(mode,kg,step,'zero',block[-1]['passed'],flush=True)
    print(mode,kg,step,[v['mm'] for v in block if v['passed']],flush=True)
    return start[0],block


def report(folders):
    identity = sources()
    jobs = [(folders[m],m,k,dt) for m,k,dt in product(PLAN['modes'],PLAN['kg'],PLAN['dt'])]
    with ProcessPoolExecutor(max_workers=12) as pool:
        batches = list(pool.map(batch,jobs,timeout=1800))
    starts,results = [],[]
    for info,block in batches:
        if not starts or info!=starts[-1]:
            starts.append(info)
        results.extend(block)
    require(len(starts)==6,'Unmatched starts across integration steps')
    require(len(results)==108 and sources()==identity,'Changed comparison')
    return dict(sources=identity,plan=PLAN,starts=starts,rows=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in [*PLAN['modes'],'output']:
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    result = report(vars(args))
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
