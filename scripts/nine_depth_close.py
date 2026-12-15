"""Compare three frozen offsets on the same paired nine-box scenes. Aggregates only."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_depth_lower as prior

ROOT, read, require, pilot = prior.ROOT, prior.read, prior.require, prior.pilot
OUTPUT = 'project/nine-depth-close.json'
GRIDS, METHODS = prior.GRIDS, prior.band.METHODS
OFFSETS = (0, 5, 10)

WORKER = r"""
'use strict';
const fs=require('node:fs'), boxes=require('./scripts/nine_boxes'), band=require('./scripts/band_turn');
const m=require('./desk/rig-model'), curve=require('./desk/belt-curve');
const {poses}=require('./project/rig-poses');
const {tasks,turns,offsets}=JSON.parse(fs.readFileSync(0,'utf8'));
const frames=[m.standing(),poses.find(p=>p.id==='right-step'),...turns];
const flat=boxes.layout('flat');
if(!frames[1] || flat.length!==9 || boxes.collisionPairs(flat).length)throw Error('Changed layout');
function run(p){
  const depth=boxes.setting(p);
  const layouts=offsets.map(offset=>[offset,boxes.place(flat,depth+offset)]);
  const out=band.screen(p,turns);
  out.depth=depth;
  for(const n of [28,56]){
    const w=curve.reference(p,n);
    for(const [i,q] of frames.entries()){
      const rule=boxes.drawing(p,q,n,w,out.change ? .5 : .25);
      const lower=out.change ? rule : boxes.drawing(p,q,n,w,.5);
      const gear=out[n][i].gear={};
      for(const [offset,items] of layouts){
        gear[offset]={rule:boxes.check(p,q,rule,items),lower:boxes.check(p,q,lower,items)};
      }
    }
  }
  return out;
}
process.stdout.write(JSON.stringify(tasks.map(run)));
"""


def sources():
    pins = prior.sources()
    require(pins == read(prior.OUTPUT)['sources'], 'Changed lower thigh comparison')
    for path in (prior.OUTPUT, 'scripts/nine_depth_close.py'):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    return pins


def evaluate(tasks, turns):
    def run(group):
        payload = json.dumps(dict(tasks=group, turns=turns, offsets=OFFSETS), allow_nan=False)
        data = json.loads(subprocess.check_output(['node', '-e', WORKER], cwd=ROOT,
                          input=payload, text=True, timeout=600))
        require(len(data) == len(group), 'Incomplete batch')
        return data

    with ThreadPoolExecutor(max_workers=8) as pool:
        groups = pool.map(run, [tasks[i:i+8] for i in range(0, len(tasks), 8)])
        return [row for group in groups for row in group]


def keys_for(rows, indices, apart):
    return [(i, j) for i, row in enumerate(rows) for j in indices
            if not apart or all(not row[g][j]['thighs'] for g in GRIDS)]


def hits(scene, offset, method):
    gear = scene['gear'][str(offset)][method]
    return {f'Box {idx} / {kind} / {name}' for kind in ('body', 'harness')
            for idx, name in gear[kind]}


def compare(rows, indices, apart, offset):
    def project(scene):
        gear = scene['gear'][str(offset)]
        return dict(scene, adjusted=gear['rule'], lowerAdjusted=gear['lower'])

    mapped = [{g: [project(s) for s in row[g]] for g in GRIDS} for row in rows]
    out = prior.compare(mapped, indices, apart)
    keys = keys_for(rows, indices, apart)
    require(len(keys) == out['n'], 'Unpaired scenes')
    out['pairs'] = {}
    for method in METHODS:
        meshes = [[hits(rows[i][g][j], offset, method) for g in GRIDS] for i, j in keys]
        counts = out['pairs'][method] = {}
        for label, op in (('either', set.union), ('both', set.intersection)):
            named = Counter(name for scene in meshes for name in op(*scene))
            counts[label] = dict(sorted(named.items()))
    return out


def changes(rows, indices, apart):
    keys = keys_for(rows, indices, apart)
    out = {}
    for method in METHODS:
        values = {off: [set.union(*(hits(rows[i][g][j], off, method) for g in GRIDS))
                        for i, j in keys] for off in OFFSETS}
        out[method] = {}
        for a, b in ((0, 5), (5, 10), (0, 10)):
            pairs = list(zip(values[a], values[b], strict=True))
            left, right = ({i for (i, j), names in zip(keys, values[off], strict=True) if names}
                           for off in (a, b))
            out[method][f'{a}to{b}'] = dict(
                cleared=sum(bool(x) and not y for x, y in pairs),
                added=sum(not x and bool(y) for x, y in pairs),
                clearedDrawings=len(left-right), addedDrawings=len(right-left),
                lostPair=sum(bool(x-y) for x, y in pairs), newPair=sum(bool(y-x) for x, y in pairs))
    return out


def report():
    pin = sources()
    old = read(prior.OUTPUT)
    population = pilot.survey.survey()
    selected = [{k: population[i][k] for k in pilot.survey.rig.MM}
                for i in pilot.indices(len(population))]
    turns = [r['pose'] for r in prior.band.prior.turn_check.hand.inputs()
             if r.get('scheduled') and r['group'] == 'left-turn']
    require(len(turns) == 25 and len(selected) == old['drawings'] == 64 and
            old['seed'] == pilot.SEED and len(population) == old['eligible'], 'Changed sample')
    rows = evaluate(selected, turns)
    require(len(rows) == 64 and all(len(r[g]) == 27 for r in rows for g in GRIDS),
            'Incomplete sequence')
    same = sum(r['change'] for r in rows)
    require(same == old['alreadyLower'] == 2 and Counter(str(r['depth']+10) for r in rows)
            == read(prior.fit.OUTPUT)['adjustedMmCounts'], 'Changed standing choices')
    check = prior.band.exceptions(rows)
    require(check == old['harnessExceptionRecheck'], 'Changed fine-grid exceptions')
    result = {}
    for label, indices in prior.fit.GROUPS.items():
        groups = result[label] = {}
        for key in ('all', 'apart'):
            apart = key == 'apart'
            parts = groups[key] = {str(off): compare(rows, indices, apart, off) for off in OFFSETS}
            require({k: v for k, v in parts['10'].items() if k != 'pairs'} == old[label][key],
                    'Changed 10 mm comparison')
            parts['changes'] = changes(rows, indices, apart)
    require(pin == sources(), 'Inputs changed during replay')
    return dict(sources=pin, eligible=len(population), seed=pilot.SEED, drawings=len(rows),
                scope='Flat boxes at nine_boxes.setting(p) plus offset. Standing rule and lower '
                      'thigh bands frozen through upright, right step and 25 scheduled left turns.',
                apart=old['apart'], offsetsMm=list(OFFSETS), alreadyLower=same, lowerMatched=True,
                pairs='Named equipment crossings per scene. Both requires the same pair on both meshes.',
                changes='Equipment on either mesh. New or lost pair counts scenes even if still flagged.',
                harnessExceptionRecheck=check, **result, loadedMotion=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    text = json.dumps(report(), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text+'\n')
