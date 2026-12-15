"""Separate signed mechanical work from drive losses over the virtual return."""
import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/nine-loss-cross.json'
LIGHT = 'project/nine-row-motion.json'
HEAVY = 'project/nine-row-heavy-motion.json'
FIELDS = ('dcJ', 'driveLossJ', 'rotorJ', 'differentialWorkJ')
GRID = {(case, dt) for case in ('control', 'revised') for dt in (.00025, .0005)}


def read(path):
    return json.loads((ROOT / path).read_bytes())


def sources():
    paths = (LIGHT, HEAVY, 'scripts/floor_return.py', 'scripts/nine_loss_cross.py')
    return {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_balance(values):
    require(all(isfinite(values[k]) for k in FIELDS) and values['driveLossJ'] >= 0,
            'Invalid drive ledger')
    residual = (values['dcJ'] - values['differentialWorkJ']
                - values['driveLossJ'] - values['rotorJ'])
    require(abs(residual) < 1e-6, 'Drive energy did not close')


def row(folder, kg, reference):
    case, dt = reference['case'], reference['dt']
    raw = (folder / f'{case}-{round(dt*1e6)}.json').read_bytes()
    digest = sha256(raw).hexdigest()
    require(digest == reference['rawHash'], 'Recording hash mismatch')
    data = json.loads(raw)
    result = data['result']
    gear = reference['gearKg']
    require(data['case'] == result['case'] == case and data['dt'] == dt
            and data['body'] == reference['body'] and result['job'] == [kg, 'short', dt, 1.9]
            and reference['summary']['stage'] == 'complete', 'Unmatched replay')
    ascent, trip = data['ascent'], result['trip']
    require(trip and trip['prefixChecked'] == 481 and trip['top']['packJ'] == ascent['packJ']
            and trip['packJ'] == reference['packJ'], 'Changed ascent or trip')
    for run, end in ((ascent, 12), (trip, 24)):
        require(not run['stop'] and run['end'] == end and run['dt'] == dt
                and run['kg'] == kg and run['gearKg'] == gear and run['profile'] == 'short',
                'Incomplete or different run')
        check_balance(run)
        require(abs(run['packJ'] - run['packLossJ'] - run['dcJ']) < 1e-6,
                'Battery and terminal energy differ')
    change = {k: trip[k] - ascent[k] for k in FIELDS}
    check_balance(change)
    if kg == 120:
        phase = reference['phases'][1]
        require(abs(phase['drawJ'] - phase['returnedJ'] - change['dcJ']) < 1e-6,
                'Changed signed power integral')
    loss, dc = change['driveLossJ'], change['dcJ']
    require(change['differentialWorkJ'] < 0 and 0 < dc < loss, 'No interior sign change')
    scenarios = [dict(reductionPercent=p, netDcJ=dc - loss*p/100) for p in (0, 20, 40)]
    return dict(kg=kg, case=case, dt=dt, gearKg=gear, rawHash=digest,
                ascent={k: ascent[k] for k in FIELDS}, trip={k: trip[k] for k in FIELDS},
                change=change, crossoverPercent=100*dc/loss, scenarios=scenarios)


def report(light, heavy):
    pin = sources()
    rows = []
    for kg, name, folder in ((60, LIGHT, light), (120, HEAVY, heavy)):
        data = read(name)
        require(data['kg'] == kg and data['shape'] == 'short' and len(data['rows']) == 4
                and {(r['case'], r['dt']) for r in data['rows']} == GRID,
                'Missing layout or time step')
        require(data['sources']['scripts/floor_return.py'] == pin['scripts/floor_return.py'],
                'Changed energy definitions')
        rows.extend(row(Path(folder), kg, r) for r in data['rows'])
    require(pin == sources() and len({r['gearKg'] for r in rows}) == 1,
            'Changed inputs or equipment')
    return dict(sources=pin, shape='short', intervalS=[12, 24], rows=rows,
                scope='Fixed differential work and rotor energy change. Positive DC energy '
                      'means net draw. Loss fractions are sensitivities only.',
                pricedDrive=None, acceptedEnergyJ=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--light', required=True, type=Path)
    parser.add_argument('--heavy', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report(args.light, args.heavy)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
