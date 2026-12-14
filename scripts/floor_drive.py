"""Unoccupied closed-loop line retrieval in the symmetric floor-transfer model."""
from math import exp,pi

import numpy as np
from scipy.optimize import brentq

from scripts import timed_transfer as timed

floor,prior,require = timed.floor,timed.prior,timed.require
slip = floor.kernel.slip


def standing(m,cfg,tail):
    """Find the first stance with equal tension either side of a stationary drive."""
    pose = m.balance(0.)
    s = slip.location(m,pose)
    anchor = timed.path.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0]
    dx = anchor[0]-cfg['geometry']['left_eye_lower_local_m'][0]
    def sample(f):
        q = slip.advance(m,f,.3,s)
        return q,prior.equal.line.measure(m,q,f,cfg['cable'],dx)
    f = brentq(lambda x:sample(x)[1][1]-tail,0.,.2)
    q,(paid,pull,_) = sample(f)
    require(abs(pull-tail)<1e-7 and q['direction']==0,'Unexpected initial contact')
    return q,paid


def clamp(x,limit):
    return min(limit,max(-limit,x))


def request(scene,ports,axis,pull,rate,error,trim):
    """Use the transition speed loop with measured load and an optional position term."""
    d = scene.i21.a5b.drive
    r = d.capstan_radius_m
    speed = -rate+(scene.cable_position_gain_per_s*error if trim else 0.)
    speed = clamp(speed,scene.max_retrieval_speed_m_per_s)
    axis.command_speed_m_per_s += clamp(speed-axis.command_speed_m_per_s,
        scene.max_retrieval_acceleration_m_per_s2*scene.controller_period_s)
    diff = axis.command_speed_m_per_s/r-axis.omega_rad_per_s
    alpha = clamp(scene.axis_speed_servo_bandwidth_per_s*diff,scene.max_retrieval_acceleration_m_per_s2/r)
    torque = max(0.,pull-d.tail_tension_n)*r+d.output_inertia_kg_m2*alpha
    axis.phase_command_a = ports.current_command(torque,axis,d) if abs(torque)>1e-9 else 0.


