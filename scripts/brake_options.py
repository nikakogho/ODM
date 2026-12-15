"""Screen two more operating brake listings against the same partial gear."""
import argparse
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

from scripts import harness_room as room

ROOT, cents = room.ROOT, room.cents
OUTPUT = 'project/brake-options.json'


def report():
    files = ['project/brake-options-inputs.json', room.OUTPUT, 'project/stop-room-inputs.json',
             'project/joint-inputs.json', 'scripts/brake_options.py']
    raw = {p: (ROOT / p).read_bytes() for p in files}
    spec, study, old, joint = [json.loads(raw[p]) for p in files[:-1]]
    if study != room.report():
        raise ValueError('Refresh the custom harness comparison')
    ref = study['examples'][0]
    if (ref['name'] != old['examples'][0]['name'] or ref['role'] != 'service'
            or old['ratingRpm'] != spec['ratingRpm']
            or old['examples'][0]['serviceNm'] != spec['serviceNm']
            or spec['serviceNm'] == spec['excludedHoldingNm']):
        raise ValueError('Different rating or duty')
    fx = joint['fx']
    paid, goal, stretch, drive = (cents(study[k]) for k in
                                 ('paidUsd', 'preferredUsd', 'stretchUsd', 'drivePairUsd'))
    examples = []
    for item in spec['examples']:
        pair = cents(2 * Decimal(str(item['unitEur'])) * Decimal(fx['usdPerEur']))
        # Only the manufacturer's table identifies the mass by version.
        kg = 2 * item['catalogueKg']
        mass = room.mass({'pairKg': kg}, study['upperKg'], study['lowerKg'])
        costs = {k: room.cost(cents(b['newUsd']), pair, paid, goal, stretch, drive)
                 for k, b in study['base'].items()}
        examples.append(dict(name=item['name'], role='service', pairUsd=pair / 100,
                             savingUsd=(cents(ref['pairUsd']) - pair) / 100,
                             extraKg=round(kg - ref['weights']['catalogue']['pairKg'], 6),
                             sellerUnitKg=item['listingKg'], listedStock=item['listedStock'],
                             weights={'catalogue': mass}, costs=costs))
    return dict(sources={p: sha256(data).hexdigest() for p, data in raw.items()},
                checked=spec['checked'], fx=fx, reference=ref['name'], examples=examples,
                configuredPairUsd=None, installedKg=None, verifiedStop=None,
                customHarnessKg=None, customHarnessUsd=None, completeProjectUsd=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as fp:
        json.dump(result, fp, indent=2, allow_nan=False)
        fp.write('\n')
