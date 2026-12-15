"""Compare two frozen nine-box depths on the paired chest-turn sample. Aggregates only."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import chest_turn as chest, nine_boxes as boxes

ROOT, read, require, pilot = chest.ROOT, chest.read, chest.require, chest.pilot
OUTPUT = 'project/nine-depth-fit.json'
DEPTHS = ('fixed', 'adjusted')
GROUPS = dict(upright=[0], step=[1], turn=range(2, 27), all=range(27))

# No input files or individual results written by the worker. Both positions use
# the very same scene. The standing choice precedes either mesh's moving check.
WORKER = r"""
'use strict';
const fs=require('node:fs'), boxes=require('./scripts/nine_boxes');
const m=require('./desk/rig-model'), curve=require('./desk/belt-curve');
const {standing}=require('./desk/thigh-choice'), {inspect}=require('./scripts/chest_turn');
const {poses}=require('./project/rig-poses'), {profiles}=require('./project/rig-profiles');
const {tasks,turns}=JSON.parse(fs.readFileSync(0,'utf8'));
const frames=[m.standing(),poses.find(p=>p.id==='right-step'),...turns];
const flat=boxes.layout('flat'), fixed=boxes.place(flat,155);
if(!frames[1] || flat.length!==9 || boxes.collisionPairs(flat).length ||
   boxes.setting(profiles.find(p=>p.id==='middle'))+10!==155)throw Error('Changed control');
