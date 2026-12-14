"""Reprice a shared wearable inventory. These are partial comparisons only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRIVES = 'project/drive-comparison.json'
BUDGET = 'project/budget.json'
INPUT = 'project/system-inputs.json'
OUTPUT = 'project/system-screen.json'


def report():
    heights = 'project/harness-height.json'
    paths = (DRIVES, BUDGET, INPUT, 'scripts/system_screen.py', heights)
    files = {key: (ROOT / key).read_bytes() for key in paths}
    hashes = {key: sha256(raw).hexdigest() for key, raw in files.items()}
    old, budget, spec = (json.loads(files[key]) for key in paths[:3])
    if old['sources'][BUDGET] != hashes[BUDGET] or old['metres'] > spec['line']['stockFeet'] * .3048:
        raise ValueError('Refresh comparison inputs')
    cents = lambda x: round(x * 100)
    paid, cap = map(cents, (budget['paid'], budget['target']))
    line = spec['line']
    common = cents(line['usd']) + cents(spec['harness']['usd'])
    rope = old['metres'] * line['gramsPerMetre'] / 1000
    harness = [g / 1000 for g in spec['harness']['grams']]
    unit = spec['compact']
    n = spec['units']
    if n != 2 or any(r['lineKg'] != rope for r in old['integrated']):
        raise ValueError('Different number of drives or line inventory')
    cases = [
        ('Separate', [r['poweredPairKg'] for r in old['custom']], old['custom'][0]['listedPairUsd']),
        ('ACE-51', [n * (unit['bareKg'] + unit['batteryKg'])], n * unit['bareUsd']),
        *((r['name'], [r['poweredPairKg']], r['listedPairUsd']) for r in old['integrated'])
    ]
    result = []
    for name, masses, price in cases:
        cash = common + cents(price)
        left = cap - paid - cash
        grid = []
        for pair in masses:
            for size, body in enumerate(harness):
                base = pair + body
                # Equal allowance is a sensitivity test. Integrated housings may overlap it.
                dry = base + old['frameRollersKg']
                grid.append(dict(size=size, poweredPairKg=round(pair, 5),
                                 withHarnessKg=round(base, 5), withLineKg=round(base + rope, 5),
                                 stressDryKg=round(dry, 5), stressFullKg=round(dry + rope, 5),
                                 stressRoomKg=round(spec['trialKg'] - dry - rope, 5)))
        result.append(dict(name=name, listedNewUsd=cash / 100, paidPlusListedUsd=(cash + paid) / 100,
                           leftUsd=left / 100, grid=grid, installedKg=None, totalUsd=None, compatible=None))
    sample = json.loads(files[heights])
    chart = sample['charts']['avao']
    if chart['limits_mm'] != spec['harness']['statureMm'] or sample['mass_kg'] != [60, 120]:
        raise ValueError('Cannot transfer counts between these height charts')
    # One drive pair shared across sizes. One harness worn at a time.
    stock = []
    for k, best in chart['best'].items():
        cost = cents(result[0]['paidPlusListedUsd']) + (int(k) - 1) * cents(spec['harness']['usd'])
        stock.append(dict(count=int(k), sizes=best['subsets'], heightsOutside=best['excluded_n'],
                          paidPlusListedUsd=cost / 100, leftUsd=(cap - cost) / 100))
    return dict(stock=stock, sample=sample['sample_n'], sources=hashes, checked=spec['checked'], paidUsd=paid / 100, historicalUsd=cap / 100,
                trialKg=spec['trialKg'], lineKg=rope, commonUsd=common / 100,
                frameRollersKg=old['frameRollersKg'], cases=result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
