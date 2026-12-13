"""Compare lower band contours in all paired survey drawings without storing individual data."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import subprocess
from pathlib import Path

from scripts import fit_sweep


ROOT = fit_sweep.ROOT
PROTOCOL = ROOT/'work/fit-flare-v1/protocol.json'
PLAN = json.loads(PROTOCOL.read_bytes())
BASE = json.loads((ROOT/'work/fit-sweep-v1/summary.json').read_bytes())
PROFILE = json.loads((ROOT/'work/fit-profile-v1/summary.json').read_bytes())
PAIRS = {'fixedVsStraight': ('straight','fixed'), 'hipVsStraight': ('straight','hip'),
         'hipVsFixed': ('fixed','hip')}


def manifest():
    pins = {**BASE['hashes'], **PROFILE['hashes'], **PLAN['inputs']}
    paths = [*pins, 'scripts/fit_flare.py', 'scripts/fit_flare.js', PROTOCOL.relative_to(ROOT).as_posix()]
    hashes = {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}
    if any(hashes[name]!=value for name,value in pins.items()):
        raise ValueError('Changed source')
    if (PLAN['variants']!=['straight','fixed','hip'] or PLAN['k']!=PROFILE['budget']['k']
            or BASE['hashes']!=fit_sweep.manifest() or BASE['surveySha256']!=PROFILE['surveySha256']):
        raise ValueError('Changed variants or references')
    return hashes


def validate(result, expected):
    valid = result['valid']
    if not expected == result['n'] == valid+sum(result['invalid'].values())+result['errorCases']:
        raise ValueError('Incomplete input counts')
    for mode in PLAN['variants']:
        m = result[mode]
        if not (m['contact']+m['clear']==valid and m['pairs']>=m['contact']
                and m['waist']==m['byGroup'].get('Waist surround',0)
                and all(max(m[k].values(),default=0)<=m['contact']<=sum(m[k].values())
                        for k in ('byGroup','byPart','byKind'))):
            raise ValueError('Inconsistent contact totals')
    for name, (old,new) in PAIRS.items():
        for key,measure in [('any','contact'),('waist','waist')]:
            counts = result['paired'][name][key]
            if (sum(counts.values())!=valid or counts['both']+counts['cleared']!=result[old][measure]
                    or counts['both']+counts['newContact']!=result[new][measure]):
                raise ValueError('Inconsistent paired counts')


def worker(rows):
    p = subprocess.run(['node','scripts/fit_flare.js'],cwd=ROOT,text=True,check=True,
                       input=json.dumps(rows,allow_nan=False),stdout=subprocess.PIPE)
    result = json.loads(p.stdout)
    validate(result,len(rows))
    return result


def decide(result):
    original = {k:v for k,v in result['straight'].items() if k!='waist'}
    matched = (original==BASE['independent'] and original['contact']==1535 and result['straight']['waist']==1314
               and all(result[k]==BASE[k] for k in ('n','valid','invalid','errorCases')))
    prefer = matched and all(result['hip'][key]<result[mode][key]
                             for mode in ('straight','fixed') for key in ('contact','waist'))
    prefer = prefer and all(result['paired'][pair]['any']['newContact']==0
                            for pair in ('hipVsStraight','hipVsFixed'))
    return dict(referenceReproduced=matched, preferHipForDrawing=prefer)


def report():
    sources = manifest()
    forms = fit_sweep.fit_forms
    grid = forms.source_grid()
    rows = forms.survey()
    cells = forms.group(rows,grid)
    if len(cells)!=BASE['gridCells'] or len(rows)!=BASE['n'] or len(rows)!=5428:
        raise ValueError('Changed grid')
    result = {}
    print('Verified survey and grid, starting six workers.',flush=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        for batch in pool.map(worker,[rows[i::6] for i in range(6)]):
            fit_sweep.add(result,batch)
            print('Processed',result['n'],flush=True)
    validate(result,len(rows))
    if sources!=manifest():
        raise ValueError('Sources changed during comparison')
    return dict(scope=PLAN['decision'],hashes=sources,k=PLAN['k'],gridCells=len(cells),
                surveySha256=BASE['surveySha256'],**result,**decide(result))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    path = parser.parse_args().output
    if path.exists():
        parser.error('Fresh output required')
    data = report()
    with path.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(data,fp,indent=2,allow_nan=False)
        fp.write('\n')
    print(data['paired'],data['referenceReproduced'],data['preferHipForDrawing'])
