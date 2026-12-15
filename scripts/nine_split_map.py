"""Locate remaining obstruction intervals in the rebalanced arm replay."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import nine_split_inputs as inputs

b,require = inputs.b,inputs.require
JS = 'scripts/nine_split_map.js'
OUTPUT = 'project/nine-split-map.json'


def sources():
    return {**inputs.sources(),**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                        for k in (JS,'scripts/nine_split_map.py')}}


def run(raw):
    result = json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,input=raw,timeout=360))
    ref, = [x for x in b.read(inputs.trade.OUTPUT)['results']
            if (x['kg'],x['shape'])==(result['kg'],result['shape'])]
    for group,old in zip(result['results'],ref['results'],strict=True):
        require(group['label']==old['label'],'Different recording')
        for mode,control in enumerate(old['counts']):
            values = [x['code'] for x in group['records'] if x['mode']==mode]
            require(sum(x<0 for x in values)==control['wall'] and
                    sum(x>0 for x in values)==control['blocked'],'Changed contacts')
            for k,bit in [('low',8),('high',4),('back',16),('line',32)]:
                require(sum(bool(x&bit) for x in values if x>0)==control[k],'Changed parts')
    return result


def summarize(results):
    records = [r for row in results for g in row['results'] if g['label']!='firstB'
               for r in g['records']]
    out = {}
    for name in ('bend','lower','lowerProjected','upper','upperProjected'):
        spans = [s for r in records for s in r['spans'] if s['path']==name]
        out[name] = dict(count=sum(any(s['path']==name for s in r['spans']) for r in records),
              start=min((s['start'] for s in spans),default=None),
              end=max((s['end'] for s in spans),default=None),
              parts=sorted({s['part'] for s in spans}))
    return out


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    pin = sources()
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(run,inputs.load(args.folder)))
    summary = summarize(results)
    require(pin==sources(),'Changed inputs')
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(dict(sources=pin,summary=summary,rows=results),stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
    print(summary)