function run(p){
  let change,depth,adjusted;
  try{
    change=standing(p).change;
    depth=boxes.setting(p)+10;
    adjusted=boxes.place(flat,depth);
  }catch(e){return {failed:'standing'};}
  if(!Number.isFinite(depth)||depth<=0||depth%5)throw Error('Invalid depth');
  const out={change,depth};
  for(const n of [28,56]){
    let w;
    try{w=curve.reference(p,n);}
    catch(e){out[n]=frames.map(()=>({failed:'reference'})); continue;}
    out[n]=frames.map(q=>{
      let stage='scene';
      try{
        const s=boxes.drawing(p,q,n,w,change ? .5 : .25);
        stage='harness';
        const baseline=inspect(s).flags;
        stage='equipment';
        return {baseline,fixed:boxes.check(p,q,s,fixed),adjusted:boxes.check(p,q,s,adjusted)};
      }catch(e){return {failed:stage};}
    });
  }
  return out;
}
process.stdout.write(JSON.stringify({flat,rows:tasks.map(run)}));
"""


def sources():
    pins = {}
    for study in (boxes, chest, pilot):
        current = study.sources()
        require(current == read(study.OUTPUT)['sources'], 'Archived inputs changed')
        pins.update(current)
    paths = ('scripts/nine_depth_fit.py',
             boxes.OUTPUT, chest.OUTPUT, pilot.OUTPUT, 'scripts/fit_forms.py', 'scripts/body_sizes.py',
             'work/fit-forms-v1/protocol.json', 'scripts/body_lateral.py',
             'work/body-lateral-v1/protocol.json', 'project/body-sections.json',
             'scripts/shoulder_map.js', 'scripts/waist_rims.js', 'scripts/panel_motion.js')
    return {**pins, **{p: sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}}


def evaluate(tasks, turns):
    items = read(boxes.OUTPUT)['layouts']['flat']['items']

    def run(group):
        payload = json.dumps(dict(tasks=group, turns=turns), allow_nan=False)
        raw = subprocess.check_output(['node', '-e', WORKER], cwd=ROOT, text=True,
                                      input=payload, timeout=480)
        data = json.loads(raw)
        require(data['flat'] == items and len(data['rows']) == len(group), 'Changed layout or batch')
        return data['rows']

    with ThreadPoolExecutor(max_workers=8) as pool:
        groups = pool.map(run, [tasks[i:i+8] for i in range(0, len(tasks), 8)])
        return [row for group in groups for row in group]


def section(rows, indices, control=None):
    keys = [(i, j) for i in range(len(rows)) for j in indices]
    meshes = {}
    failures = Counter()
    for n in chest.GRIDS:
        mesh = {}
        for i, j in keys:
            row = rows[i]
            r = row if 'failed' in row else row[n][j]
            if 'failed' in r:
                failures[n + '/' + r['failed']] += 1
            else:
                mesh[i, j] = r
        meshes[n] = mesh

    # Discard neither difficult drawings nor pre-existing harness conflicts.
    # A failed scene on either grid is unknown in the paired comparison.
    paired = set.intersection(*(set(mesh) for mesh in meshes.values()))
    baseline = set()
    result = dict(samples=len(keys), paired=len(paired), unknown=len(keys)-len(paired),
                  failedByStage=dict(failures), existing={})
    for n, mesh in meshes.items():
        counts = {field: sum(r['baseline'][field] for r in mesh.values()) for field in chest.FIELDS}
        if control and len(mesh) == len(keys):
            require(counts == control['all'][n]['direct'], 'Changed chest-turn flags')
        result['existing'][n] = dict(checked=len(mesh), **counts)
        baseline.update(k for k in paired if mesh[k]['baseline']['any'])

    def drawings(keys):
        return len({i for i, j in keys})

    result['existing'].update(either=len(baseline), drawings=drawings(baseline))
    flags = {}
    for mode in DEPTHS:
        out = result[mode] = {}
        hits = []
        for n, mesh in meshes.items():
            grid = {k: mesh[k][mode] for k in paired}
            hit = {k for k, v in grid.items() if v['body'] or v['harness']}
            hits.append(hit)
            stats = out[n] = dict(any=len(hit), drawings=drawings(hit))
            for kind in ('body', 'harness'):
                stats[kind] = sum(bool(v[kind]) for v in grid.values())
                pairs = Counter(f'{idx} / {name}' for v in grid.values() for idx, name in v[kind])
                stats[kind+'Pairs'] = dict(sorted(pairs.items()))
        either = flags[mode] = set.union(*hits)
        out.update(either=len(either), both=len(set.intersection(*hits)), drawings=drawings(either),
                   alsoExisting=len(either & baseline), equipmentOnly=len(either - baseline),
                   combined=len(either | baseline), combinedDrawings=drawings(either | baseline))
    a, b = (flags[k] for k in DEPTHS)
    result.update(removed=len(a-b), added=len(b-a), retained=len(a & b))
    return result


def report():
    pins = sources()
    archive = read(chest.OUTPUT)
    population = pilot.survey.survey()
    selected = [{k: population[i][k] for k in pilot.survey.rig.MM}
                for i in pilot.indices(len(population))]
    turns = [r['pose'] for r in chest.turn_check.hand.inputs()
             if r.get('scheduled') and r['group'] == 'left-turn']
    require(len(turns) == archive['turnSamples'] == 25 and
            len(selected) == archive['drawings'] == 64, 'Changed sample')
    rows = evaluate(selected, turns)
    ok = [r for r in rows if 'failed' not in r]
    require(len(rows) == 64 and all(len(r[n]) == 27 for r in ok for n in chest.GRIDS),
            'Incomplete sample')
    if len(ok) == len(rows):
        require(sum(r['change'] for r in ok) == archive['changedLower'], 'Changed thigh choice')
    groups = {k: section(rows, indices, archive.get(k)) for k, indices in GROUPS.items()}
    require(pins == sources(), 'Changed inputs during comparison')
    return dict(sources=pins, eligible=len(population), seed=pilot.SEED, drawings=len(rows),
                scope='Flat nine boxes. Direct chest join and standing thigh choice. Right step and 25 scheduled left turns.',
                fixedMm=155, adjusted='nine_boxes.setting(p) + 10 mm, frozen across poses and both meshes',
                standingFailures=len(rows)-len(ok), changedLower=sum(r['change'] for r in ok),
                adjustedMmCounts=dict(sorted(Counter(r['depth'] for r in ok).items())),
                archivedDirectMatched=groups['all']['unknown'] == 0, **groups,
                loadedMotion=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    text = json.dumps(report(), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text+'\n')
