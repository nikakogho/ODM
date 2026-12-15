"""Compare the full common sample at the original near-wall balance before refitting."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
from scripts import nine_lower as prior

study,b,require = prior.study,prior.b,prior.require
cases = study.cases
JS = 'scripts/nine_bends.js'
OUTPUT = 'project/nine-bends.json'
START = (720,50,-50)
GRID = [START]+[q for q in product((720,620),(-310,-220,-150,-50,50,150),(-120,-50,50,170,280))
                if q!=START]


def sources():
    pin = prior.sources()
    require(pin==b.read(prior.OUTPUT)['sources'],'Changed crossing map')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (prior.OUTPUT,JS,'scripts/nine_bends.py')}}


def matched(row,groups):
    selected = []
    for old,group in zip(row['groups'],groups,strict=True):
        require(group['label']==old['label'],'Different groups')
        rows = []
        for r,p in zip(old['data'],group['rows'],strict=True):
            require(r['index']==p['index'] and r['flag']==p['flag'],'Different poses')
            if min(map(min,r['hits']))>=0:
                rows.append(dict(**p,control=[x[-1] for x in r['hits']]))
        selected.append(dict(label=old['label'],rows=rows))
    return selected


def summarize(rows,j):
    results = {}
    expected = b.read(study.OUTPUT)['totals']
    for clip,labels in study.GROUPS.items():
        groups = [g for row in rows for g in row['results'] if g['label'] in labels]
        require(sum(g['n'] for g in groups)==expected[clip]['shared'],'Changed positions')
        results[clip] = {}
        for k,name in enumerate(cases.MODES):
            parts = [g['counts'][j][k] for g in groups]
            total = {key:sum(r[key] for r in parts) for key in parts[0]}
            ref = expected[clip]['modes'][name]
            require(total['blocked']==ref['shared']['blocked'][-1]+total['added']-total['removed'],
                    'Changed control')
            if not j:
                require(total['clean']==ref['clean']['blocked'][-1],'Changed clean count')
            results[clip][name] = total
    combined = [results['first'][k]['blocked']+results['second'][k]['blocked'] for k in cases.MODES]
    changes = [r['lengths'][j]-r['lengths'][0] for r in rows]
    return dict(via=GRID[j],clips=results,combined=combined,peak=max(combined),
                minChangeMm=min(changes),maxChangeMm=max(changes))


def report(grip,lower):
    pin = sources()
    coverage,rows = study.read(grip)
    groups = cases.prior.inputs()[2]
    require(cases.augment(groups)==coverage,'Changed marker availability')
    cache = [json.loads(raw) for raw in prior.inputs(lower)]
    def worker(row):
        kg,shape = row['kg'],row['shape']
        base, = [r for r in cache if (r['shape'],r['kg'])==(shape,kg)]
        payload = dict(kg=kg,id=shape,trial=base['trials'][-1],options=GRID,groups=matched(row,groups))
        result = json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,text=True,timeout=480,
                input=json.dumps(payload,allow_nan=False,separators=(',',':'))))
        print(shape,kg,flush=True)
        return result
    with ThreadPoolExecutor(max_workers=6) as pool:
        records = list(pool.map(worker,rows))
    stats = [summarize(records,j) for j in range(len(GRID))]
    eligible = [x for x in stats if x['maxChangeMm']<=0]
    best = min(eligible,key=lambda x:(x['peak'],sum(x['combined']),x['maxChangeMm']))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,options=stats,selected=stats.index(best),balanced=None,
                digests=[sha256(json.dumps(r,sort_keys=True).encode()).hexdigest() for r in records])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('grip','lower','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    data = report(args.grip,args.lower)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
    print(data['options'][data['selected']])
