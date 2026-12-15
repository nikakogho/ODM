"""Compare incoming/outgoing mean velocity with the original virtual floor replay."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from math import exp,pi
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts import contact_work as work

prior,require,read,DT = work.cases,work.require,work.read,work.DT
step,PLAN,EVENT = prior.step,prior.PLAN,prior.EVENT
LABELS = ('original','faster')


def sources():
    pin = work.sources()
    require(read(work.OUTPUT)['sources']==pin,'Changed coupled study')
    return {**pin,**{k:sha256((prior.ROOT/k).read_bytes()).hexdigest()
            for k in (work.OUTPUT,'scripts/free_motion_cases.py')}}


def position(q,v,out,mode,mean):
    # The contact law constrains the outgoing velocity. Preserve its position
    # update on every step with contact, including the first impulse.
    return q+DT*((v+out)/2 if mean and mode=='free' else out)


def solve(ctx,m,q,v,paid,speed,mu,axis,capacity,initial,mean):
    # Same force iteration as floor_line_step.coupled. Return the actual
    # candidate position so the line and body use the same displacement.
    radius = ctx[0].i21.a5b.drive.capstan_radius_m
    out,r,lines = initial
    pull = float(r['pull'])
    loads = None
    for count in range(1,21):
        if loads is not None:
            out,r,_ = step.body(ctx,m,q,v,paid,speed,mu,loads)
        new,diag,travel = step.drive(ctx,axis,pull,capacity)
        end_q = position(q,v,out,r['mode'],mean)
        _,_,end = step.body(ctx,m,end_q,out,paid-travel,-radius*new.omega_rad_per_s,mu)
        proposed = {}
        tensions = []
        flux = loss = mismatch = 0.
        for side,eye in zip(step.SIDES,ctx[2].eyes,strict=True):
            a,b = lines[side],end[side]
            p,z = a['energy_port'],b['energy_port']
            t,d,f = step.law(p,z,b['chord']-a['chord']+travel)
            tensions.append(t)
            proposed[side] = t*step.gradient(a,b,eye,q,end_q)
            flux += f
            loss += d-DT*p['damping_power_w']
            if loads is not None:
                applied = loads[side][[1,2,3]]@(end_q-q)[:3]
                mismatch += abs(z['stored_energy_j']-p['stored_energy_j']+applied-pull*travel+d-f)
        target = sum(tensions)/2
        require(abs(tensions[0]-tensions[1])<1e-7,'Broken symmetry')
        if loads is not None:
            error = max(abs(target-pull),*(float(max(abs(proposed[s]-loads[s]))) for s in step.SIDES))
            if error<1e-7 and mismatch<1e-10:
                return end_q,out,r,new,diag,travel,pull,flux,loss+DT*r['loss'],mismatch
        pull,loads = target,proposed
    raise ValueError('Line solve did not converge')


def run(initial,m,snapshot,ramp,mean):
    started = perf_counter()
    ctx = initial[0],deepcopy(initial[1]),initial[2],initial[3]
    scene,state,ports,_ = ctx
    d = scene.i21.a5b.drive
    radius,tail = d.capstan_radius_m,d.tail_tension_n
    ratio = exp(d.capstan_mu*2*pi*d.capstan_wraps)
    low = tail/ratio
    high = min(tail*ratio,d.maximum_line_tension_n,scene.maximum_line_tension_n)
    axis = type(state.axes['left'])(**snapshot['axis'])
    state.bus_voltage_v,state.battery_soc = snapshot['bus'],snapshot['soc']
    q,v = np.array(snapshot['q']),np.array(snapshot['v'])
    paid,mu = snapshot['paid'],snapshot['mu']
    origin,energy_in,loss,floor = (snapshot[k] for k in ('origin','work','loss','floor'))
    ticks = round(PLAN['period']/DT)
    last = round(PLAN['observeS']/DT)
    rotor = d.output_inertia_kg_m2*axis.omega_rad_per_s**2
    dc = heat = link = 0.
    stop = rejected = None
    trace,errors,states,checks = [],[],[],[]
    for i in range(last+1):
        if perf_counter()-started>PLAN['caseSeconds']:
            raise TimeoutError('Case budget')
        speed = -radius*axis.omega_rad_per_s
        incoming = step.body(ctx,m,q,v,paid,speed,mu)
        _,r,lines = incoming
        pull = float(r['pull'])
        errors.append(r['energy']-origin-energy_in+loss-floor)
        states.append([*q,*v,paid,lines['left']['energy_port']['extension_m']])
        require(r['gap']*1000>-1e-6 and r['forceError']<1e-7,'Depth or acceleration check')
        if r['mode']=='free' and (r['wall']<=0 or r['weak']/r['wall']<.1):
            stop = 'wall share'
        if not low<=pull<=high:
            stop = 'traction or line force'
        if abs(speed)>scene.max_retrieval_speed_m_per_s or abs(axis.omega_rad_per_s*d.total_ratio)*30/pi>d.motor_speed_limit_rpm:
            stop = 'drive speed'
        if not stop and i<last:
            if i%ticks==0:
                axis.phase_command_a = 0.
                capacity = min(PLAN['capNm'],prior.line.cases._smoothstep(i*DT/ramp)*d.brake_output_torque_n_m)
            end_q,out,solved,new,diag,travel,force,flux,dissipation,mismatch = solve(
                ctx,m,q,v,paid,speed,mu,axis,capacity,incoming,mean)
            if not low<=force<=high:
                stop = 'applied pull below traction interval' if force<low else 'applied pull above traction interval'
                rejected = dict(index=i,incomingN=pull,proposedN=force,floorN=low)
            else:
                r = solved
        row = [(round(EVENT/DT)+i)*DT,r['com'],r['gap'],r['floor'],r['wall'],r['weak'],pull,
               speed,v[0],max(abs(v[2:])),r['work'],r['front'],r['rear']]
        trace.append(row)
        if stop or i==last:
            row.extend([0.]*5)
            break
        axis = new
        port = diag['energy_port']
        row.extend([2*port['brake_work_j'],port['angle_rad'],capacity,axis.phase_current_a,port['residual_j']])
        require(-d.motor_brake_current_limit_a<=axis.phase_command_a<=diag['current_limit']
                and abs(port['load_work_j']-(force-tail)*travel)<1e-10,'Drive check')
        amps,bus,_,limited = ports.battery_state(d,state.battery_soc,2*diag['dc_power'])
        require(not limited and d.esc_min_bus_voltage_v<=bus<=d.esc_max_bus_voltage_v,'Bus check')
        state.bus_voltage_v = bus
        state.battery_soc -= amps*DT/(3600*d.battery_pack_capacity_a_h)
        energy_in += 2*force*travel+flux
        loss += dissipation
        floor += r['work']
        paid -= travel
        dc += 2*DT*diag['dc_power']
        heat += 2*(DT*(diag['motor_loss']+diag['esc_loss']+diag['gearbox_loss'])+port['brake_work_j'])
        link += 2*(force-tail)*travel
        error = dc-heat-link-(d.output_inertia_kg_m2*axis.omega_rad_per_s**2-rotor)
        checks.append([r['mode']=='free',force,r['forceError'],mismatch,error])
        q,v = end_q,out
    return dict(trace=np.array(trace),errors=np.array(errors),states=np.array(states),checks=np.array(checks),
                info=json.dumps(dict(stop=stop,rejected=rejected,lower=low,upper=high,ramp=ramp,mean=mean),
                                allow_nan=False))


def generate(approach,control,folder):
    pin = sources()
    previous = read(work.OUTPUT)
    raw = (approach/'snapshot.json').read_bytes()
    require(sha256(raw).hexdigest()==previous['stateHash'] and work.report(control)==previous,
            'Different restart')
    snapshot = json.loads(raw)
    ctx,m,_,_ = prior.line.cases.replay.climb.initial(PLAN['kg'],PLAN['profile'])
    folder.mkdir()
    hashes = {}
    for mean in (False,True):
        for name in LABELS:
            ref = previous['rows'][name]
            key = name+('-mean' if mean else '-control')
            result = run(ctx,m,snapshot,ref['rampS'],mean)
            info = json.loads(result['info'])
            if not mean:
                with np.load(control/(name+'-coupled.npz'),allow_pickle=False) as data:
                    require(all(np.array_equal(result[k],data[k]) for k in ('trace','errors'))
                            and info['stop']==ref['coupled']['stop']
                            and info['rejected']==ref['coupled']['rejected'],'Different control')
            print(key,len(result['trace']),max(abs(result['errors'])),info,flush=True)
            path = folder/(key+'.npz')
            with path.open('xb') as fp:
                np.savez_compressed(fp,**result)
            hashes[key] = sha256(path.read_bytes()).hexdigest()
    require(pin==sources(),'Changed inputs')
    with (folder/'manifest.json').open('x',encoding='utf8') as fp:
        json.dump(dict(sources=pin,stateHash=previous['stateHash'],hashes=hashes,
                       radiusM=ctx[0].i21.a5b.drive.capstan_radius_m),fp,allow_nan=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('approach','control','folder'):
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    generate(args.approach,args.control,args.folder)
