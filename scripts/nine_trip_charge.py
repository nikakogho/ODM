"""Audit the signed current and energy of the four recorded 24 s trips."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from math import fsum
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/nine-trip-charge.json'
INPUT = 'project/nine-descent-input.json'
MOTION = 'project/nine-region-motion.json'
POWER = 'project/nine-power.json'


def read(path):
    return json.loads((ROOT/path).read_bytes())


def sources():
    names = (INPUT, MOTION, POWER, 'scripts/nine_trip_charge.py', 'scripts/floor_return.py')
    return {name: sha256((ROOT/name).read_bytes()).hexdigest() for name in names}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def summarize(bus, dt):
    bus = np.asarray(bus)
    require(bus.ndim==2 and bus.shape[1]==6 and len(bus)>0 and np.isfinite(bus).all()
            and np.isfinite(dt) and dt>0, 'Invalid recording')
    amps, volts, watts, internal, _, _ = bus.T
    require(volts.min()>0 and np.max(np.abs(amps*volts-watts))<1e-7, 'Invalid terminal power')
    draw = fsum(amps[amps>0])*dt/3600
    back = -fsum(amps[amps<0])*dt/3600
    positive = fsum(watts[watts>0])*dt
    reverse = -fsum(watts[watts<0])*dt
    pack = fsum(internal)*dt
    return dict(drawAh=draw, returnedAh=back, netAh=draw-back,
                drawJ=positive, returnedJ=reverse, netJ=positive-reverse,
                packJ=pack, lossJ=pack-(positive-reverse),
                minA=float(min(amps)), maxA=float(max(amps)),
                minV=float(min(volts)), maxV=float(max(volts)),
                minW=float(min(watts)), maxW=float(max(watts)),
                reverseS=int(np.count_nonzero(amps<0))*dt)


def audit(root, item, reference, model):
    shape, kg, dt = (item[k] for k in ('shape','kg','dt'))
    tag = str(round(dt*1e6))
    raw = (root/shape/tag/str(kg)/('revised-'+tag+'.json')).read_bytes()
    payload = (root/(shape+'-'+tag+'-bus.npy')).read_bytes()
    trial = reference['trial']
    require(sha256(raw).hexdigest()==item['rawHash']==trial['rawHash']
            and sha256(payload).hexdigest()==item['busHash'], 'Unmatched trip or bus file')
    data = json.loads(raw)
    trip = data['result']['trip']
    bus = np.load(BytesIO(payload), allow_pickle=False)
    split = round(12/dt)
    capacity = trial['body']['capacityAh']
    require(trip['stop'] is None and trip['end']==24 and trip['dt']==dt
            and len(trip['trace'])==241 and trip['prefixChecked']==481
            and trip['packJ']==trial['packJ'] and bus.shape==(2*split,6)
            and capacity==data['body']['capacityAh']==model['capacityAh']
            and (bus[:,5]==capacity).all(), 'Incomplete or different trajectory')
    full, up, down = [summarize(a,dt) for a in (bus,bus[:split],bus[split:])]

    # State of charge is recorded at the start of each interval. Include
    # the last current interval exactly once to close the 24-second balance.
    amps, _, watts, internal, soc, _ = bus.T
    after = soc-amps*dt/(3600*capacity)
    require(np.max(np.abs(after[:-1]-soc[1:]))<1e-14, 'Changed charge update')
    net_soc = float(soc[0]-after[-1])
    require(0 <= after.min() <= after.max() <= 1 and 0 <= soc[0] <= 1,
            'Invalid state of charge')
    charge_error = abs(net_soc*capacity-full['netAh'])
    require(charge_error<1e-10 and max(abs(full['minA']),abs(full['maxA']))==
            trip['stats']['maxBusA']==trial['stats']['maxBusA'], 'Charge or current mismatch')
    ohmic = fsum(amps**2)*model['resistance']*dt
    cumulative = np.r_[0.,np.cumsum(internal*dt)]
    errors = [abs(float(cumulative[round(x['s']/dt)])-x['packJ']) for x in trip['trace']]
    errors.extend(abs(a-b) for a,b in [
        (full['packJ'],trip['packJ']), (full['netJ'],trip['dcJ']),
        (full['lossJ'],trip['packLossJ']), (ohmic,trip['packLossJ']),
        (up['packJ'],trip['top']['packJ']), (up['netJ'],data['ascent']['dcJ']),
        (up['packJ'],data['ascent']['packJ']), (fsum(watts)*dt,full['netJ'])])
    require(max(errors)<1e-6, 'Energy mismatch')
    return dict(shape=shape, kg=kg, dt=dt, rawHash=item['rawHash'], busHash=item['busHash'],
                capacityAh=capacity, ticks=len(bus), samplesChecked=len(trip['trace']),
                full=full, ascent=up, descent=down, initialSoc=float(soc[0]),
                finalSoc=float(after[-1]), minSoc=float(after.min()),
                maxEnergyErrorJ=max(errors), chargeErrorAh=charge_error,
                grossPct=100*full['drawAh']/capacity, netPct=100*full['netAh']/capacity)


def report(root):
    pins = sources()
    inputs, motion, model = read(INPUT), read(MOTION), read(POWER)['model']
    require(inputs['sources'][MOTION]==pins[MOTION] and
            inputs['busColumns']==['amps','volts','watts','internalWatts','stateOfCharge','capacityAh'],
            'Changed motion record or terminal columns')
    def key(row):
        return row['shape'],row['kg'],row['dt']
    refs = {key(r):r for r in motion['rows']}
    order = [(s,kg,dt) for s,kg in [('short',60),('tall',120)] for dt in (.00025,.0005)]
    records = {key(r):r for r in inputs['rows']}
    require(set(records)==set(refs)==set(order) and len(inputs['rows'])==len(motion['rows'])==4,
            'Require both models at both steps')
    rows = [audit(Path(root),records[k],refs[k],model) for k in order]
    require(pins==sources(), 'Inputs changed')
    return dict(sources=pins, rows=rows, scope='Both drives combined. Positive current is draw. '
                'Returned energy and charge are magnitudes at the terminals. The second half '
                'includes the final hold. No battery or controller substituted.',
                requiredCapacityAh=None, pricedReverseAcceptanceA=None,
                compatible=None, physicalFit=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as target:
        json.dump(result,target,indent=2,allow_nan=False)
        target.write('\n')
