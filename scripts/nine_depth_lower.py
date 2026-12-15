"""Pair two frozen thigh-band choices with the same adjusted nine-box layout."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import band_turn as band, nine_depth_fit as fit

ROOT, read, require, pilot = fit.ROOT, fit.read, fit.require, fit.pilot
OUTPUT = 'project/nine-depth-lower.json'
GRIDS = band.prior.GRIDS

# Repeat the harness screen including its fine-grid exception checks. Independently
# rebuild each corresponding equipment scene with the same direct join and drop.
WORKER = r"""
'use strict';
const fs=require('node:fs'), boxes=require('./scripts/nine_boxes'), band=require('./scripts/band_turn');
const m=require('./desk/rig-model'), curve=require('./desk/belt-curve');
const {poses}=require('./project/rig-poses');
const {tasks,turns}=JSON.parse(fs.readFileSync(0,'utf8'));
const frames=[m.standing(),poses.find(p=>p.id==='right-step'),...turns];
const flat=boxes.layout('flat'), fixed=boxes.place(flat,155);
if(!frames[1] || flat.length!==9 || boxes.collisionPairs(flat).length)throw Error('Changed layout');
function run(p){
  const depth=boxes.setting(p)+10, adjusted=boxes.place(flat,depth);
  const out=band.screen(p,turns);
  out.depth=depth;
  for(const n of [28,56]){
    const w=curve.reference(p,n);
    for(const [i,q] of frames.entries()){
      const row=out[n][i];
      const rule=boxes.drawing(p,q,n,w,out.change ? .5 : .25);
      const lower=out.change ? rule : boxes.drawing(p,q,n,w,.5);
      row.baseline=row.rule.flags;
      row.fixed=boxes.check(p,q,rule,fixed);
      row.adjusted=boxes.check(p,q,rule,adjusted);
      row.lowerAdjusted=boxes.check(p,q,lower,adjusted);
    }
  }
  return out;
}
process.stdout.write(JSON.stringify(tasks.map(run)));
"""


def sources():
    pins = {}
    for study in (fit, band):
        current = study.sources()
        require(current == read(study.OUTPUT)['sources'], 'Changed source for ' + study.OUTPUT)
        pins.update(current)
    for path in (fit.OUTPUT, band.OUTPUT, 'scripts/nine_depth_lower.py'):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    return pins


def evaluate(tasks, turns):
    def run(group):
        payload = json.dumps(dict(tasks=group, turns=turns), allow_nan=False)
        data = json.loads(subprocess.check_output(['node', '-e', WORKER], cwd=ROOT,
                          input=payload, text=True, timeout=600))
        require(len(data) == len(group), 'Incomplete batch')
        return data

    with ThreadPoolExecutor(max_workers=8) as pool:
        groups = pool.map(run, [tasks[i:i+8] for i in range(0, len(tasks), 8)])
        return [row for group in groups for row in group]


def compare(rows, indices, apart):
    # Keep pairs even on already-flagged scenes. Pair identity includes the box
    # index and distinguishes gear from the existing body and harness checks.
    keys = [(i, j) for i, r in enumerate(rows) for j in indices
            if not apart or all(not r[g][j]['thighs'] for g in GRIDS)]

    def pairs(r, method, include):
        gear = r['adjusted' if method == 'rule' else 'lowerAdjusted']
        issues = set(r[method]['hits']) if include != 'equipment' else set()
        if include != 'harness':
            issues.update(f'Box {idx} / {kind} / {name}' for kind in ('body', 'harness')
                          for idx, name in gear[kind])
        return issues

    def summarize(include):
        meshes = {g: [tuple(pairs(rows[i][g][j], method, include) for method in band.METHODS)
                      for i, j in keys] for g in GRIDS}
        result = {}
        for label, op in (('either', set.union), ('both', set.intersection)):
            # A flagged scene on both meshes can involve two different pairs.
            # Keep the same-pair intersection separate from the scene counts.
            sets = [[{k for k, p in enumerate(mesh) if p[t]} for mesh in meshes.values()]
                    for t in range(2)]
            a, b = (op(*groups) for groups in sets)
            drawings = [{keys[k][0] for k in mask} for mask in (a, b)]
            result[label] = band.changes([(k in a, k in b) for k in range(len(keys))])
            result[label]['drawings'] = band.changes([(i in drawings[0], i in drawings[1])
                                                      for i in range(len(rows))])
        if include != 'harness':
            union = [(a | c, b | d) for (a, b), (c, d) in zip(*meshes.values(), strict=True)]
            result['newPair'] = sum(bool(b-a) for a, b in union)
            result['lostPair'] = sum(bool(a-b) for a, b in union)
            result['newOnFlagged'] = sum(bool(a) and bool(b-a) for a, b in union)
            result['addedPairs'] = dict(sorted(Counter(v for a, b in union for v in b-a).items()))
            result['removedPairs'] = dict(sorted(Counter(v for a, b in union for v in a-b).items()))
            if include == 'equipment':
                result.update({g: band.counts(mesh) for g, mesh in meshes.items()})
        return result

    return dict(n=len(keys), drawings=len({i for i, j in keys}),
                **{k: summarize(k) for k in ('harness', 'equipment', 'combined')})


def report():
    pin = sources()
    old, original = read(fit.OUTPUT), read(band.OUTPUT)
    population = pilot.survey.survey()
    selected = [{k: population[i][k] for k in pilot.survey.rig.MM}
                for i in pilot.indices(len(population))]
    turns = [r['pose'] for r in band.prior.turn_check.hand.inputs()
             if r.get('scheduled') and r['group'] == 'left-turn']
    require(len(turns) == 25 and len(selected) == 64 and old['all']['unknown'] == 0,
            'Changed sample or missing prior scenes')
    rows = evaluate(selected, turns)
    require(len(rows) == 64 and all(len(r[g]) == 27 for r in rows for g in GRIDS),
            'Incomplete sequence')
    same = sum(r['change'] for r in rows)
    require(same == original['alreadyLower'] == old['changedLower'] == 2 and
            Counter(str(r['depth']) for r in rows) == old['adjustedMmCounts'], 'Changed frozen choices')
    check = band.exceptions(rows)
    require(check == original['recheck'], 'Changed fine-grid exceptions')
    result = {}
    for label, indices in fit.GROUPS.items():
        archive = original[{'upright':'standing', 'all':'sequence'}.get(label, label)]
        require(band.section(rows, indices) == archive, 'Changed thigh comparison')
        require(fit.section(rows, indices) == old[label], 'Changed equipment control')
        groups = result[label] = {}
        for key in ('all', 'apart'):
            part = groups[key] = compare(rows, indices, key == 'apart')
            require(part['n'] == archive[key]['n'] and
                    all(part['harness'][k] == archive[key][k] for k in ('both', 'either')),
                    'Changed scene or drawing counts')
            if key == 'all':
                require(part['combined']['either']['rule'] == old[label]['adjusted']['combined'],
                        'Changed combined total')
    require(pin == sources(), 'Inputs changed during replay')
    return dict(sources=pin, eligible=len(population), seed=pilot.SEED, drawings=len(rows),
                scope='Direct chest join. Flat boxes frozen at nine_boxes.setting(p) + 10 mm. '
                      'Rule vs lower throughout upright, right step and 25 scheduled left turns.',
                apart='Mannequin thigh surfaces separate on both meshes in this scene.',
                pairChanges='Union of named pairs over the 28 and 56 meshes, counted once per scene.',
                alreadyLower=same, bandTurnMatched=True, depthFitMatched=True,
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
