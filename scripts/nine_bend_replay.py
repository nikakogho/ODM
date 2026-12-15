"""Recalculate mass and stance before accepting any improvement on the matched sample."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

from scripts import nine_bends as screen

study,cases,b,require = screen.study,screen.cases,screen.b,screen.require
prior = cases.prior
OUTPUT = 'project/nine-bend-replay.json'
JS = 'scripts/nine_bend_replay.js'


def sources():
    pin = screen.sources()
    require(pin==b.read(screen.OUTPUT)['sources'],'Changed screen')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (screen.OUTPUT,JS,'scripts/nine_bend_replay.py')}}


def refit(case,eyes,ends,via):
    old = prior.v.trial
    def replace(case,eyes,ends,selected):
        require(tuple(selected)==screen.START,'Changed baseline')
        return old(case,eyes,ends,via)
    # Keep the entire frame accounting and 201 balance checks from the branch comparison.
    with patch.object(prior.v,'trial',replace):
        info,data = prior.trial(case,eyes,ends,1.9)
    require(data['via'][1]==via,'Wrong bend')
    return info,data


def summarize(results):
    totals = {}
    expected = b.read(study.OUTPUT)['totals']
    for label,names in study.GROUPS.items():
        groups = [g for r in results for g in r['results'] if g['label'] in names]
        totals[label] = {}
        require(sum(g['n'] for g in groups)==expected[label]['shared'],'Lost samples')
        for i,mode in enumerate(cases.MODES):
            parts = [g['counts'][i] for g in groups]
            v = {k:sum(p[k] for p in parts) for k in parts[0]}
            ref = expected[label]['modes'][mode]['shared']['blocked'][-1]
            require(v['blocked']==ref+v['added']-v['removed']-v['wallOldBlocked'],'Unmatched change')
            totals[label][mode] = dict(v,before=ref,includingWall=v['blocked']+v['wall'])
    return totals


def report(folder):
    pin = sources()
    comparison = b.read(screen.OUTPUT)
    choice = comparison['options'][comparison['selected']]
    via = choice['via']
    require(tuple(via)!=screen.START,'No alternative selected')
    coverage,rows = study.read(folder)
    eyes,ends,groups,radius = prior.inputs()
    require(cases.augment(groups)==coverage,'Different markers')
    controls = b.read(prior.OUTPUT)['rows']
    jobs = []
    for case in prior.d.prepare():
        shape,base = case[:2]
        kg = base.kg
        row, = [r for r in rows if (r['kg'],r['shape'])==(kg,shape)]
        ref, = [r['info'][-1] for r in controls if (r['kg'],r['shape'])==(kg,shape)]
        info,trial = refit(case,eyes,ends,via)
        delta = info['lengthMm']-ref['lengthMm']
        require(choice['minChangeMm']-1e-6<=delta<=choice['maxChangeMm']+1e-6,'Length mismatch')
        jobs.append((dict(kg=kg,id=shape,trial=trial,radius=radius,groups=screen.matched(row,groups)),info))
    def worker(job):
        payload,info = job
        data = json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,text=True,timeout=360,
            input=json.dumps(payload,allow_nan=False,separators=(',',':'))))
        print(data['kg'],data['shape'],flush=True)
        return dict(data,geometry=info)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(worker,jobs))
    totals = summarize(results)
    require(pin==sources() and len(results)==9,'Incomplete comparison')
    return dict(sources=pin,via=via,results=results,totals=totals,gearKg=30,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--grip',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report(args.grip)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
    print(data['totals']['second']['both'])