def replay(ctx,m,cfg,target,dt,trim):
    scene,state,ports,_ = ctx
    d = scene.i21.a5b.drive
    radius,tail = d.capstan_radius_m,d.tail_tension_n
    ratio = exp(d.capstan_mu*2*pi*d.capstan_wraps)
    axis = state.axes['left']
    require(axis.omega_rad_per_s==axis.phase_current_a==axis.command_speed_m_per_s==0.,'Initial motion')
    pose,start = standing(m,cfg,tail)
    q = np.array([pose[k] for k in ('y','z','lower','upper')])
    v = np.zeros(4)
    ticks = round(scene.controller_period_s/dt)
    require(ticks>0 and abs(ticks*dt-scene.controller_period_s)<1e-12,'Sampling grid')
    paid = start
    stats = dict(maxTrackMm=0.,maxCurrentA=0.,maxBusA=0.,maxPullN=0.,minPullN=1e9,
                 maxSpeed=0.,minBusV=1e9,maxAccelError=0.,maxDepthMm=0.,maxResidualJ=0.,
                 maxDriveErrorJ=0.,maxWallN=0.,maxPositiveFloorJ=0.,minWeakShareFree=1.)
    trace,events = [],[]
    intervals = [dict(busJ=0.,copperJ=0.,stillS=0.,clipSteps=0) for _ in range(4)]
    packJ = packLossJ = 0.
    phase = None
    loss = work = floor_work = dc = heat = link = 0.
    limit = None
    for i in range(round(3/dt)+1):
        t = i*dt
        goal,rate = floor.schedule(t,start,target,.01)
        speed = -axis.omega_rad_per_s*radius
        out,r = floor.advance(ctx,m,q,v,paid,speed,dt,.3)
        pull = float(r['pull'])
        if i==0:
            origin = r
            require(abs(pull-tail)<1e-5 and max(abs(out))<1e-8,'Unbalanced drive start')
        residual = r['energy']-origin['energy']-work+loss-floor_work
        rotor = d.output_inertia_kg_m2*axis.omega_rad_per_s**2
        drive_error = dc-heat-rotor-link
        for key,value in dict(maxTrackMm=1000*abs(paid-goal),maxCurrentA=abs(axis.phase_current_a),
                maxPullN=pull,maxSpeed=abs(speed),maxAccelError=r['forceError'],maxDepthMm=-1000*r['gap'],
                maxResidualJ=abs(residual),maxDriveErrorJ=abs(drive_error),maxWallN=r['wall']).items():
            stats[key] = max(stats[key],value)
        stats['minPullN'] = min(stats['minPullN'],pull)
        if r['mode']=='free':
            share = r['weak']/r['wall'] if r['wall'] else 0.
            stats['minWeakShareFree'] = min(stats['minWeakShareFree'],share)
        if phase!=r['mode']:
            phase = r['mode']
            events.append(dict(s=t,mode=phase,loadN=r['floor']))
        if i%round(.025/dt)==0:
            trace.append(dict(s=t,loadN=r['floor'],gapMm=r['gap']*1000,wallN=r['wall'],pullN=pull,
                    requestMm=(start-goal)*1000,actualMm=(start-paid)*1000,currentA=axis.phase_current_a,
                    speed=speed,mode=phase))
        if not tail/ratio<=pull<=min(tail*ratio,d.maximum_line_tension_n,scene.maximum_line_tension_n):
            limit = 'traction or line force'
        elif abs(speed)>scene.max_retrieval_speed_m_per_s or abs(axis.omega_rad_per_s*d.total_ratio)*30/pi>d.motor_speed_limit_rpm:
            limit = 'speed'
        elif r['mode']=='free' and stats['minWeakShareFree']<.1:
            limit = 'wall share after release'
        if limit or i==round(3/dt):
            break
        if i%ticks==0:
            request(scene,ports,axis,pull,rate,paid-goal,trim)
        diag = ports.axis_update(scene,axis,pull,0.,state.bus_voltage_v,dt)
        motion = diag['energy_port']
        travel = radius*motion['angle_rad']
        power = 2*diag['dc_power']
        amps,bus,_,limited = ports.battery_state(d,state.battery_soc,power)
        require(not limited and d.esc_min_bus_voltage_v<=bus<=d.esc_max_bus_voltage_v,'Bus limit')
        part = intervals[int(t>=1)+int(t>=1.5)+int(t>=2.5)]
        part['busJ'] += dt*power
        part['copperJ'] += dt*2*d.motor_resistance_ohm*axis.phase_current_a**2
        if not -d.motor_brake_current_limit_a<=axis.phase_command_a<=diag['current_limit']:
            part['clipSteps'] += 1
        if motion['mode']=='HOLD':
            part['stillS'] += dt
        packJ += dt*d.ocv_v(state.battery_soc)*amps
        packLossJ += dt*d.battery_resistance_ohm*amps**2
        state.bus_voltage_v = bus
        state.battery_soc -= amps*dt/(3600*d.battery_pack_capacity_a_h)
        stats['maxBusA'] = max(stats['maxBusA'],abs(amps))
        stats['minBusV'] = min(stats['minBusV'],bus)
        # Both axes follow one symmetric state. Account for the tail work
        # separately and retain the cable's change of stiffness with length.
        dc += power*dt
        heat += 2*dt*(diag['motor_loss']+diag['esc_loss']+diag['gearbox_loss'])
        link += 2*(pull-tail)*travel
        work += 2*pull*travel+dt*(r['power']+2*pull*speed)
        floor_work += r['work']
        stats['maxPositiveFloorJ'] += max(0.,r['work'])
        loss += dt*r['loss']
        paid -= travel
        q += dt*out
        v = out
    return dict(dt=dt,trim=trim,tailN=tail,startMm=start*1000,initialFloorN=origin['floor'],
        initialWeightN=m.weight,period=scene.controller_period_s,positionGain=scene.cable_position_gain_per_s,
        stats=stats,events=events,trace=trace,end=t,stop=limit,dcJ=dc,driveLossJ=heat,shaftJ=rotor,
        packJ=packJ,packLossJ=packLossJ,intervals=intervals,
        differentialWorkJ=link,tailJ=2*tail*(start-paid),workJ=work,bodyLossJ=loss,
        floorWorkJ=floor_work,deltaJ=r['energy']-origin['energy'],residualJ=residual)
