"""Compare both larger-block alignments with the centre fixed on the same drawings."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from scripts import height_trials as run, pack_motion

ROOT = run.ROOT
OPTIONS = ('smallest','turned','leastDepth')
SHIFTS = ('centre','half','bottom')


def hashes():
    return {**run.hashes(),'scripts/pack_height.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def compare(rows):
    before = [pack_motion.flags(r[0]) for r in rows]
    out = {}
    for i,tag in enumerate(SHIFTS):
        v = [pack_motion.flags(r[i]) for r in rows]
        pairs = list(zip(v,before,strict=True))
        added = [a-b for a,b in pairs]
        out[tag] = dict(any=sum(map(bool,v)),new=sum(bool(a) and not b for a,b in pairs),
                        cleared=sum(bool(b) and not a for a,b in pairs),
                        newPair=sum(map(bool,added)),newNames=dict(sorted(Counter(x for a in added for x in a).items())),
                        byName=dict(sorted(Counter(x for a in v for x in a).items())))
    return out


def summarize(data):
    controls = json.loads((ROOT/'project/pack-motion.json').read_bytes())['grids']
    challenge = json.loads((ROOT/'project/pack-pose.json').read_bytes())['survey']
    out = dict(sources=hashes(),grids={'28':{},'56':{}})
    for before,grids in data:
        if before!=run.hashes():
            raise ValueError('Changed sources')
        for n,target in out['grids'].items():
            for pose,rows in grids[n].items():
                if pose in target or len(rows)!=(8606 if pose=='recorded' else 5428):
                    raise ValueError('Changed sample')
                ref = (challenge if pose=='left-bent' else controls)[n][pose]
                result = target[pose] = {}
                for mode in pack_motion.MODES:
                    result[mode] = {}
                    for key in OPTIONS:
                        entry = compare([r[mode][key] for r in rows])
                        if any(entry['centre'][f]!=ref[mode][key][f] for f in ('any','byName')):
                            raise ValueError('Changed centred result')
                        result[mode][key] = entry
    if any(set(v)!={'standing','step','left-bent','recorded'} for v in out['grids'].values()):
        raise ValueError('Missing poses')
    return out


def report():
    before = hashes()
    result = summarize([run.compute('survey'),run.compute('replay')])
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
