"""Audit the one-motor virtual ascent against the synchronized two-motor runs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import single_motor_cases as cases

prior,ROOT,READ = cases.prior,cases.ROOT,cases.READ
require,low = prior.require,prior.low
OUTPUT = 'project/single-motor.json'


def sources():
    return {**cases.sources(),'scripts/single_motor.py':sha256((ROOT/'scripts/single_motor.py').read_bytes()).hexdigest()}


def channel(path):
    with np.load(path.with_suffix('.motor.npz'),allow_pickle=False) as saved:
        values = saved['values']
        require(str(saved['digest'])==sha256(path.read_bytes()).hexdigest() and
                tuple(saved['columns'])==cases.COLUMNS and np.isfinite(values).all(),'Invalid trace')
        pars = json.loads(str(saved['parameters']))
    base = pars['base']
    for k,v in base.items():
        expected = v/2 if k in cases.HALF else 2*v if k in cases.DOUBLE else v
        require(expected==pars['branch'][k],'Unexpected change to '+k)
    return base,dict(zip(cases.COLUMNS,values.T,strict=True))


def follow(request,dt,tau):
    current = 0.
    out = []
    for value in request:
        current += (float(value)-current)/tau*dt
        out.append(current)
    return np.array(out)


def heat(start,power,dt,capacity,resistance,ambient):
    temp = start
    out = []
    for value in power:
        temp += (float(value)-(temp-ambient)/resistance)/capacity*dt
        out.append(temp)
    return np.array(out)


def close(a,b):
    np.testing.assert_allclose(a,b,atol=1e-8,rtol=1e-10)


def rms_window(x,dt):
    n = round(1/dt)
    require(len(x)>=n,'No complete second')
    summed = np.r_[0.,np.cumsum(x*x)]
    means = (summed[n:]-summed[:-n])/n
    k = int(np.argmax(means))
    return float(np.sqrt(means[k])),k*dt


def channel_check(d,z,raw,tr):
    # Independently reconstruct one electrical current, one heat state per
    # component and the summed mechanical equation at every integration step.
    dt = raw['dt_s']
    fr = raw['frames'][0]
    ratio = d['gearbox_ratio']*d['belt_ratio']
    radius,kt = d['capstan_radius_m'],d['motor_kt_n_m_per_a']
    speed = tr['speed_left']/radius
    close(z['time'],tr['time_s'][:-1])
    close(z['tension'],tr['left_n'][:-1]+tr['right_n'][:-1])
    close(z['command'],tr['sent_left'][:-1]+tr['sent_right'][:-1])
    limits = np.full(len(z['time']),d['motor_phase_current_limit_a'])
    for label,key in [('motor','temperature'),('esc','esc')]:
        th = np.r_[fr[label+'_temperature_deg_c']['right'],z[key][:-1]]
        end = d[label+'_shutdown_deg_c']
        frac = np.clip((end-th)/(end-d[label+'_derate_start_deg_c']),0,1)
        limits = np.minimum(limits,frac*d['motor_phase_current_limit_a'])
    available = z['bus']*d['esc_modulation']-abs(speed[:-1])*ratio*d['motor_ke_v_s_per_rad']
    limits = np.minimum(limits,np.maximum(0.,available/d['motor_resistance_ohm']))
    requested = np.clip(z['command'],-d['motor_brake_current_limit_a'],limits)
    current = follow(requested,dt,d['current_loop_tau_s'])
    close(current,z['current'])
    copper = d['motor_resistance_ohm']*current**2
    torque = kt*current
    close(z['copper'],copper*dt)
    close(z['motorWork'],z['angle']*ratio*torque)
    terminal = z['motorWork']/dt+copper
    eff = d['esc_efficiency']
    dc = np.where(terminal>=0,terminal/eff,terminal*eff)+d['esc_idle_power_w']
    close(z['dc'],dc)
    for label,key,power in [('motor','temperature',copper+z['drag']/dt),('esc','esc',dc-terminal)]:
        temp = heat(fr[label+'_temperature_deg_c']['right'],power,dt,d[label+'_thermal_capacitance_j_per_k'],
                    d[label+'_thermal_resistance_k_per_w'],d['ambient_deg_c'])
        close(temp,z[key])
        close(temp[-1],raw['frames'][-1][label+'_temperature_deg_c']['left'])
    # A single summed equation uses twice the mechanical inertia and retains
    # both load paths. The electrical drag term belongs to only one motor.
    eta = d['gearbox_motoring_efficiency']
    inertia = 2*d['output_inertia_kg_m2']
    brake = 2*d['brake_input_torque_n_m']*ratio*eta
    drag = d['motor_no_load_current_a']*kt
    load = (z['tension']-2*d['tail_tension_n'])*radius
    def check(w,m,l,b):
        v = cases.cases.drive.e.gearbox_step(inertia,float(w),float(m),ratio,eta,
            d['gearbox_backdrive_efficiency'],float(l),float(b)*brake,dt,drag)
        return [v[k] for k in ('angle_rad','omega_rad_per_s','motor_friction_j','gearbox_loss_j','brake_work_j')]
    direct = np.array([check(*v) for v in zip(speed[:-1],torque,load,z['brake'],strict=True)])
    expected = np.array([z['angle'],speed[1:],z['drag'],z['gearLoss'],z['brakeWork']]).T
    close(direct,expected)
    for key,k in [('motorWork','motor_work_j'),('driveWork','drive_work_j'),('gearLoss','gearbox_loss_j'),
                  ('brakeWork','brake_work_j'),('drag','motor_friction_j')]:
        close(z[key].sum(),raw['energy'][k])
    close(z['driveWork'],z['motorWork']-z['gearLoss']-z['drag'])
    effective = np.maximum(0.,abs(current)-d['motor_no_load_current_a'])*kt
    return dict(steps=len(current),peakEffectiveNm=max(effective),singleLimitNm=d['limiter_input_setting_n_m'],
                limitExceededSteps=int(sum(effective>d['limiter_input_setting_n_m'])),
                clipped=int(sum(requested!=z['command'])),maxSpeedError=max(abs(direct[:,1]-speed[1:])),
                peakDCW=max(dc),minimumDCW=min(dc),busEnergyJ=sum(dc)*dt,
                reverseWorkJ=float(sum(z['motorWork'][z['angle']<0])),escLossJ=sum(dc-terminal)*dt)


def stats(raw,tr,d,current,units):
    dt,energy = raw['dt_s'],raw['energy']
    frames,summary = raw['frames'],raw['summary']
    require(len(current)+1==len(tr['time_s']) and units in [1,2],'Changed samples')
    readings = np.r_[0.,current]
    for side in cases.cases.SIDES:
        close(readings[[f['tick'] for f in frames]],[(2/units)*f['lines'][side]['phase_current_a'] for f in frames])
    close(max(abs(current)),(2/units)*summary['maximum_phase_current_a'])
    peak,start = rms_window(current,dt)
    draw = frames[-1]['battery_chemical_energy_j']
    copper = float(current@current)*dt*d['motor_resistance_ohm']*units
    speed = tr['speed_left'][:-1]
    return dict(peakA=max(abs(current)),rmsA=np.mean(current**2)**.5,peakSecondA=peak,windowS=start,
                reverseS=float(sum(speed<0)*dt),peakSpeed=max(speed),minimumSpeed=min(speed),
                copperJ=copper,dragJ=energy['motor_friction_j'],workJ=energy['motor_work_j'],
                driveJ=energy['drive_work_j'],batteryJ=draw,endTempC=frames[-1]['motor_temperature_deg_c']['right'],
                endEscC=frames[-1]['esc_temperature_deg_c']['right'],endS=frames[-1]['elapsed_s'])


def report(folder,previous):
    identity = sources()
    hashes,grid,_ = cases.runs.inputs()
    refs = READ(prior.OUTPUT)['rows']
    starts = READ(prior.prior.OUTPUT)['starts']
    rows,pairs,quiet,groups = [],[],{},{}
    for task in sorted(grid,key=lambda j:abs(j[1][1][1])):
        kg,sign,dt = task[1][1][:3]
        name = cases.runs.name(task)
        ref, = [v for v in refs if (v['kg'],v['sign'],v['dt'])==(kg,sign,dt)]
        start, = [s for s in starts if (s['kg'],s['dt'])==(kg,dt)]
        old,ot = low.pulse.load(previous,'shared',task,hashes,prior.cases.sources())
        earlier = old['raw']
        require(ref['passed'] and low.DIGEST(earlier['frames'])==ref['result']['framesHash']
                and low.DIGEST(earlier['samples'])==ref['result']['sensorsHash'],'Different two-motor evidence')
        data,tr = low.pulse.load(folder,'shared',task,hashes,cases.sources())
        path = folder/'shared'/name
        raw = data['raw']
        coupled,points = prior.probe(path,data,tr)
        d,z = channel(path)
        if not sign:
            quiet[kg,dt] = dict(prefix=cases.runs.a.b.prefix(raw))
        check,outcome,_ = low.analyze(data,tr,dict(mode='shared',kg=kg,sign=sign,dt=dt),quiet[kg,dt],start,None)
        require(check['appliedImpulseNms']==ref['result']['appliedImpulseNms'] and check['maxSentGapA']==0,
                'Changed command or disturbance')
        require(check['executed'],'Incomplete movement')
        audit = channel_check(d,z,raw,tr)
        baseline = follow(ot['sent_left'][:-1],dt,d['current_loop_tau_s'])
        before = stats(earlier,ot,d,baseline,2)
        after = stats(raw,tr,d,z['current'],1)
        row = dict(kg=kg,sign=sign,dt=dt,shared=check,originalHash=ref['result']['framesHash'],
                   audit=audit,before=before,after=after,points=points,coupled=coupled,
                   deltaPercent=100*(after['batteryJ']/before['batteryJ']-1),
                   passed=check['passed'] and not points['missingAny'] and not audit['limitExceededSteps'])
        rows.append(row)
        groups.setdefault((kg,sign),{})[dt] = (row,outcome)
    for (kg,sign),values in groups.items():
        (a,x),(b,y) = [values[dt] for dt in cases.PLAN['steps']]
        pair = low.nominal.baseline.pair(x,y)
        pairs.append(dict(kg=kg,sign=sign,comparison=pair,passed=a['passed'] and b['passed'] and pair['agreement']))
    require(len(rows)==12 and len(pairs)==6 and identity==sources() and hashes==cases.runs.inputs()[0],
            'Changed inputs or missing cases')
    return dict(sources=identity,plan=cases.PLAN,rows=rows,pairs=pairs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['folder','previous','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder,args.previous)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
