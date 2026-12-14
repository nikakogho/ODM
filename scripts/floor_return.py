"""Follow the virtual climb with the reversed length request and a final pause."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from math import exp,pi
from pathlib import Path

import numpy as np

from scripts import climb_range as previous

climb,require,read,ROOT = previous.climb,previous.require,previous.read,previous.ROOT
floor,drive,timed = climb.floor,climb.drive,climb.timed
OUTPUT = 'project/floor-return.json'
DURATION = 24.


def sources():
    identity = previous.sources()
    require(identity==read(previous.OUTPUT)['sources'],'Changed ascent')
    return {**identity,**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (previous.OUTPUT,'scripts/floor_return.py')}}


def schedule(t,start,match):
    if t<=climb.DURATION:
        return climb.schedule(t,start,match)
    # Only the request is reversed. The mechanical and electrical state
    # continues forward from the active pause at the top.
    length,rate = climb.schedule(max(0.,23.-t),start,match)
    return length,-rate


def run(args):
    kg,profile,dt = args
    ctx,m,cfg,match = climb.initial(kg,profile)
    scene,state,ports,_ = ctx
    d = scene.i21.a5b.drive
    radius,tail = d.capstan_radius_m,d.tail_tension_n
    ratio = exp(d.capstan_mu*2*pi*d.capstan_wraps)
    axis = state.axes['left']
    pose,start = drive.standing(m,cfg,tail)
    paid = start
    q = np.array([pose[k] for k in ('y','z','lower','upper')])
    v = np.zeros(4)
    ticks = round(scene.controller_period_s/dt)
    require(abs(ticks*dt-scene.controller_period_s)<1e-12 and ticks>0,'Sampling grid')
    reference = climb.OUTPUT if kg==90 else previous.OUTPUT
    ref = next(r for r in read(reference)['runs'] if r['dt']==dt and r['kg']==kg and r['profile']==profile)
    stats = dict(maxTrackMm=0.,maxCurrentA=0.,maxBusA=0.,maxPullN=0.,maxSpeed=0.,
                 maxAccelError=0.,maxDepthMm=0.,maxResidualJ=0.,maxDriveErrorJ=0.,
                 minWeakShareFree=1.,maxRiseMm=0.,maxGapMm=0.,minHoldLoadN=1e6,
                 peakReturnLoadN=0.,maxHoldLoadN=0.,maxHoldRate=0.,maxTempC=0.,
                 positiveFloorJ=0.,minReturnPullN=1e6,maxSlideMps=0.)
    loss = floor_work = work = heat = dc = link = pack = pack_loss = 0.
    trace,events = [],[]
    mode = stop = None
    released = landed = False
    top = None
    first_touch = None
    checked = 0
    for i in range(round(DURATION/dt)+1):
        t = i*dt
        goal,rate = schedule(t,start,match)
        speed = -axis.omega_rad_per_s*radius
        try:
            out,r = floor.advance(ctx,m,q,v,paid,speed,dt,.3)
        except ValueError as exc:
            if str(exc).startswith('Floor solve returned'):
                return dict(kg=kg,profile=profile,gearKg=30,mu=.3,dt=dt,end=t,stop=str(exc),
                            prefixChecked=checked,stats=stats,events=events,trace=trace)
            raise
        pull = float(r['pull'])
        if i==0:
            origin = r
            start_q = q.copy()
            require(abs(pull-tail)<1e-5 and max(abs(out))<1e-8,'Unbalanced initial state')
        rise = (r['com']-origin['com'])*1000
        gap = r['gap']*1000
        residual = r['energy']-origin['energy']-work+loss-floor_work
        rotor = d.output_inertia_kg_m2*axis.omega_rad_per_s**2
        error = dc-heat-rotor-link
        if mode!=r['mode']:
            mode = r['mode']
            events.append(dict(s=t,mode=mode,loadN=r['floor'],gapMm=gap,pullN=pull))
        for key,value in dict(maxTrackMm=abs(paid-goal)*1000,maxCurrentA=abs(axis.phase_current_a),
                maxPullN=pull,maxSpeed=abs(speed),maxAccelError=r['forceError'],maxDepthMm=-gap,
                maxResidualJ=abs(residual),maxDriveErrorJ=abs(error),maxRiseMm=rise,maxGapMm=gap,
                maxTempC=max(axis.motor_temperature_deg_c,axis.esc_temperature_deg_c)).items():
            stats[key] = max(stats[key],value)
        if t>=12:
            stats['peakReturnLoadN'] = max(stats['peakReturnLoadN'],r['floor'])
            stats['minReturnPullN'] = min(stats['minReturnPullN'],pull)
            if mode=='slide':
                stats['maxSlideMps'] = max(stats['maxSlideMps'],abs(r['slipSpeed']))
        if t>=23:
            stats['minHoldLoadN'] = min(stats['minHoldLoadN'],r['floor'])
            stats['maxHoldLoadN'] = max(stats['maxHoldLoadN'],r['floor'])
            stats['maxHoldRate'] = max(stats['maxHoldRate'],abs(v[0]))
        if mode=='free':
            released = True
            share = r['weak']/r['wall'] if r['wall'] else 0.
            stats['minWeakShareFree'] = min(stats['minWeakShareFree'],share)
            if share<.1:
                stop = 'wall share'
        elif released:
            if t<12:
                stop = 'unexpected contact during ascent'
            elif not landed:
                landed = True
                first_touch = dict(s=t,gapMm=gap,lowerRate=v[0],loadN=r['floor'])
        if not tail/ratio<=pull<=min(tail*ratio,d.maximum_line_tension_n,scene.maximum_line_tension_n):
            stop = 'traction or line force'
        if abs(speed)>scene.max_retrieval_speed_m_per_s or abs(axis.omega_rad_per_s*d.total_ratio)*30/pi>d.motor_speed_limit_rpm:
            stop = 'drive speed'
        if 3<=t<=12 and gap<=0:
            stop = 'no clearance'
        if i%round(.025/dt)==0 or stop:
            row = dict(s=t,loadN=r['floor'],gapMm=gap,wallN=r['wall'],pullN=pull,
                requestMm=(start-goal)*1000,actualMm=(start-paid)*1000,currentA=axis.phase_current_a,
                speed=speed,mode=mode)
            row.update(riseMm=rise,weakN=r['weak'],packJ=pack,lowerRate=v[0])
            if t<=12:
                require(row==ref['trace'][checked],'Changed ascent')
                checked += 1
                if t==12:
                    require((pack,dc,work,loss)==tuple(ref[k] for k in
                            ('packJ','dcJ','workJ','lossJ')),'Ascent ledger changed')
                    top = dict(packJ=pack,tailJ=2*tail*(start-paid),floorWorkJ=floor_work)
            trace.append(dict(row,shiftMm=(q[1]-start_q[1])*1000,frictionN=r['friction'],
                              rearN=r['rear'],frontN=r['front']))
        if stop or i==round(DURATION/dt):
            break
        if i%ticks==0:
            drive.request(scene,ports,axis,pull,rate,paid-goal,True)
        diag = ports.axis_update(scene,axis,pull,0.,state.bus_voltage_v,dt)
        if not -d.motor_brake_current_limit_a<=axis.phase_command_a<=diag['current_limit']:
            stop = 'current clipping'
            break
        travel = radius*diag['energy_port']['angle_rad']
        power = 2*diag['dc_power']
        amps,bus,_,limited = ports.battery_state(d,state.battery_soc,power)
        require(not limited and d.esc_min_bus_voltage_v<=bus<=d.esc_max_bus_voltage_v,'Bus limit')
        pack += dt*d.ocv_v(state.battery_soc)*amps
        pack_loss += dt*d.battery_resistance_ohm*amps**2
        state.bus_voltage_v = bus
        state.battery_soc -= amps*dt/(3600*d.battery_pack_capacity_a_h)
        stats['maxBusA'] = max(stats['maxBusA'],abs(amps))
        dc += power*dt
        heat += 2*dt*(diag['motor_loss']+diag['esc_loss']+diag['gearbox_loss'])
        link += 2*(pull-tail)*travel
        work += 2*pull*travel+dt*(r['power']+2*pull*speed)
        floor_work += r['work']
        stats['positiveFloorJ'] += max(0.,r['work'])
        loss += dt*r['loss']
        paid -= travel
        q += dt*out
        v = out
    if t<23:
        stats['minHoldLoadN'] = stats['maxHoldLoadN'] = stats['maxHoldRate'] = None
    if t<12:
        stats['minReturnPullN'] = None
    return dict(kg=kg,profile=profile,gearKg=30,mu=.3,dt=dt,end=t,stop=stop,
                prefixChecked=checked,stats=stats,events=events,trace=trace,
                top=top,firstTouch=first_touch,weightN=m.weight,positionChange=(q-start_q).tolist(),
                packJ=pack,packLossJ=pack_loss,dcJ=dc,driveLossJ=heat,rotorJ=rotor,
                differentialWorkJ=link,tailJ=2*tail*(start-paid),workJ=work,lossJ=loss,
                floorWorkJ=floor_work,deltaJ=r['energy']-origin['energy'],residualJ=residual)


def report():
    identity = sources()
    with ProcessPoolExecutor(max_workers=2) as pool:
        runs = list(pool.map(run,[(90,'middle',dt) for dt in timed.STEPS],timeout=600))
    require(identity==sources(),'Inputs changed')
    return dict(sources=identity,runs=runs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
