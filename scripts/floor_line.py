"""Matched line integration comparison after interruption in an unoccupied model."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from math import exp,pi
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts import floor_line_step as step

restart,require,DT = step.restart,step.require,step.DT
cases,PLAN,EVENT = restart.cases,restart.PLAN,restart.EVENT
OUTPUT = 'project/floor-line.json'


def sources():
    return {**restart.sources(),**{k:sha256((restart.ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/floor_line_step.py','scripts/floor_line.py',
                      'simulation/src/odm_sim/stage10b_guides_terminations_capstan_storage.py')}}


def replay(initial,m,snapshot,trial):
    started = perf_counter()
    ctx = initial[0],deepcopy(initial[1]),initial[2],initial[3]
    scene,state,ports,_ = ctx
    drive = scene.i21.a5b.drive
    radius,tail = drive.capstan_radius_m,drive.tail_tension_n
    ratio = exp(drive.capstan_mu*2*pi*drive.capstan_wraps)
    low = tail/ratio
    high = min(tail*ratio,drive.maximum_line_tension_n,scene.maximum_line_tension_n)
    axis = type(state.axes['left'])(**snapshot['axis'])
    state.bus_voltage_v,state.battery_soc = snapshot['bus'],snapshot['soc']
    q,v = np.array(snapshot['q']),np.array(snapshot['v'])
    paid,mu = snapshot['paid'],snapshot['mu']
    origin,work,loss,floor = (snapshot[k] for k in ('origin','work','loss','floor'))
    ticks = round(PLAN['period']/DT)
    capacity = max_mismatch = max_error = 0.
    max_iterations = 0
    trace,errors,applied,extensions = [],[],[],[]
    terms = []
    last = round(PLAN['observeS']/DT)
    stop = None
    for i in range(last+1):
        if perf_counter()-started>PLAN['caseSeconds']:
            raise TimeoutError('Case budget exceeded')
        speed = -radius*axis.omega_rad_per_s
        initial_step = step.body(ctx,m,q,v,paid,speed,mu)
        out,r,lines = initial_step
        pull = float(r['pull'])
        x = lines['left']
        port = x['energy_port']
        extensions.append(port['extension_m'])
        elastic = port['stiffness_n_per_m']*port['extension_m']
        damping = port['damping_n_s_per_m']*(x['radial']-x['payout'])
        terms.append(dict(radialMps=x['radial'],elasticN=elastic,dampingN=damping))
        require(abs((max(0.,elastic+damping) if elastic else 0.)-pull)<1e-6,
                'Instantaneous force mismatch')
        errors.append(r['energy']-origin-work+loss-floor)
        if r['mode']=='free' and (r['wall']<=0 or r['weak']/r['wall']<.1):
            stop = 'wall share'
        if not low<=pull<=high:
            stop = 'traction or line force'
        if abs(speed)>scene.max_retrieval_speed_m_per_s or abs(axis.omega_rad_per_s*drive.total_ratio)*30/pi>drive.motor_speed_limit_rpm:
            stop = 'drive speed'
        terminal = stop is not None or i==last
        if not terminal:
            if i%ticks==0:
                axis.phase_command_a = 0.
                fraction = cases._smoothstep(i*DT/PLAN['ramp'])
                capacity = min(PLAN['capNm'],fraction*drive.brake_output_torque_n_m)
            if trial:
                out,r,new,diag,travel,force,flux,dissipation,count,mismatch = step.coupled(
                    ctx,m,q,v,paid,speed,mu,axis,capacity,initial_step)
                max_iterations = max(max_iterations,count)
                max_mismatch = max(max_mismatch,mismatch)
            else:
                force = pull
                new,diag,travel = step.drive(ctx,axis,pull,capacity)
                flux = DT*(r['power']+2*pull*speed)
                dissipation = DT*r['loss']
            require(low<=force<=high,'Applied pull outside traction interval')
            applied.append(force)
        max_error = max(max_error,r['forceError'])
        row = [(round(EVENT/DT)+i)*DT,r['com'],r['gap'],r['floor'],r['wall'],r['weak'],pull,
               speed,v[0],max(abs(v[2:])),r['work'],r['front'],r['rear']]
        trace.append(row)
        if terminal:
            row.extend([0.]*5)
            break
        axis = new
        port = diag['energy_port']
        row.extend([2*port['brake_work_j'],port['angle_rad'],capacity,axis.phase_current_a,port['residual_j']])
        require(-drive.motor_brake_current_limit_a<=axis.phase_command_a<=diag['current_limit']
                and abs(port['load_work_j']-(force-tail)*travel)<1e-10,'Drive check failed')
        amps,bus,_,limited = ports.battery_state(drive,state.battery_soc,2*diag['dc_power'])
        require(not limited and drive.esc_min_bus_voltage_v<=bus<=drive.esc_max_bus_voltage_v,'Bus limit')
        state.bus_voltage_v = bus
        state.battery_soc -= amps*DT/(3600*drive.battery_pack_capacity_a_h)
        work += 2*force*travel+flux
        loss += dissipation
        floor += r['work']
        paid -= travel
        q += DT*out
        v = out
    data = np.array(trace)
    require(np.isfinite(data).all() and np.isfinite(errors).all() and len(data)>1,'Invalid trace')
    cols = dict(zip(cases.COLUMNS,data.T,strict=True))
    touch = np.flatnonzero(cols['floorN'][:-1]>1e-7)
    j = int(touch[0]) if len(touch) else None
    n = len(trace)-1
    bound = restart.read(restart.REFERENCE)['bodyLimitJ']
    bad = np.flatnonzero(np.abs(errors)>=bound)
    def point(k):
        return dict(afterS=k*DT,errorJ=errors[k],pullN=cols['pullN'][k],
                    extensionMm=1000*extensions[k],payoutMps=cols['speed'][k],**terms[k])
    peak = int(np.argmax(np.abs(errors)))
    summary = dict(traceHash=sha256(data.tobytes()).hexdigest(),samples=len(data),stop=stop,
        contact=point(j) if j is not None else None,atEvent=point(0),end=point(n),
        windowS=(n-j)*DT if j is not None else None,peak=point(peak),
        firstExcess=point(int(bad[0])) if len(bad) else None,intervalWithinBound=not len(bad),
        maxIterations=max_iterations,maxCableMismatchJ=max_mismatch if trial else None,
        maxAppliedDifferenceN=float(max(abs(np.array(applied)-cols['pullN'][:-1]))),
        maxAccelError=max_error,minGapMm=min(cols['gapM'])*1000,
        maxRotorErrorJ=max(abs(cols['rotorErrorJ'])),maxCapacityNm=max(cols['appliedNm']),
        minAppliedN=min(applied),tractionFloorN=low)
    require(max_error<1e-7 and summary['minGapMm']>-1e-6 and summary['maxRotorErrorJ']<1e-9,
            'Numerical check failed')
    return summary,data,np.array(errors)


def verify(base,errors,record):
    expected = restart.reference()
    require(base['traceHash']==expected['traceHash'] and base['stop']==expected['stop']
            and len(errors)==len(record['errors'])==1+round((expected['endS']-EVENT)/DT)
            and np.max(np.abs(errors-record['errors']))<1e-8
            and abs(base['peak']['errorJ']-expected['audit']['peak']['errorJ'])<1e-8,
            'Original trajectory did not reproduce')


def compare(folder):
    pin = sources()
    raw = (folder/'state.json').read_bytes()
    record = json.loads(raw)
    require(record['sources']==restart.sources(),'Stale snapshot')
    ctx,m,_,_ = cases.replay.climb.initial(PLAN['kg'],PLAN['profile'])
    before,_,errors = replay(ctx,m,record['snapshot'],False)
    print('Original',before,flush=True)
    verify(before,errors,record)
    after,trace,trial_errors = replay(ctx,m,record['snapshot'],True)
    print('Trial',after,flush=True)
    require(pin==sources(),'Changed sources')
    with (folder/'trial.npz').open('xb') as stream:
        np.savez_compressed(stream,trace=trace,columns=cases.COLUMNS,errors=trial_errors)
    return dict(sources=pin,stateHash=sha256(raw).hexdigest(),plan=PLAN,eventS=EVENT,
                bodyLimitJ=restart.read(restart.REFERENCE)['bodyLimitJ'],
                matchedErrors=len(errors),maxRestartDifferenceJ=float(max(abs(errors-record['errors']))),
                original=before,trial=after,gridAgreement=None,hardwareVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = compare(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
