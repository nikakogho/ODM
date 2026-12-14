"""Check whether the positions that limit synthetic builds transfer to survey models."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
from scripts import challenge_trials as run

rise,ROOT = run.rise,run.ROOT
RAISES = (0,69.65,111,120,126,127,130,135,139.3)


def hashes():
    return {**run.hashes(),'scripts/pack_challenge.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def verify(original,challenge):
    before,grids = challenge
    control = json.loads((ROOT/'project/pack-rise.json').read_bytes())
    if before!=run.hashes() or control!=rise.summarize(original) or control['firstMm']!=127:
        raise ValueError('Changed inputs')
    ids = [p['id'] for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
    tags = list(map(tuple,original[1]))
    wanted = [k+'-'+str(i) for k,i in run.TIMES]
    variants = [k+'-four' for k in wanted if k.startswith('01_02-')]
    for n in ('28','56'):
        for key,count in [('examples',13),('survey',5428)]:
            rows = grids[n][key]
            if set(rows)!=set(wanted+variants+(['left-bent','step'] if key=='examples' else [])):
                raise ValueError('Missing poses')
            if any(len(v)!=count for v in rows.values()):
                raise ValueError('Sample changed')
        for tag,label in zip(run.TIMES,wanted,strict=True):
            for j in range(len(ids)):
                expected = original[2][n]['recorded'][j*len(tags)+tags.index(tag)]
                if expected!=grids[n]['examples'][label][j]:
                    raise ValueError('Example replay changed')
    # The union of the individual maximum lower-body cases plus the upper flags.
    examples = {}
    selected = set()
    for j,ident in enumerate(ids):
        limit,pose = 0,None
        for grid in original[2].values():
            for tag,row in zip(tags,grid['recorded'][j*len(tags):(j+1)*len(tags)],strict=True):
                for cell in row.values():
                    value = rise.minimum(cell)
                    if value>limit:
                        limit,pose = value,tag
                    if rise.names(cell,rise.LIMIT):
                        selected.add(tag)
        if pose:
            selected.add(pose)
        def maximum(keys):
            return max(rise.minimum(grid['examples'][k][j][m])
                       for grid in grids.values() for k in keys for m in rise.MODES)
        if maximum(wanted)!=limit:
            raise ValueError('Selection missed a limit')
        examples[ident] = dict(replayMm=round(limit,5),representativeMm=round(maximum(['step','left-bent']),5))
    if selected!=set(run.TIMES):
        raise ValueError('Review selected poses')
    return wanted,variants,examples


def pooled(groups):
    return [[v for group in records for m in rise.MODES for v in group[m]]
            for records in zip(*groups,strict=True)]


def compare(old,extra,alternative,h):
    def sets(group):
        return [rise.names(v,h) for v in group]
    a,b,c = map(sets,(old,extra,alternative))
    def counts(rows):
        return dict(any=sum(map(bool,rows)),lower=sum(bool(v&rise.LOW) for v in rows),
                    byName=dict(sorted(Counter(k for v in rows for k in v).items())))
    def joint(x,y):
        return counts([p|q for p,q in zip(x,y,strict=True)])
    return dict(earlier=counts(a),extra=counts(b),joint=joint(a,b),four=joint(a,c),
                newModels=sum(bool(y) and not x for x,y in zip(a,b,strict=True)),
                bothEstimates=sum(bool(y) and bool(z) for y,z in zip(b,c,strict=True)))


def summarize(data):
    original,challenge = data
    wanted,variants,examples = verify(original,challenge)
    grids = challenge[1]
    results = dict(sources=hashes(),examples=examples,n=5428,poses={})
    for tag in wanted+variants:
        rows = pooled([grid['survey'][tag] for grid in grids.values()])
        results['poses'][tag] = {str(h):rise.measure(rows,h) for h in (0,127,139.3)}
    def select(keys):
        return pooled([grid['survey'][k] for grid in grids.values() for k in keys])
    old = pooled([grid[k] for grid in original[2].values() for k in rise.run.SURVEY])
    extra = select(wanted)
    alternative = select([k for k in wanted if k.startswith('01_04-')]+variants)
    results['cases'] = {str(h):compare(old,extra,alternative,h) for h in RAISES}
    return results


def report():
    before = hashes()
    result = summarize((rise.run.compute(),run.compute()))
    if before!=hashes():
        raise ValueError('Changed inputs')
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
