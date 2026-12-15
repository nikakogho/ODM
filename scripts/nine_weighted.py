"""Compare movement, contact interruption, and final floor support by mass and time step."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_weighted_cases as cases, nine_expand as compare

b, require, study = cases.b, cases.require, cases.study
OUTPUT = 'project/nine-weighted.json'


def sources():
    k = 'scripts/nine_weighted.py'
    return {**cases.sources(),k:sha256((b.ROOT/k).read_bytes()).hexdigest()}


def read(folder, case, method, job, setup):
    path = study.f.filename(folder/case/method,job)
    data = b.read(path)
    cfg, m, _, match = setup
    body = data['body']
    require(data['job']==list(job) and data['method']==method and data['case']==case and
            data['matchM']==match and body['movingKg']==body['totalKg']==60+m.gearKg and
            abs(body['upperKg']-m.upperMass)<1e-9 and body['ratio']==16 and body['capacityAh']==9,
            'Wrong body, reference or virtual drive')
    require(data['scenes']==(1 if data['ascent']['stop'] else 2), 'Missing moving scene')
    for run in (data['ascent'],data['trip']):
        if run:
            require((run['kg'], run['profile'], run['dt'], run['gearKg'], run['mu'])==
                    (60,'short',job[2],m.gearKg,.3) and run['stats']['maxAccelError']<1e-6,
                    'Wrong run or inconsistent acceleration')
    return data, sha256(path.read_bytes()).hexdigest()


def fields(pitch, ascent):
    load = pitch['load']
    return dict(stage=pitch['stage'], stop=pitch['stop'], riseMm=ascent['stats']['maxRiseMm'],
                freeMs=load['gap']['totalMs'] if load else None,
                finalPercent=100*load['endFraction'] if load else None)


def row(folder,case,dt,setup):
    job = (60,'short',dt,1.9)
    pitch, a = read(folder,case,'pitch',job,setup)
    exact, z = read(folder,case,'exact',job,setup)
    cfg,m = setup[:2]
    require(pitch['body']==exact['body'], 'Different moving bodies')
    result = compare.describe(pitch,exact,job,cfg,m)
    baseline = compare.describe(exact,pitch,job,cfg,m)
    return dict(case=case, dt=dt, gearKg=m.gearKg, body=pitch['body'], matchM=setup[3],
                ascentHash=compare.recovery.digest(pitch['ascent']['trace']),
                pitch=dict(result,rawHash=a),exact=dict(baseline,rawHash=z),
                **fields(result,pitch['ascent']))


def report(folder):
    pin = sources()
    require(b.read(folder/'identity.json')==cases.sources(), 'Changed motion inputs')
    rows = []
    for case in cases.CASES:
        setup = cases.prepare(case)
        rows.extend(row(folder,case,dt,setup) for dt in study.STEPS)
        require(rows[-1]['body']==rows[-2]['body'], 'Time step changed the body')
    for key in ('lowerKg','lowerInertia','lowerCentre','ratio','capacityAh'):
        require(all(r['body'][key]==rows[0]['body'][key] for r in rows), 'Unmatched '+key)
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,kg=60,shape='short',rows=rows,pricedDrive=None,physicalFit=None,
                installedMass=None,rangeValidated=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(data,fp,allow_nan=False,indent=2)
        fp.write('\n')
