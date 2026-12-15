"""Compare nearby static reverse references with the identical motion replay."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_reverse as previous

b, cases, require = previous.b, previous.cases, previous.require
STEPS = (2,1,3,4)  # quarters of one percentage point off full vertical line support


def sources():
    pin = previous.sources()
    require(pin==b.read(previous.OUTPUT)['sources'], 'Changed single-step comparison')
    return {**pin, **{key:sha256((b.ROOT/key).read_bytes()).hexdigest()
                      for key in (previous.OUTPUT,'scripts/nine_near_cases.py')}}


def targets(setup):
    cfg, m, _, match = setup
    drive = cases.drive
    dx = cases.load.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0][0]
    dx -= cfg['geometry']['left_eye_lower_local_m'][0]
    end = list(drive.slip.solve(m,.3,200))[-1]
    measure = drive.prior.equal.line.measure
    require(measure(m,end,1.,cfg['cable'],dx)[0]==match,'Changed full support length')
    result = {}
    for k in STEPS:
        share = (400-k)/400
        # Every test starts from the same end. No chained intermediate steps.
        q = drive.slip.advance(m,share,.3,end['s'])
        length, pull, _ = measure(m,q,share,cfg['cable'],dx)
        reference = (length*1000)/1000  # same conversion as the archived control
        result[k] = dict(k=k,lineShare=share,referenceM=reference,matchM=match,
                         deltaMm=1000*(reference-match),groundN=q['ground'],pullN=pull,
                         mode='slide' if q['direction'] else 'stick',frictionN=q['horizontal'])
    return result


def filename(folder, case, dt, k):
    return folder/f'{case}-{round(1e6*dt)}-{k}.json'


def run(job):
    raw, folder, setup, case, dt, target = job
    k = target['k']
    result = previous.run((raw,case,dt,'pitch',setup,target['referenceM']))
    if k==2:
        old, = [r for r in b.read(previous.OUTPUT)['rows'] if r['method']=='pitch'
                and r['case']==case and r['dt']==dt]
        require(json.loads(json.dumps(result))==old, 'Changed control')
    with filename(folder,case,dt,k).open('x',encoding='utf8') as fp:
        json.dump(dict(target=target,result=result),fp,allow_nan=False)
    trip = result['trip']
    print(case,dt,k,trip['end'] if trip else 22,trip['stop'] if trip else result['noEstimate'],flush=True)


def generate(raw,folder):
    pin = sources()
    setups = {key:cases.prepare(key) for key in cases.CASES}
    refs = {key:targets(v) for key,v in setups.items()}
    folder.mkdir()
    jobs = [(raw,folder,setup,key,dt,refs[key][k]) for dt in cases.study.STEPS
            for k in STEPS for key,setup in setups.items()]
    with ProcessPoolExecutor(max_workers=16) as pool:
        list(pool.map(run,jobs,timeout=600))
    require(pin==sources(), 'Changed motion inputs')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--weighted',type=Path,required=True)
    parser.add_argument('--folder',type=Path,required=True)
    args = parser.parse_args()
    generate(args.weighted,args.folder)
