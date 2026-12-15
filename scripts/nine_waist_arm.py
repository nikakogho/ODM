"""Check fixed waist joins, a lowered upper edge, and the closer-arm guard."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_chest_angles as angles

dip, ROOT, read, require, pilot = angles.dip, angles.ROOT, angles.read, angles.require, angles.pilot
OUTPUT = 'project/nine-waist-arm.json'
JS = 'scripts/nine_waist_arm.js'
GRIDS = dip.GRIDS
FIELDS = ('upper','middle','lower','locked','lockedTop','upperEnds')


def sources():
    pins = angles.sources()
    require(pins == read(angles.OUTPUT)['sources'], 'Changed standing angle inputs')
    for name in (angles.OUTPUT, JS, 'scripts/nine_waist_arm.py'):
        pins[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    return pins


def evaluate(tasks, turns):
    def run(group):
        payload = json.dumps(dict(tasks=group, turns=turns), allow_nan=False)
        data = json.loads(subprocess.check_output(['node', JS], cwd=ROOT, input=payload,
                                                  text=True, timeout=600))
        require(len(data) == len(group), 'Incomplete batch')
        return data

    with ThreadPoolExecutor(max_workers=8) as pool:
        groups = pool.map(run, [tasks[i:i+8] for i in range(0, len(tasks), 8)])
        return [row for group in groups for row in group]


def trace(rows, indices):
    out = {}
    for field in ('any', *FIELDS):
        grids = [{(i,j,h['pair']) for i,r in enumerate(rows) for j in indices
                  for h in r[g][j]['hits'] if field=='any' or h[field]} for g in GRIDS]
        def count(values):
            return dict(named=len(values), scenes=len({(i,j) for i,j,_ in values}),
                        drawings=len({i for i,j,_ in values}))
        out[field] = dict(zip(GRIDS,map(count,grids)),either=count(set.union(*grids)),
                          both=count(set.intersection(*grids)))
    return out


def section(rows, indices, archive):
    out = dip.compare(rows, indices)
    for metric in dip.METRICS:
        for grid, data in out[metric].items():
            ref = archive[metric][grid]
            require(data['before']==ref['after'] and data['drawings']['before']==ref['drawings']['after'],
                    'Changed '+metric+' counts on '+grid)
            if 'byName' in data:
                def names(row, key):
                    return {k:v[key] for k,v in row['byName'].items() if v[key]}
                require(names(data,'before')==names(ref,'after'),'Lost named controls')
    # Use identical scene and drawing accounting for the waist/arm subset.
    subset = [{g:[{k:dict(frame[k],harness=frame[k]['waistArm'],equipment=[])
                   for k in ('before','after')} for frame in r[g]] for g in GRIDS} for r in rows]
    out['waistArm'] = dip.compare(subset, indices)['combined']
    out['trace'] = trace(rows, indices)
    for g in (*GRIDS,'either'):
        require(out['waistArm'][g]['before']==out['trace']['any'][g]['scenes'], 'Trace mismatch')
    return out


def report():
    pin = sources()
    base, guard = read(dip.OUTPUT), read(angles.OUTPUT)
    population = pilot.survey.survey()
    tasks = [{k: population[i][k] for k in pilot.survey.rig.MM}
             for i in pilot.indices(len(population))]
    turns = [r['pose'] for r in dip.prior.band.prior.turn_check.hand.inputs()
             if r.get('scheduled') and r['group'] == 'left-turn']
    require(len(turns)==25 and len(tasks)==64 and len(population)==base['eligible']
            and base['seed']==pilot.SEED and guard['anglesDeg']['closer']==-5,'Changed sample')
    rows = evaluate(tasks, turns)
    require(len(rows)==64 and all(len(r[g])==28 for r in rows for g in GRIDS),'Incomplete replay')
    require(Counter(str(r['depth']) for r in rows)==read(dip.prior.fit.OUTPUT)['adjustedMmCounts'],
            'Changed equipment placement')
    result = {k:section(rows,indices,base[k]) for k,indices in dip.prior.fit.GROUPS.items()}
    result['closer'] = section(rows,[27],guard['closer'])
    require(pin == sources(), 'Sources changed during replay')
    return dict(sources=pin, eligible=len(population), seed=pilot.SEED, drawings=len(rows),
                scope='Lower bands, deeper chest sides and +10 mm boxes. Closer guard separate from 27 poses.',
                alternative='Lower the two upper waist rows by up to 9 drawing units before trunk contouring. '
                            'Standing taper across the outer 20% of each half-width. All shared vertices fixed.',
                traceMeaning='Unchanged waist triangles still crossing the arm. Locked fixes every column '
                             'with a shared end. LockedTop also fixes the lower rows. UpperEnds allows '
                             'the upper two rows where no upper joint exists. Both requires the same named pair.',
                controlsMatched=True, maxJoinError=max(r['error'] for r in rows),
                **result, loadedMotion=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    text = json.dumps(report(),separators=(',',':'),allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
