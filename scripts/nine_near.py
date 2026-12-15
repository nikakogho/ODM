"""Summarize requested and observed lengths, stop reasons, and support after landing."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_near_cases as experiment, nine_near_summary as metrics

b, require = experiment.b, experiment.require
OUTPUT = 'project/nine-near.json'


def sources():
    return {**experiment.sources(), **{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/nine_near_summary.py','scripts/nine_near.py')}}


def original(case, dt):
    old, = [r for r in b.read(experiment.previous.OUTPUT)['rows']
            if (r['case'],r['method'],r['dt'])==(case,'pitch',dt)]
    return old


def baseline(case, dt):
    prior, = [r for r in b.read(experiment.previous.prior.OUTPUT)['rows']
              if (r['case'],r['dt'])==(case,dt)]
    require(prior['stop']=='No stationary contact' and prior['stage']=='reading','Changed zero control')
    return dict(case=case,dt=dt,gearKg=prior['gearKg'],stop=prior['stop'],
                reading=prior['pitch']['observation'])


def row(path, target, case, dt, control):
    data = b.read(path)
    r = data['result']
    require(data['target']==target and r['referenceM']==target['referenceM'],'Wrong reference')
    for key in ('case','method','matchM','gearKg','ascentHash','dt','job'):
        require(r[key]==control[key], 'Changed '+key)
    if target['k']==2:
        require(r==control,'Previous run did not reproduce')
    if r['trip']:
        require(r['trip']['prefixChecked']==481 and r['trip']['stats']['maxAccelError']<1e-6,
                'Unmatched prefix or inconsistent accelerations')
    summary = metrics.summarize(r)
    if r['trip'] and summary['stage']=='complete':
        trip = r['trip']
        gaps = experiment.previous.prior.compare.recovery.s.ref.gaps(
            trip['events'],trip['firstTouch']['s'],dt,trip['end'])
        require(abs(gaps['totalMs']-summary['freeMs'])<1e-8,'Different gap duration')
    return dict(case=case,dt=dt,k=target['k'],gearKg=r['gearKg'],target=target,
                reading=r['observed'],events=r['events'],summary=summary,
                rawHash=sha256(path.read_bytes()).hexdigest())


def report(folder):
    pin = sources()
    require(b.read(folder/'identity.json')==experiment.sources(),'Changed solver')
    rows, prior = [], []
    for case in experiment.cases.CASES:
        targets = experiment.targets(experiment.cases.prepare(case))
        for dt in experiment.cases.study.STEPS:
            control = original(case,dt)
            prior.append(baseline(case,dt))
            for k in sorted(targets):
                path = experiment.filename(folder,case,dt,k)
                rows.append(row(path,targets[k],case,dt,control))
    require(len(rows)==16 and pin==sources(),'Incomplete comparison')
    return dict(sources=pin,kg=60,shape='short',rows=rows,zero=prior,
                pricedDrive=None,physicalFit=None,precisionRequired=None,rangeValidated=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
