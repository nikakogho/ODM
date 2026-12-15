"""Compare heel support and contact timing through the requested 22 s reading."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_heel_cases as cases, nine_weighted as previous

b, require = cases.b, cases.require
OUTPUT = 'project/nine-heel.json'


def sources():
    pin = previous.sources()
    require(pin == b.read(previous.OUTPUT)['sources'], 'Changed weighted replay')
    raw = cases.sources()
    require(all(raw[k] == pin[k] for k in raw.keys() & pin.keys()), 'Conflicting sources')
    files = (previous.OUTPUT, 'scripts/nine_heel.py')
    return {**pin, **raw, **{k: sha256((b.ROOT/k).read_bytes()).hexdigest() for k in files}}


def contact(events, dt, end, observation):
    # Integrate mode durations on the solver grid, not from the plot samples.
    # The last reading is an endpoint. No duration is inferred beyond it.
    until = min(end, 22.)
    stop = round(until/dt)
    ticks = [round(e['s']/dt) for e in events]
    require(events and ticks[0] == 0 and events[0]['mode'] == 'stick'
            and all(i < j for i, j in zip(ticks, ticks[1:])), 'Missing contact history')
    for e, tick in zip(events, ticks, strict=True):
        require(abs(tick*dt-e['s']) < 1e-9 and e['s'] <= end+1e-9
                and e['mode'] in ('stick', 'slide', 'free')
                and abs(e['loadN']-e['frontN']-e['rearN']) < 1e-7, 'Invalid mode change')
    active = [i for i, tick in enumerate(ticks) if tick <= stop]
    if observation:
        require(until == 22 and events[active[-1]]['mode'] == observation['mode'],
                'Reading disagrees with contact history')
    first = next((i for i in active if events[i]['s'] >= 12 and events[i]['mode'] != 'free'), None)
    if first is None:
        return None, None
    e = events[first]
    require(first > 0 and events[first-1]['mode'] == 'free' and e['loadN'] > 0,
            'Missing first return contact')
    touch = dict(e, edge='front' if e['frontN'] > e['rearN'] else 'rear')
    intervals = [[ticks[i], min(stop, ticks[i+1] if i+1 < len(ticks) else stop)]
                 for i in active if i > first and ticks[i] < stop and events[i]['mode'] == 'free']
    return touch, dict(untilS=until, intervals=intervals,
                       totalMs=sum(z-a for a,z in intervals)*dt*1000)


def outcome(data):
    up, trip, obs = data['ascent'], data['trip'], data['observed']
    if up['stop']:
        require(trip is None and not obs and not data['returnEvents'], 'Unexpected return')
        return 'ascent', up['stop'], up['end']
    require(up['end'] == 12 and len(up['trace']) == 481, 'Truncated ascent')
    if 'noEstimate' in data:
        require(trip is None and obs and 'estimateMm' not in obs, 'Unexpected target')
        return 'reading', data['noEstimate'], 22.
    require(trip and trip['prefixChecked'] == 481 and (trip['stop'] or trip['end'] == 24),
            'Incomplete return')
    require((obs and trip['end'] >= 22) or (not obs and trip['end'] <= 22), 'Missing observation')
    return 'after reading' if obs else 'before reading', trip['stop'], trip['end']


def row(folder, case, dt, prepared, control):
    path = cases.filename(folder, case, dt)
    data = b.read(path)
    (_, model, _, match), _, _, audit = prepared
    up, initial = data['ascent'], data['initial']
    require(data['job'] == [60, 'short', dt, 1.9] and data['case'] == case and data['method'] == 'pitch'
            and data['shiftMm'] == cases.SHIFTS[case] and data['body'] == control['body']
            and data['matchM'] == match == control['matchM'] and data['scenes'] == (1 if up['stop'] else 2),
            'Changed comparison')
    require(all(initial[k] == v for k, v in audit.items()) and initial['maxInitialRate'] < 1e-8
            and abs(initial['groundN'] - up['trace'][0]['loadN']) < 1e-5, 'Changed initial pose')
    for run in (up, data['trip']):
        if run:
            require((run['kg'], run['profile'], run['dt'], run['gearKg'], run['mu']) ==
                    (60, 'short', dt, model.gearKg, .3) and run['stats']['maxAccelError'] < 1e-6,
                    'Changed solver or body')
    stage, stop, end = outcome(data)
    obs = data['observed'] or None
    events = data['returnEvents']
    touch, gap = contact(events, dt, end, obs) if events else (None, None)
    lift = next((e['s'] for e in up['events'] if e['mode'] == 'free'), None)
    if not up['stop']:
        require(events and up['events'] == [{k: e[k] for k in ('s','mode','loadN')}
                                           for e in events if e['s'] <= 12], 'Different lift-off')
    digest = previous.compare.recovery.digest(up['trace'])
    if case == 'original':
        # Restore the prior raw format to compare every recorded field,
        # including the starting loads and the complete ascent trace.
        legacy = {k:v for k,v in data.items() if k not in ('shiftMm','initial','returnEvents')}
        legacy['case'] = 'revised'
        old = control['pitch']
        require(sha256(json.dumps(legacy, allow_nan=False).encode()).hexdigest() == old['rawHash']
                and digest == control['ascentHash'] and obs == old.get('observation')
                and (stage,stop,end) == (old['stage'],old['stop'],old['endS']),
                'Unshifted replay differs from weighted control')
    return dict(case=case, dt=dt, shiftMm=data['shiftMm'], initial=initial, matchM=match,
                gearKg=model.gearKg, ascentHash=digest, rawHash=sha256(path.read_bytes()).hexdigest(),
                riseMm=up['stats']['maxRiseMm'], liftS=lift, firstTouch=touch, gap=gap,
                observation=obs, stage=stage, stop=stop, endS=end, returnEvents=events)


def report(folder):
    pin = sources()
    require(b.read(folder/'identity.json') == cases.sources(), 'Changed heel inputs')
    controls = {r['dt']:r for r in b.read(previous.OUTPUT)['rows'] if r['case'] == 'revised'}
    rows = [row(folder, case, dt, prepared, controls[dt])
            for _,case,dt,prepared in cases.jobs(folder)]
    require(len(rows) == 6 and pin == sources(), 'Incomplete comparison')
    return dict(sources=pin, kg=60, shape='short', pairKg=8.56, packKg=cases.prior.pack.pack_mass(),
                rows=rows, transition=None, pricedDrive=None, installedMass=None, physicalFit=None,
                rangeValidated=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x', encoding='utf8', newline='\n') as fp:
        json.dump(result, fp, indent=2, allow_nan=False)
        fp.write('\n')
