"""Compare both band contours against each one on the same unoccupied drawings."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_thigh_edge as thigh, nine_waist_arm as waist

ROOT, read, require, pilot = thigh.ROOT, thigh.read, thigh.require, thigh.pilot
dip, GRIDS = thigh.prior, thigh.GRIDS
JS = 'scripts/nine_bands_together.js'
OUTPUT = 'project/nine-bands-together.json'
GROUPS = {**dip.prior.fit.GROUPS, 'closer': [27]}


def sources():
    pin = {}
    for study in (thigh,waist):
        current = study.sources()
        require(current == read(study.OUTPUT)['sources'], 'Changed '+study.OUTPUT)
        pin.update(current)
    for path in (thigh.OUTPUT, waist.OUTPUT, JS, 'scripts/nine_bands_together.py'):
        pin[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    return pin


def replay():
    """Keep the returned rows in memory, ordered by pilot.indices."""
    old = read(thigh.OUTPUT)
    population = pilot.survey.survey()
    selected = [{k:population[i][k] for k in pilot.survey.rig.MM}
                for i in pilot.indices(len(population))]
    turns = [r['pose'] for r in dip.prior.band.prior.turn_check.hand.inputs()
             if r.get('scheduled') and r['group']=='left-turn']
    require(len(turns)==25 and len(selected)==64 and len(population)==old['eligible']
            and old['seed']==pilot.SEED, 'Changed sample')
    with patch.object(dip,'JS',JS):
        rows = dip.evaluate(selected,turns)
    require(len(rows)==64 and all(len(r[g])==28 for r in rows for g in GRIDS), 'Incomplete replay')
    require(Counter(str(r['depth']) for r in rows)==read(dip.prior.fit.OUTPUT)['adjustedMmCounts'],
            'Changed standing adjustment')
    return rows


def masks(rows, indices=range(27)):
    """Private flags for paired follow-ups. Closer standing is at index 27."""
    result = []
    for r in rows:
        views = [r[g][j] for j in indices for g in GRIDS]
        result.append(dict(gear=any(v['after']['equipment'] for v in views),
                           harness=any(v['after']['harness'] for v in views),
                           thighOverlap=any(v['thighs'] for v in views)))
    return result


def section(rows, indices, apart):
    overlap = {(i,j):sum(r[g][j]['thighs'] for g in GRIDS)
               for i,r in enumerate(rows) for j in indices}
    keys = {k for k,n in overlap.items() if not apart or n==0}
    def compare(control):
        blank = dict(harness=[], equipment=[], fold=[], degenerate=[])
        # Mask at scene level so two grids cannot contribute different subsets.
        def pair(i,j,v):
            if (i,j) not in keys:
                return dict(before=blank,after=blank)
            return dict(before=v[control],after=v['after'])
        selected = [{g:[pair(i,j,r[g][j]) for j in indices] for g in GRIDS}
                    for i,r in enumerate(rows)]
        out = dip.compare(selected,range(len(indices)))
        out.update(n=len(keys),drawings=len({i for i,j in keys}))
        return out
    result = compare('before')
    alt = compare('waist')
    result['vsWaist'] = alt['combined']
    result['overlap'] = dict(both=sum(overlap[k]==2 for k in keys),
                             disagree=sum(overlap[k]==1 for k in keys))
    return result,alt


def summarize(rows):
    a,b = read(thigh.OUTPUT), read(waist.OUTPUT)
    result = {}
    for label, indices in GROUPS.items():
        groups = result[label] = {}
        for subset in ('all','apart'):
            current, control = section(rows,indices,subset=='apart')
            if label!='closer':
                thigh.verify(current,a[label][subset])
            if subset=='all':
                thigh.verify(control,b[label])
            groups[subset] = current
        totals = groups['all']
        require(totals['n']-sum(totals['overlap'].values())==groups['apart']['n'], 'Changed mask')
        views = masks(rows,indices)
        for k,expected in [('gear','equipment'),('harness','harness')]:
            require(sum(v[k] for v in views)==totals[expected]['either']['drawings']['after'],
                    'Changed drawing mask')
    return result


def report():
    pin = sources()
    rows = replay()
    result = summarize(rows)
    require(pin==sources(),'Changed inputs during replay')
    return dict(sources=pin,eligible=read(thigh.OUTPUT)['eligible'],seed=pilot.SEED,drawings=len(rows),
                offsetMm=10, chestDip=10.5, lowerDrop=.5, closerDeg=-5,
                scope='Same direct joins, standing gear choice and lower bands. Before uses the '
                      'inner thigh contour alone. After adds the lowered upper waist sides. '
                      'vsWaist starts from the waist change alone. Closer standing is separate.',
                apart='Neither mesh shows thigh overlap. Disagreements remain in the full counts.',
                controlsMatched=True,maxJoinError=max(r['error'] for r in rows),
                **result,loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    text = json.dumps(report(),separators=(',',':'),allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
