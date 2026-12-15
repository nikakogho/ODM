"""Swap the absolute reverse references while retaining each layout's own motion model."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_row_motion_cases as motion

b, require, STEPS, K = motion.b, motion.require, motion.STEPS, motion.K
CASES = dict(controlCross='control', revisedCross='revised')
DONOR = dict(controlCross='revised', revisedCross='control')
filename = motion.filename


def sources():
    path = 'scripts/nine_row_cross_cases.py'
    return {**motion.sources(),path:sha256((b.ROOT/path).read_bytes()).hexdigest()}


def prepare(case):
    return motion.prepare(CASES[case])


def target(case, setup, donor):
    own = setup[3]
    return dict(k=K, referenceM=donor['referenceM'], matchM=own,
                deltaMm=1000*(donor['referenceM']-own), sourceCase=DONOR[case],
                sourceMatchM=donor['matchM'], sourceDeltaMm=donor['deltaMm'],
                sourceTarget=donor)


def run(job):
    folder, case, dt, setup, crossed = job
    require(crossed['matchM']==setup[3] and crossed['sourceCase']==DONOR[case],
            'Wrong crossed reference')
    # An alias bypasses only the unchanged-return equality assertion. All
    # motion, prefix, body and contact checks remain inside the same replay.
    with patch.dict(motion.CASES,{case:motion.CASES[CASES[case]]}):
        motion.run(job)
    data = b.read(filename(folder,case,dt))
    original = motion.near.original('revised',dt)
    if CASES[case]=='control':
        require(data['result']['ascentHash']==original['ascentHash'],'Old ascent changed')


def generate(folder, prior):
    pin = sources()
    require(b.read(prior/'identity.json')==motion.sources(),'Changed original replay')
    setups = {case:prepare(case) for case in CASES}
    targets = {CASES[case]:motion.experiment.targets(v)[K] for case,v in setups.items()}
    jobs = []
    for case,setup in setups.items():
        crossed = target(case,setup,targets[DONOR[case]])
        require(crossed['referenceM']!=targets[CASES[case]]['referenceM'],'Identical references')
        for dt in STEPS:
            original = b.read(filename(prior,CASES[case],dt))
            require(original['target']==targets[CASES[case]],'Source reference changed')
            jobs.append((folder,case,dt,setup,crossed))
    folder.mkdir()
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,jobs,timeout=1200))
    for _,case,dt,_,crossed in jobs:
        original = b.read(filename(prior,CASES[case],dt))
        revised = b.read(filename(folder,case,dt))
        require(all(revised[k]==original[k] for k in ('ascent','body','order','stepMm','planeMm'))
                and revised['result']['ascentHash']==original['result']['ascentHash']
                and revised['target']==crossed,'Changed ascent, layout or crossed reference')
        count = round(20.5/dt)+1
        require(len(revised['rotationRad'])>=count and
                revised['rotationRad'][:count]==original['rotationRad'][:count],
                'Motion differs before the changed request')
    require(pin==sources(),'Changed inputs')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--prior',type=Path,default=Path('tmp/row-motion'))
    args = parser.parse_args()
    generate(args.folder,args.prior)
