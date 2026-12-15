"""Attribute the remaining conflicts on the 64 lower-band, deeper-chest drawings."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_chest_dip as dip

ROOT, read, require, pilot = dip.ROOT, dip.read, dip.require, dip.pilot
OUTPUT = 'project/nine-remaining.json'
JS = 'scripts/nine_remaining.js'
GRIDS = dip.GRIDS
AREAS = ('waist', 'hip', 'thigh')
CLASSES = ('waistArm', 'waistThigh', 'hipArm', 'hipThigh', 'betweenThighs', 'thighPelvis')


def sources():
    pins = dip.sources()
    require(pins == read(dip.OUTPUT)['sources'], 'Changed candidate study')
    for path in (dip.OUTPUT, 'scripts/nine_chest_arm.js', JS, 'scripts/nine_remaining.py'):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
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


def classify(name):
    part, other = name.split(' / ')
    if part == 'Waist' or part.endswith(' hip'):
        area = 'waist' if part == 'Waist' else 'hip'
        if other.endswith((' arm', ' forearm', ' hand', ' thumb')):
            return area, area+'Arm'
        if other.endswith(' thigh'):
            return area, area+'Thigh'
    if part.endswith(' thigh band'):
        if other == 'Pelvis':
            return 'thigh', 'thighPelvis'
        if other.endswith((' thigh', ' thigh band')) and part[0] != other[0]:
            return 'thigh', 'betweenThighs'
    raise ValueError('Unclassified pair '+name)


def masks(rows, indices):
    # (drawing, pose) never leaves memory. Union named pairs across matching
    # meshes before counting drawings, even if different issues occur on each.
    result = {}
    for i, row in enumerate(rows):
        for j in indices:
            views = [row[g][j] for g in GRIDS]
            state = ('apart', 'disagree', 'overlap')[sum(v['thighs'] for v in views)]
            by_grid = [dip.pairs(v['after'], 'combined') for v in views]
            pairs = set.union(*by_grid)
            groups = [classify(p) for p in pairs]
            result[i,j] = dict(state=state, pairs=pairs, both=all(by_grid),
                               common=set.intersection(*by_grid), areas={a for a, _ in groups},
                               classes={c for _, c in groups}, views=views)
    return result


def sizes(keys):
    return dict(scenes=len(keys), drawings=len({i for i, j in keys}))


def patterns(data, field, groups):
    by_id = defaultdict(set)
    for (i, j), r in data.items():
        by_id[i].update(r[field])
    def summarize(groups_by_key):
        nonempty = [v for v in groups_by_key if v]
        combos = Counter('+'.join(sorted(v)) for v in nonempty)
        out = dict(any=len(nonempty), patterns=dict(sorted(combos.items())))
        for group in groups:
            total = sum(group in v for v in nonempty)
            out[group] = dict(total=total, alone=combos[group], concurrent=total-combos[group])
        return out
    return dict(scenes=summarize(r[field] for r in data.values()), drawings=summarize(by_id.values()))


def section(data):
    flagged = {k for k, r in data.items() if r['pairs']}
    names = sorted({name for r in data.values() for name in r['pairs']})
    return dict(sample=sizes(data), flagged=sizes(flagged),
                both=sizes({k for k,r in data.items() if r['both']}),
                areas=patterns(data, 'areas', AREAS), classes=patterns(data, 'classes', CLASSES),
                named={name:sizes({k for k in flagged if name in data[k]['pairs']}) for name in names})


def context(data, group):
    entries = {}
    for key, r in data.items():
        for pair in r['pairs']:
            if classify(pair)[1] != group:
                continue
            entries[key,pair] = [v['context'][pair] for v in r['views'] if pair in v['after']['harness']]
    def totals(choices):
        rows = {key for key, pair in choices}
        return dict(pairScenes=len(choices), **sizes(rows))
    out = dict(flagged=totals(entries))
    for field in ('whole', 'local', 'shared'):
        found = {k: set().union(*(v[field] for v in cases)) for k,cases in entries.items()}
        hit = {k for k, names in found.items() if names}
        both = {k for k, cases in entries.items() if len(cases)==2 and
                set(cases[0][field]) & set(cases[1][field])}
        absent = entries.keys()-hit
        out[field] = dict(either=totals(hit), both=totals(both), absent=totals(absent),
                          byBody={name:totals({k for k in hit if name in found[k]})
                                  for name in sorted(set().union(*found.values()))})
    return out


def report():
    pin = sources()
    old = read(dip.OUTPUT)
    archive = read(dip.prior.band.OUTPUT)
    population = pilot.survey.survey()
    tasks = [{k: population[i][k] for k in pilot.survey.rig.MM}
             for i in pilot.indices(len(population))]
    turns = [r['pose'] for r in dip.prior.band.prior.turn_check.hand.inputs()
             if r.get('scheduled') and r['group'] == 'left-turn']
    require(len(turns) == 25 and len(tasks) == 64 and len(population) == old['eligible']
            and old['seed'] == pilot.SEED, 'Changed sample')
    rows = evaluate(tasks, turns)
    require(len(rows)==64 and all(len(r[g])==27 for r in rows for g in GRIDS), 'Incomplete sample')
    require(Counter(str(r['depth']) for r in rows) == read(dip.prior.fit.OUTPUT)['adjustedMmCounts'],
            'Changed equipment placement')
    samples = {}
    for label, indices in dip.prior.fit.GROUPS.items():
        data = masks(rows, indices)
        prev = archive[{'upright':'standing','all':'sequence'}.get(label,label)]
        out = samples[label] = dict(all=section(data))
        for state in ('apart','overlap','disagree'):
            group = {k:r for k,r in data.items() if r['state']==state}
            require(len(group)==prev[state]['n'], 'Changed thigh control')
            out[state] = section(group)
        for g in (*GRIDS,'either','both'):
            control = old[label]['combined'][g]
            if g in GRIDS:
                named = {k:dip.pairs(r['views'][GRIDS.index(g)]['after'],'combined') for k,r in data.items()}
            else:
                named = {k:r['pairs'] if g=='either' else r['both'] for k,r in data.items()}
            require(sizes({k for k,v in named.items() if v}) ==
                    dict(scenes=control['after'],drawings=control['drawings']['after']), 'Lost failures')
            if g!='both':
                require(Counter(v for hits in named.values() for v in hits)==
                        Counter({k:v['after'] for k,v in control['byName'].items()}), 'Changed named hits')
        if label=='all':
            out['context'] = {c:context(data,c) for c in CLASSES[:4]}
            out['thighStates'] = patterns({k:dict(states={r['state']} if r['pairs'] else set())
                                          for k,r in data.items()},'states',('apart','overlap','disagree'))
    require(pin==sources(), 'Inputs changed during replay')
    return dict(sources=pin, eligible=len(population), seed=pilot.SEED, drawings=len(rows),
                scope=old['scope'], controlsMatched=True,
                counts='Union across meshes. Alone means no other group in that scene or on that drawing in this subset.',
                states='Mannequin thighs apart or intersecting on both grids, or grids disagree.',
                context='Same limb against trunk, pelvis or other thighs on the grid showing the harness hit. '
                        'Whole uses all heights. Local restricts to the vertical extent of struck harness triangles. '
                        'Shared also requires the same limb triangle. Both requires the same target on two grids. '
                        'These surface coincidences cannot show cause or rule out containment.',
                **samples, loadedMotion=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    text = json.dumps(report(), separators=(',',':'), allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text+'\n')
