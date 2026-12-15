"""Which parts of the virtual 120 kg return lack a matched response?"""
import argparse
from hashlib import sha256
import json
from math import isfinite, pi
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/nine-drive-gap.json'
MOTION = 'project/nine-row-heavy-motion.json'
MODEL = 'project/nine-power.json'
ENTRY = 'project/entry-inputs.json'
COMPONENTS = 'project/nine-power-inputs.json'
MANUALS = 'project/joint-inputs.json'


def read(name):
    return json.loads((ROOT/name).read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sources():
    paths = (MOTION, MODEL, ENTRY, COMPONENTS, MANUALS, 'scripts/floor_return.py',
             'scripts/nine_row_heavy_cases.py', 'scripts/nine_power_cases.py',
             'scripts/nine_drive_gap.py')
    pins = {name:sha256((ROOT/name).read_bytes()).hexdigest() for name in paths}
    prior = read(MOTION)['sources']
    for name in paths[1:-1]:
        require(pins[name]==prior[name], 'Changed replay input '+name)
    return pins


def excess(energy, active, peak, window):
    """Bound the area above the reverse-only mean over the whole window.

    Let p be the nonnegative reverse power. The area below a horizontal
    cutoff c, clipped to the trace, is at most c times the active duration.
    It is at least the integral of p*c/peak. Neither bound needs tick order.
    """
    require(all(isfinite(v) for v in (energy,active,peak,window)) and
            0 < active <= window and 0 < energy <= peak*active+1e-8,
            'Missing or inconsistent reverse interval')
    mean = energy/window
    low = max(0.,energy-mean*active)
    high = max(0.,energy*(1-mean/peak))
    return dict(windowMeanW=mean,activeMeanW=energy/active,
                excessLowerJ=low,excessUpperJ=high,
                secondsAboveAtLeast=low/(peak-mean) if peak>mean else 0.)


def audit(row, model, moving_rpm):
    dt, body, stats = row['dt'], row['body'], row['stats']
    summary = row['summary']
    require(summary['stage']=='complete' and summary['stop'] is None and summary['endS']==24,
            'Full trip needed')
    require(body['movingKg']==body['totalKg']==120+row['gearKg']
            and (body['ratio'],body['capacityAh'])==(model['ratio'],model['capacityAh']),
            'Wrong moving model')
    up,down = row['phases']
    for phase in (up,down):
        require(phase['steps']*dt==12 and
                0<=phase['belowMinusOneWSteps']<=phase['negativeSteps']<=phase['steps']
                and phase['negativeS']==phase['negativeSteps']*dt
                and phase['minV']>0 and phase['drawJ']>=0 and phase['returnedJ']>=0
                and (phase['minA']<0)==(phase['minW']<0)==(phase['negativeS']>0)==
                (phase['returnedJ']>0), 'Inconsistent terminal observations')
    net = sum(p['drawJ']-p['returnedJ'] for p in (up,down))
    require(abs(net-row['dcJ'])<1e-6 and row['packLossJ']>=0 and
            abs(net+row['packLossJ']-row['packJ'])<1e-6, 'Signed energy mismatch')
    # floor_return records max(abs(omega * radius)) over the full trip.
    # This bounds speed throughout the return without inferring simultaneous loads.
    rpm = stats['maxSpeed']*30/(pi*model['radiusM'])
    require(0 < rpm < min(moving_rpm), 'Revisit overlap with moving tests')
    return dict(case=row['case'], dt=dt, traceHash=row['traceHash'], peakOutputRpm=rpm,
                returnNetJ=down['drawJ']-down['returnedJ'], drawJ=down['drawJ'],
                returnedJ=down['returnedJ'], reverseS=down['negativeS'],
                aboveOneWReverseS=dt*down['belowMinusOneWSteps'], reversePeakW=-down['minW'],
                **excess(down['returnedJ'],down['negativeS'],-down['minW'],12))


def report():
    pins = sources()
    motion, power, joint = read(MOTION), read(MODEL), read(MANUALS)
    original = read(ENTRY)['endpoints']['120']
    drive, battery = original['drive'],original['battery']
    model, priced = power['model'],read(COMPONENTS)
    actuator, pack = priced['pricedDrive'],priced['pricedPack']
    manual = joint['actuator']
    require((model['motor'],model['radiusM'],model['ratio'],model['capacityAh'])==
            (drive['motor_model'],drive['capstan_radius_m'],drive['gearbox_ratio']*drive['belt_ratio'],
             battery['parallel']*battery['cell_capacity_ah']), 'Drive reference mismatch')
    require(power['priced']==priced and manual['source']==actuator['source']
            and joint['pack']['source']==pack['source'] and actuator['ratio']!=model['ratio']
            and pack['capacityAh']!=model['capacityAh'] and pack['regenA'] is None
            and actuator['mappedLosses'] is None and actuator['matchedControlResponse'] is None,
            'Reassess priced evidence')
    tests = sorted({manual[k] for k in ('overloadTestRpm','otherTestRpm','chineseRatedTestRpm')})
    moving = [*tests,manual['curveStartRpm']]
    require((motion['kg'],motion['shape'],motion['pricedDrive'])==(120,'short',None)
            and sorted((r['case'],r['dt']) for r in motion['rows'])==
            [(k,t) for k in ('control','revised') for t in (.00025,.0005)]
            and len({r['gearKg'] for r in motion['rows']})==1, 'Missing comparison')
    rows = [audit(r,model,moving) for r in motion['rows']]
    require(pins==sources(),'Changed inputs')
    return dict(sources=pins,kg=120,shape='short',gearKg=motion['rows'][0]['gearKg'],
                pricedDrive=actuator['name'],pricedPack=pack['name'],movingTestsRpm=tests,
                curveStartRpm=manual['curveStartRpm'],rows=rows,pricedReturnJ=None,
                pricedReverseAcceptanceA=None,compatible=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
