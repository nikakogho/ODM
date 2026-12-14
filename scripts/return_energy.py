"""Reconcile line, motor, brake and battery work on the existing virtual trips."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import return_energy_cases as cases

trip,loss,ROOT,READ,require = cases.trip,cases.loss,cases.ROOT,cases.READ,cases.require
OUTPUT = 'project/return-energy.json'
DIGEST = trip.low.DIGEST


def sources():
    return {**cases.sources(),'scripts/return_energy.py':sha256((ROOT/'scripts/return_energy.py').read_bytes()).hexdigest()}


def totals(c,key):
    return c['left_'+key]+c['right_'+key]


def sum_j(values):
    return float(np.sum(values))


def forward(values):
    return sum_j(np.maximum(0,values))


def audit(c,raw,dt):
    # Reconcile the signed ports independently, including the two separate
    # high-tension estimates used on opposite sides of the integration split.
    t = c['time']
    require(np.array_equal(t,np.arange(len(t))*dt) and len(t)==raw['frames'][-1]['tick'],'Wrong clock')
    drive,battery = raw['inputs']['drive'],raw['inputs']['battery']
    energy = raw['energy']
    ticks = [f['tick'] for f in raw['frames']]
    errors = {}
    def check(key,a,b,tol=1e-8):
        error = float(np.max(abs(np.asarray(a)-np.asarray(b))))
        require(error<tol,f'{key}: {error}')
        errors[key] = error
    for side in cases.SIDES:
        a = {k:c[side+'_'+k] for k in cases.AXIS}
        distance = a['angle']*drive['capstan_radius_m']
        check(side+'Load',a['load_work_j'],(a['tension']-drive['tail_tension_n'])*distance)
        check(side+'Tail',a['tail_work_j'],drive['tail_tension_n']*distance)
        paid = np.array([f['paid_length_m'][side] for f in raw['frames']])
        check(side+'Travel',np.r_[0,np.cumsum(distance)][ticks],paid[0]-paid)
        check(side+'Rotation',a['drive_work_j'],a['load_work_j']+a['kinetic_change_j']+a['brake_work_j'])
        check(side+'Gear',a['motor_work_j'],a['drive_work_j']+a['motor_friction_j']+a['gearbox_loss_j'])
        check(side+'Electrical',a['dc'],a['motor_work_j']+a['copper']+a['controller'])
        require(all(min(a[k])>=-1e-10 for k in ['copper','controller','brake_work_j','motor_friction_j','gearbox_loss_j']),
                'Negative loss term')
    for key in cases.PORTS:
        check(key,sum_j(totals(c,key)),energy['rotor_kinetic_change_j' if key=='kinetic_change_j' else key])
    check('bus',c['bus'],totals(c,'dc'))
    check('battery',c['battery'],c['bus']+c['heat'])
    check('bodyFrames',np.r_[0,np.cumsum(c['bodyWork'])][ticks],[f['actuator_work_j'] for f in raw['frames']])
    check('chemicalFrames',np.r_[0,np.cumsum(c['battery'])][ticks],
          [f['battery_chemical_energy_j'] for f in raw['frames']])
    check('soc',c['soc'],battery['initial_soc']-np.cumsum(c['current'])*dt/
          (3600*battery['parallel']*battery['cell_capacity_ah']))
    check('socFrames',np.r_[battery['initial_soc'],c['soc']][ticks],[f['battery_soc'] for f in raw['frames']])
    interface = np.cumsum(c['bodyWork']-totals(c,'load_work_j')-totals(c,'tail_work_j'))
    check('interface',interface[-1],energy['interface_mismatch_j'])
    check('maxInterface',max(abs(interface)),energy['maximum_interface_mismatch_j'])
    return errors


def balance(row):
    # Both line work and battery work are positive in their usual motoring direction.
    return row['netBatteryJ']-sum(row[k] for k in ('netLineJ','kineticJ','frictionJ','gearJ','brakeJ',
                                                    'copperJ','controllerJ','batteryHeatJ'))


def window(c,dt,start,stop):
    lo,hi = round(start/dt),round(stop/dt)
    require(0<=lo<hi<=len(c['time']) and abs(lo*dt-start)<1e-9 and abs(hi*dt-stop)<1e-9,'Invalid time window')
    a = {k:v[lo:hi] for k,v in c.items()}
    side_rows = {}
    for s in cases.SIDES:
        line = a[s+'_load_work_j']
        side_rows[s] = dict(takeJ=forward(line),payoutJ=forward(-line),
                            peakTakeW=max(0.,float(line.max()/dt)),peakPayoutW=max(0.,float(-line.min()/dt)),
                            brakeJ=sum_j(a[s+'_brake_work_j']),netDcJ=sum_j(a[s+'_dc']))
    row = dict(startS=start,stopS=stop,sides=side_rows,
               takeJ=sum(r['takeJ'] for r in side_rows.values()),payoutJ=sum(r['payoutJ'] for r in side_rows.values()),
               netLineJ=sum_j(totals(a,'load_work_j')),tailJ=sum_j(totals(a,'tail_work_j')),
               bodyJ=sum_j(a['bodyWork']),motorJ=sum_j(totals(a,'motor_work_j')),
               brakeJ=sum_j(totals(a,'brake_work_j')),gearJ=sum_j(totals(a,'gearbox_loss_j')),
               frictionJ=sum_j(totals(a,'motor_friction_j')),kineticJ=sum_j(totals(a,'kinetic_change_j')),
               copperJ=sum_j(totals(a,'copper')),controllerJ=sum_j(totals(a,'controller')),
               batteryHeatJ=sum_j(a['heat']),drawJ=forward(a['battery']),chargeJ=forward(-a['battery']),
               netBatteryJ=sum_j(a['battery']),peakChargeW=max(0.,float(-a['battery'].min()/dt)),
               peakDrawW=max(0.,float(a['battery'].max()/dt)))
    row.update(mismatchJ=row['bodyJ']-row['netLineJ']-row['tailJ'],balanceJ=balance(row))
    require(abs(row['balanceJ'])<1e-7,'Unallocated drive work')
    return row


def measure(path,mode,ref,old,stamp):
    raw = READ(path)['raw']
    log = READ(path.with_suffix('.trip' if mode=='control' else '.loss'))
    dt = ref['dt']
    require(raw['execution_completed'] and raw['dt_s']==dt and DIGEST(raw['inputs'])==ref['inputHash']
            and DIGEST(raw['frames'])==old['framesHash'] and raw['inputs']['equipment']==dict(mass_kg=30.,lower_fraction=.2)
            and raw['summary']['fault_code']==('NONE' if mode=='control' else 'DRIVE_POWER_LOSS'),
            'Different motion or termination')
    if 'sensorsHash' in old:
        require(DIGEST(raw['samples'])==old['sensorsHash'],'Changed sensors')
    with np.load(path.with_suffix('.energy.npz'),allow_pickle=False) as f:
        require(json.loads(str(f['identity']))==stamp and tuple(f['columns'])==cases.COLUMNS
                and str(f['raw'])==sha256(path.read_bytes()).hexdigest(),'Stale data')
        values = f['trace']
        require(np.isfinite(values).all(),'Invalid energy trace')
        trace = dict(zip(cases.COLUMNS,values.T,strict=True))
    errors = audit(trace,raw,dt)
    end = raw['frames'][-1]['elapsed_s']
    release = log['releaseS']
    if mode=='loss':
        split = log['faultAt']
        require(split==old['triggerS']==ref['peakDownS'],'Unmatched interruption')
        last = 'interrupted'
    else:
        split = next(t for t,phase,*_ in log['track'] if t>release and phase=='BRAKE_HOLD')
        last = 'hold'
    periods = dict(ascent=(0.,release),descent=(release,split),**{last:(split,end)})
    out = {k:window(trace,dt,a,b) for k,(a,b) in periods.items()}
    # Keep the target change distinct from body motion. The model can still
    # be moving after the controller reaches its final target.
    descent = dict(release=(release,log['returnS']),lowering=(log['returnS'],min(log.get('targetS',split),split)))
    if mode=='control':
        descent['settling'] = (log['targetS'],split)
    breakdown = {k:window(trace,dt,a,b) for k,(a,b) in descent.items()}
    full = window(trace,dt,0.,end)
    for key in ['netBatteryJ','netLineJ','kineticJ','drawJ','chargeJ','payoutJ','brakeJ']:
        require(abs(sum(x[key] for x in out.values())-full[key])<1e-7,'Missing phase energy')
        require(abs(sum(x[key] for x in breakdown.values())-out['descent'][key])<1e-7,'Incomplete descent')
    residuals = {k:raw['energy'][k] for k in trip.low.pulse.LIMITS}
    passed = all(v<=trip.low.pulse.LIMITS[k] for k,v in residuals.items())
    require(passed==raw['passed_numerical_gates'] and passed==old.get('passed',True),'Changed numerical status')
    row = dict(mode=mode,kg=ref['kg'],dt=dt,framesHash=old['framesHash'],traceHash=sha256(values.tobytes()).hexdigest(),
               checks=errors,residuals=residuals,numerical=passed,periods=out,descentParts=breakdown,total=full)
    return row,values


def report(folder):
    identity = sources()
    stamp = cases.sources()
    previous = READ(loss.OUTPUT)
    rows = []
    for ref in [*READ(trip.OUTPUT)['rows'],previous['control']]:
        kg,dt = ref['kg'],ref['dt']
        sub = folder/'fine' if dt==cases.PLAN['fineStep'] else folder
        old, = [r for r in previous['rows'] if (r['kg'],r['dt'])==(kg,dt)]
        name = f'{kg}-0-{round(dt*1e6)}.json'
        normal,a = measure(sub/'control'/name,'control',ref,ref,stamp)
        stopped,b = measure(sub/'loss'/name,'loss',ref,old,stamp)
        at = round(old['triggerS']/dt)
        require(np.array_equal(a[:at],b[:at]),'Pre-event work differs')
        normal['matchedAfter'] = window(dict(zip(cases.COLUMNS,a.T,strict=True)),dt,old['triggerS'],old['endS'])
        rows.extend((normal,stopped))
    require(identity==sources() and len(rows)==10,'Changed scope')
    return dict(sources=identity,plan=cases.PLAN,limits=previous['limits'],rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['folder','output']:
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write('\n')
