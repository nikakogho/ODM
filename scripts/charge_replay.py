"""Replay the archived DC demand with different virtual starting charge levels."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from scripts import return_energy as energy
from simulation.src.odm_sim import e02_engineering_inputs as adapter

ROOT,READ,require = energy.ROOT,energy.READ,energy.require
OUTPUT = 'project/charge-replay.json'
PLAN = dict(start=[.90,.95,.96,.965,.98,1.],toleranceW=1e-7,
            scope='Archived demand from both virtual axes. Stop before any unmatched interval.')
BATTERY = adapter.p.ascent._battery_state


def sources():
    upstream = energy.sources()
    require(READ(energy.OUTPUT)['sources']==upstream,'Changed energy experiment')
    return {**upstream,**{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in
            [energy.OUTPUT,'scripts/charge_replay.py','simulation/src/odm_sim/stage05_control.py',
             'simulation/src/odm_sim/stage12a_shared_timeline.py','simulation/scenarios/stage_12a1_shared_timeline.json']}}


def phase(ref,t):
    for group in [ref['descentParts'],ref['periods']]:
        for title,part in group.items():
            if part['startS']<=t<part['stopS']:
                return title
    raise ValueError('Outside recorded trip')


def replay(drive,start,dt,watts,reference=None):
    require(0<=start<=1 and dt>0 and len(watts)>0,'Invalid replay')
    soc = start
    capacity_c = drive.battery_pack_capacity_a_h*3600.
    max_i = max_soc = draw = returned = 0.
    event = None
    for i,w in enumerate(watts):
        current,voltage,limit,limited = BATTERY(drive,soc,w)
        actual = current*voltage
        require(math.isfinite(actual) and math.isfinite(w),'Invalid demand')
        if abs(actual-w)>PLAN['toleranceW']:
            require(limited and w<actual<=0 and reference is None,'Unmatched baseline or discharge')
            event = dict(index=i,timeS=i*dt,requestW=-w,acceptedW=-actual,unassignedW=actual-w,
                         unassignedStepJ=(actual-w)*dt,limitA=limit)
            break
        require(not limited,'Unexpected limit below tolerance')
        joules = drive.ocv_v(soc)*current*dt
        draw += max(0.,joules)
        returned += max(0.,-joules)
        soc = soc-current*dt/capacity_c
        require(0<=soc<=1,'State of charge outside model')
        if reference is not None:
            max_i = max(max_i,abs(current-reference['current'][i]))
            max_soc = max(max_soc,abs(soc-reference['soc'][i]))
    result = dict(start=start,completed=len(watts) if event is None else event['index'],
                  lastSoc=soc,drawJ=draw,chargeJ=returned,first=event)
    if reference is not None:
        require(max_i<1e-9 and max_soc<1e-10,'Baseline currents or charge changed')
        result.update(maxCurrentErrorA=float(max_i),maxChargeError=float(max_soc))
    return result


def fixed_bound(drive,start,dt,watts):
    """A static bound, conditional on the archived demands with no other draws."""
    power = np.asarray(watts)
    out = float(np.maximum(power,0).sum()*dt)
    incoming = np.maximum(-power,0)
    capacity = drive.battery_pack_capacity_a_h*3600.
    r = drive.battery_resistance_ohm
    # All discharging states have at least this bus voltage. Ignoring charge
    # gives a lower SOC bound. Apply the same inequality once more to tighten it.
    drop = r*drive.battery_discharge_limit_a
    voltage = drive.battery_empty_ocv_v-drop
    require(voltage>0 and 0<=start<=1 and dt>0,'Missing voltage bound')
    floor = max(0.,start-out/(capacity*voltage))
    voltage = drive.ocv_v(floor)-drop
    floor = max(0.,start-out/(capacity*voltage))
    limit = BATTERY(drive,floor,0.)[2]
    # An accepting state is below cutoff and no more permissive than the floor.
    ceiling = limit*(drive.regen_cutoff_v+r*limit)
    excess = np.maximum(incoming-ceiling,0)
    return dict(drawBusJ=out,offeredBusJ=float(incoming.sum()*dt),minSoc=floor,
                ceilingW=ceiling,minimumMissingJ=float(excess.sum()*dt),
                minimumPeakMissingW=float(excess.max()),aboveCeilingS=float((excess>0).sum()*dt))


def measure(folder,ref,original):
    kg,dt,mode = ref['kg'],ref['dt'],ref['mode']
    sub = folder/'fine' if dt==energy.cases.PLAN['fineStep'] else folder
    path = sub/mode/f'{kg}-0-{round(dt*1e6)}.json'
    raw = READ(path)['raw']
    cfg = raw['inputs']
    require(raw['dt_s']==dt and energy.DIGEST(raw['frames'])==ref['framesHash']
            and raw['passed_numerical_gates']==ref['numerical'],'Different trip')
    with np.load(path.with_suffix('.energy.npz'),allow_pickle=False) as fp:
        a = fp['trace']
        require(tuple(fp['columns'])==energy.cases.COLUMNS and str(fp['raw'])==sha256(path.read_bytes()).hexdigest()
                and sha256(a.tobytes()).hexdigest()==ref['traceHash'],'Changed energy archive')
        trace = dict(zip(energy.cases.COLUMNS,a.T,strict=True))
    require(energy.audit(trace,raw,dt)==ref['checks'],'Different audit')
    model,initial,eyes,derived = adapter.adapt(*original,cfg)
    require(derived['input_sha256']==energy.DIGEST(cfg) and initial.battery_soc==cfg['battery']['initial_soc'],
            'Unmatched model')
    drive = model.i22b.i21.a5b.drive
    demand = (energy.totals(trace,'dc')/dt).tolist()
    base = replay(drive,initial.battery_soc,dt,demand,trace)
    require(all(abs(base[k]-ref['total'][k])<1e-7 for k in ['drawJ','chargeJ']),'Different battery work')
    trials = []
    for start in PLAN['start']:
        outcome = replay(drive,start,dt,demand)
        event = outcome['first']
        if event:
            event['phase'] = phase(ref,event['timeS'])
            # Confirm the full energy port would reject this step. No update follows it.
            port = adapter.energy.PhysicsPorts(eyes,'consistent')
            try:
                port.battery_state(drive,outcome['lastSoc'],-event['requestW'])
            except adapter.energy.EnergyError as ex:
                require(str(ex).startswith('unallocated DC power'),'Different model stop')
            else:
                raise ValueError('Unexpected accepted demand')
        outcome['bound'] = fixed_bound(drive,start,dt,demand)
        require(event or outcome['bound']['minimumMissingJ']==0,'Bound contradicts full replay')
        trials.append(outcome)
    return dict(kg=kg,dt=dt,mode=mode,sourceNumerical=ref['numerical'],traceHash=ref['traceHash'],
                n=len(demand),baseline=base,trials=trials)


def report(folder):
    identity = sources()
    p = adapter.p
    original = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))[:3]
    rows = [measure(folder,r,original) for r in READ(energy.OUTPUT)['rows']]
    require(identity==sources() and len(rows)==10,'Comparison scope changed')
    return dict(sources=identity,plan=PLAN,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['folder','output']:
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write('\n')
