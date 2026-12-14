"""Check both mass endpoints using the same registered wall pair and the same grid objective."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from scripts import packed_balance as balance, packed_layout as layout

ROOT,search = balance.ROOT,layout.search
OUTPUT = 'project/packed-results.json'


def hashes():
    return {**balance.hashes(),**layout.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/packed_results.py',layout.OUTPUT)}}


def report():
    before = hashes()
    context = balance.inputs()
    data = layout.study.maps.layout.read(layout.OUTPUT)
    if data['sources']!=layout.hashes():
        raise ValueError('Stale placements')
    locations = search.comparison.assumptions(data['cases'][0]['items'])
    rows = []
    needed = balance.floor(context)
    for case in data['cases']:
        if any('short' in q[k]['profiles'] for q in case['checks'] for k in ('poses','motion')):
            raise ValueError('Short shape interference')
        items = case['items']
        for label in ('front','centred','edge'):
            for j in (0,1):
                result = balance.evaluate(context,items,j,locations[label])
                solved = [r for values in result['attempts'].values() for r in values if r]
                print(case['name'],label,j,len(solved),max((v['share'] for v in solved),default=None),flush=True)
                rows.append(dict(name=case['name'],location=label,**result))
    if hashes()!=before:
        raise ValueError('Inputs changed')
    return dict(sources=before,locations=locations,kg=60,profile='short',angle=balance.ANGLE,
                shifts=balance.SHIFTS,slope=search.SLOPE,needed=needed,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
