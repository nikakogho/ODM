"""Report adverse changes by pose and by model across the three new comparisons."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from scripts import pose_trials as run, front_motion, front_trials


def hashes():
    return {**run.hashes(),'scripts/front_poses.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def changed(grids,key):
    return {(pose,i,name) for pose,rows in grids.items() for i,row in enumerate(rows)
            for name in set(row[key]['hits'])-set(row['0']['hits'])}


def summarize(data):
    before,grids = data
    if before!=run.hashes() or any(set(grids[n])!=set(run.POSES) for n in ('28','56')):
        raise ValueError('Changed sources or poses')
    result = dict(sources=hashes(),grids={},paired={})
    for n,group in grids.items():
        if any(len(rows)!=5428 for rows in group.values()):
            raise ValueError('Incomplete sample')
        result['grids'][n] = {pose:{str(k):front_motion.paired(rows,str(k),'0')
                                    for k in front_trials.AMOUNTS} for pose,rows in group.items()}
    for k in front_trials.AMOUNTS:
        a,b = [changed(grids[n],str(k)) for n in ('28','56')]
        result['paired'][str(k)] = dict(newAtBoth=len(a&b),newAtEither=len(a|b),
            modelsWithAnyNew=len({i for _,i,_ in a|b}),modelsWithSameNew=len({i for _,i,_ in a&b}))
    return result


def report():
    before = hashes()
    result = summarize(run.compute())
    if hashes()!=before:
        raise ValueError('Changed sources')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
