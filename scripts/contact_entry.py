"""Replace the active settling wall with the frozen four-point model from time zero."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

from scripts import midpoint as mid

ROOT,READ,require,wide,prior,V = mid.ROOT,mid.READ,mid.require,mid.wide,mid.prior,mid.V
OUTPUT = 'project/contact-entry.json'
PLAN = dict(modes=['reference','allocated'],kg=[60,90,120],dt=[.00025,.0005,.001],seconds=4,
            finalSeconds=1,share=.1,ratio=.5,
            scope='Direct preparation with the same four points throughout. No ascent or ground.')


def sources():
    d = READ(mid.OUTPUT)
    require(mid.sources()==d['sources'] and mid.PLAN==d['plan'],'Changed midpoint test')
    return {**d['sources'],mid.OUTPUT:sha256((ROOT/mid.OUTPUT).read_bytes()).hexdigest(),
            'scripts/contact_entry.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def setup(folder,mode,kg):
    if kg==90:
        cfg = mid.config(folder,mode)
        target = READ(mid.OUTPUT)['starts'][mode]
        offset,tips = mid.prediction(READ(mid.source.OUTPUT),mode,'predicted')
    else:
        cfg = READ(folder/'shared'/f'{kg}-0-250.json')['raw']['inputs']
        target, = [r for r in READ(prior.OUTPUT)['starts'] if r['kg']==kg and r['mode']==mode]
        tips,offset = mid.source.layout(READ(mid.source.study.OUTPUT)['starts'],mode,kg,'translated')
    require(prior.DIGEST(cfg)==target['inputHash'],'Changed configuration')
    return cfg,tips,offset


def acceptable(loads,saturated):
    return min(loads)>0 and prior.share(loads)>=PLAN['share'] and not saturated


def batch(job):
    folder,mode,kg,dt = job
    cfg,tips,offset = setup(folder,mode,kg)
    inputs = prior.inputs
    p = inputs.p
    original = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))[:3]
    # Change only the integration step in the archived initialization.
    control = dict(cfg,initialization=dict(settle_duration_s=PLAN['seconds'],settle_dt_s=dt))
    steps = round(PLAN['seconds']/dt)
    final = 5*round((PLAN['seconds']-PLAN['finalSeconds'])/dt)
    r = dict(kg=kg,mode=mode,dt=dt,offsetMm=offset,inputHash=prior.DIGEST(cfg),
             calls=0,firstGoodTick=None,lastBadTick=None,lossTicks=[],firstTouchTick=None,lossReasons=[],samples=[],peakUse=0.,maxPowerError=0.,
             peakRowN=0.,peakStateRowN=0.,peakWallN=0.,peakPointN=0.,badAfterFirst=0,lastMinPointN=1e10,lastMinShare=1.,peakDepthMm=0.,badChecks=0,tailBadChecks=0)
    soft = None
    previous = False
    def contact(scene,context,body,force,moment):
        nonlocal soft,previous
        require(not context.ground_contact_enabled and not context.brace_fraction
                and context.wall_contact_enabled,'Unexpected support regime')
        if soft is None:
            soft = replace(scene,wall_stiffness_n_per_m=scene.wall_stiffness_n_per_m*PLAN['ratio'])
        kin = V._kinematics(scene.i21.a5b.body,body)
        wall,loads,error = wide.split(soft,kin,tips)
        i = r['calls']
        r['calls'] += 1
        zero = wide.rows.ZERO
        ground = wide.rows.transition.ContactWrench(
            force_n=zero,torque_about_lower_n_m=zero,moment_about_com_n_m=zero,
            cop_world_m=(kin['com'][0],scene.ground_plane_y_m,kin['com'][2]),
            normal_n=0.,penetration_m=0.,utilization=0.,saturated=False)
        output = zero,zero,ground,wall,0.,0.
        if i>5*steps:
            return output
        tick,stage = divmod(i,5)
        ok = acceptable(loads,wall.saturated)
        r['badChecks'] += int(not ok)
        r['badAfterFirst'] += int(not ok and r['firstGoodTick'] is not None)
        row_max = max(sum(loads[:2]),sum(loads[2:]))
        r['peakRowN'] = max(row_max,r['peakRowN'])
        r['peakWallN'] = max(wall.normal_n,r['peakWallN'])
        r['peakPointN'] = max(max(loads),r['peakPointN'])
        if stage==0 and row_max>r['peakStateRowN']:
            r.update(peakStateRowN=row_max,peakStateTick=tick)
        r['peakUse'] = max(r['peakUse'],wall.utilization)
        r['peakDepthMm'] = max(r['peakDepthMm'],1000*wall.penetration_m)
        r['maxPowerError'] = max(r['maxPowerError'],error)
        if i>=final:
            r['lastMinShare'] = min(r['lastMinShare'],prior.share(loads))
            r['lastMinPointN'] = min(r['lastMinPointN'],min(loads))
            r['tailBadChecks'] += int(not ok)
        if i==0:
            r.update(startN=loads,depthMm=[1000*(x[2]-scene.wall_plane_z_m)
                    for x in wide.model.world_points(kin,tips)],startGood=ok)
        if stage==0:
            if wall.normal_n>0 and r['firstTouchTick'] is None:
                r['firstTouchTick'] = tick
            if tick%round((.005 if tick*dt<=.5 else .05)/dt)==0:
                r['samples'].append([round(tick*dt*1000,3),round(sum(loads[:2]),5),round(sum(loads[2:]),5)])
            if ok and r['firstGoodTick'] is None:
                r['firstGoodTick'] = tick
            if not ok:
                r['lastBadTick'] = tick
                if previous:
                    r['lossTicks'].append(tick)
                    r['lossReasons'].append('separation' if min(loads)<=0 else 'share'
                                            if prior.share(loads)<PLAN['share'] else 'saturation')
            previous = ok
        return output

    with patch.object(wide.rows.transition,'_contact_wrenches',contact):
        _,state,_,init = inputs.prepare(*original,control)
    require(r['calls']==5*steps+14 and r['maxPowerError']<1e-9,'Incomplete preparation or power error')
    r.update(ready=init['ready'],gates=init['initialization_gates'],
             endHash=prior.DIGEST(state.body_state_26),continuous=r['badChecks']==0 and init['ready'],
             lateHold=r['tailBadChecks']==0 and init['ready'])
    print(mode,kg,dt,r['firstGoodTick'],r['lastBadTick'],r['lossReasons'][:5],r['ready'],flush=True)
    return r


def report(args):
    identity = sources()
    jobs = [(args[m],m,k,t) for m,k,t in product(PLAN['modes'],PLAN['kg'],PLAN['dt'])]
    with ProcessPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(batch,jobs,timeout=600))
    require(len(results)==18 and sources()==identity,'Incomplete study')
    return dict(plan=PLAN,sources=identity,rows=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in [*PLAN['modes'],'output']:
        parser.add_argument('--'+k,type=Path,required=True)
    args = parser.parse_args()
    data = report(vars(args))
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
