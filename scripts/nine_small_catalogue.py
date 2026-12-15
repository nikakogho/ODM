"""Stress the earlier label ratios with conflicting records for one article."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_offset_space as space

ROOT, read = space.ROOT, space.read
OUTPUT = 'project/nine-small-catalogue.json'
INPUT = 'project/nine-small-catalogue-inputs.json'


def sources():
    files = (INPUT, space.OUTPUT, space.scope.OUTPUT, 'scripts/nine_small_catalogue.py')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}


def report():
    pins = sources()
    evidence, boxes, scope = (read(k) for k in (INPUT, space.OUTPUT, space.scope.OUTPUT))
    if boxes != space.report():
        raise ValueError('Offset comparison changed')
    item, smaller = evidence['skylotec'], evidence['pmi']
    if item['listingDiameterMm'] != 11 or smaller['metresAt11mm'] is not None:
        raise ValueError('Recheck diameter evidence')
    active = scope['coveredActiveLowerM']
    rows = []
    for source in ('catalogueL','listingL'):
        litres = item[source]
        rate = litres/item['metres']
        ml = (10-active)*500*rate
        rows.append(dict(source=source, litres=litres, coveredMl=ml,
                         roomMl=boxes['representativeMl']-ml,
                         guardedRoomMl=boxes['guardedMl']-ml, pair32L=(32-active)*rate))
    if pins != sources():
        raise ValueError('Inputs changed')
    return dict(sources=pins, rows=rows, pairKg=2*item['listingKg'],
                netPairEur=2*item['netEur'], grossPairEur=2*item['grossEur'],
                smallerL=smaller['cubicInches']*2.54**3/1000,
                scope='Mutually exclusive nominal label sensitivities. The catalogue row '
                      'conditionally shares the web diameter. No scaling of empty mass or price. '
                      'The smaller 10 mm record has no 11 mm projection.',
                installedKg=None, physicalFit=None, pairUsd=None, completeProjectUsd=None,
                resolvedLitres=None, packingEfficiency=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as target:
        json.dump(result,target,indent=2,allow_nan=False)
        target.write('\n')
