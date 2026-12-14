"""Compare projected panel interiors with the unchanged drawing for the same motion."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from scripts import relax_run as run, path_clips as study

ROOT = run.ROOT
EPS = 1e-7


def hashes():
    return {**run.hashes(),'scripts/relax_panels.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def names(items):
    return dict(sorted(Counter(k for v in items for k in v).items()))


def contacts(rows,key,ref='original'):
    before = [set(v[ref]['hits']) for v in rows]
    after = [set(v[key]['hits']) for v in rows]
    gained = [b-a for a,b in zip(before,after,strict=True)]
    lost = [a-b for a,b in zip(before,after,strict=True)]
    masked = [{k for k in v if not k.endswith(' / Chest')} for v in gained]
    return dict(anyHit=sum(map(bool,after)),added=sum(map(bool,gained)),removed=sum(map(bool,lost)),
        gained=names(gained),lost=names(lost),newExceptChest=sum(map(bool,masked)),
        endsOnly=names([set(v[key]['ends']) for v in rows]),allHits=names(after))


def summary(rows,modes):
    output = dict(n=len(rows))
    for key in modes:
        r = output[key] = contacts(rows,key)
        for metric in ('path','edge','pathAll','edgeAll','step'):
            r[metric] = study.stats([v[key][metric] for v in rows])
        for ref in ('original','targets'):
            if ref not in modes:
                continue
            r[ref] = dict(bothBetter=sum(all(row[key][k]<row[ref][k]-EPS for k in ('path','edge')) for row in rows),
                          eitherWorse=sum(any(row[key][k]>row[ref][k]+EPS for k in ('path','edge')) for row in rows))
    return output


def summarize(data):
    before,schedule,tags,rows = data
    if before!=run.hashes():
        raise ValueError('Changed sources')
    output = dict(sources=hashes(),schedule=schedule,modes=run.MODES,all=summary(rows,run.MODES),
        byClip={c:summary([r for r,(clip,_) in zip(rows,tags,strict=True) if c==clip],run.MODES)
                for c in schedule})
    prior = json.loads((ROOT/'project/panel-opposition.json').read_bytes())
    for entry,old in [(output['all'],prior['recorded']['shoulders'])]+[
            (v,prior['byClip'][k]) for k,v in output['byClip'].items()]:
        if entry['n']!=old['n']:
            raise ValueError('Changed sample')
        for k,ref in [('original','fixed'),('targets','unanimous')]:
            for metric in ('path','edge','pathAll','edgeAll'):
                if any(old[ref][metric][field]!=v for field,v in entry[k][metric].items()):
                    raise ValueError('Changed baseline '+k+' '+metric)
    output['passSensitivity'] = contacts(rows,'longer','moving')
    return output


def report():
    before = hashes()
    data = summarize(run.compute())
    if before!=hashes():
        raise ValueError('Changed sources')
    return data


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new file')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(json.dumps(result,indent=2,allow_nan=False),file=dest)
