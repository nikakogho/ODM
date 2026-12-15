"""Cross the 10 m frozen standing ledger with 128 archived drawings, aggregates only."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_turn_joint as joint, nine_region_interior as interior

read, ROOT, require = joint.read, joint.ROOT, joint.require
fit = joint.earlier.fit
MASS = 'project/nine-region-mass.json'
OUTPUT = 'project/nine-region-stance.json'
ADDED = .93
REMOVED = 3.28


def sources():
    keys = (MASS, interior.OUTPUT, joint.OUTPUT, joint.pair.OUTPUT, fit.rows.stance.PROFILES,
            'scripts/nine_depth_stance.py', 'scripts/nine_rows.py', 'scripts/nine_donning.py',
            'scripts/nine_hip_joint.py', 'scripts/nine_turn_joint.py', 'scripts/nine_region_stance.py',
            'scripts/nine_region_interior.py', 'scripts/nine_region_mass.py')
    return {k: sha256((ROOT/k).read_bytes()).hexdigest() for k in keys}


def moved(frame, stored, centre):
    # The 40 m reduction leaves the upper payload untouched. Subtract the
    # frozen stored share at its original depth before moving it and the
    # added enclosure together. Fold the constant moment into the frame term.
    require(0 <= stored <= .82, 'Unexpected stored amount')
    return replace(frame, gear=frame.gear-REMOVED+ADDED,
                   frame_moment=frame.frame_moment-(REMOVED+stored)*frame.leg+
                   (ADDED+stored)*centre/1000)


def controls():
    mass = read(MASS)
    data = [v for v in mass['rows'] if v['addedKg'] == ADDED]
    require({(v['shape'], v['dt']) for v in data} ==
            {(p, dt) for p in ('short', 'tall') for dt in (.00025, .0005)}
            and len(data) == 4, 'Missing static cases')
    heights = {p['id']: p['stature'] for p in read(fit.rows.stance.PROFILES)['profiles']}
    template = fit.rows.stance.templates()[0]['nominal']
    frames = fit.rows.moved(template, fit.rows.shift(fit.rows.geometry('LBD', 10), 'nominal'))
    archived = [v for v in read(fit.rows.stance.depth.pack.OUTPUT)['rows']
                if v['pairKg'] == fit.rows.stance.depth.PAIR]
    require(len(frames) == len(archived) == 9, 'Unexpected frame count')
    prepared, checked = [], []
    for v in data:
        k, shape, stored = v['kg'], v['shape'], v['storedKg']
        region = [moved(f, stored, mass['region']['centreMm'][1]) for f in frames]
        f, = [g for g, r in zip(region, archived, strict=True) if (r['kg'], r['shape']) == (k, shape)]
        margin = f.margin(k, heights[shape], v['static']['planeMm'])
        require(abs(stored+v['activeKg']-.82) < 1e-10 and abs(f.gear-v['gearKg']) < 1e-10 and
                abs(f.leg*1000-v['preMm'][1]) < 1e-8 and abs(margin-v['heelMm']) < 1e-8 and
                all(abs(g.gear-f.gear) < 1e-10 for g in region), 'Lost frozen static control')
        checked.append(dict(shape=shape, kg=k, dt=v['dt'], storedKg=stored, heelMm=margin,
                            errorMm=abs(margin-v['heelMm'])))
        prepared.append(region)
    return checked, prepared


def score(sample, frames):
    scores = []
    for r in sample:
        h, plane = r['profile']['stature'], r['planeMm']
        scores.append((fit.joint([fit.bounds(f, h, plane) for f in frames]),
                       min(f.margin(60, h, plane) for f in frames),
                       min(f.margin(r['kg'], h, plane) for f in frames)))
    return scores


def summarize(scores, ids, previous):
    passing = {i for i in ids if scores[i][0] == 60}
    before = ids & previous
    return dict(drawings=len(ids), pass60=len(passing),
                minimumKg=fit.joint([scores[i][0] for i in ids]) if ids else None,
                pairedPass=sum(scores[i][2] > fit.EPS_MM for i in ids),
                gained=len(passing-before), lost=len(before-passing),
                worst60Mm=min((scores[i][1] for i in ids), default=None))


def report(folder, turns):
    pins = sources()
    verified, flags = interior.report(folder, turns)
    require(verified == read(interior.OUTPUT) and len(flags) == 128, 'Changed storage controls')
    sample, masks = joint.pair.masks(turns)
    tables = joint.earlier.intervals(sample)
    old = read(joint.OUTPUT)['rows']
    for cohort, start in [('original', 0), ('next', 64)]:
        check = joint.intersect(masks, tables, cohort, set(range(start, start+64)))
        require(check == [v for v in old if v['cohort'] == cohort], 'Lost individual turn controls')
    ids = set(range(128))
    gear, harness = masks['all', 'right']
    clear = ids-gear-harness
    previous = {i for i in ids if tables['nominal', 'base'][i] == 60}
    prior = {i for i in clear if tables['both', 'base'][i] == 60}
    storage = {i for i, v in enumerate(flags) if v['clear']}
    require(len(prior) == 108 and len(prior & storage) == verified['rows'][-1]['prior']['clear'],
            'Lost paired storage comparison')
    groups = dict(all128=ids, prior108=prior, geometry=clear, storage=storage,
                  matched=clear & storage, priorMatched=prior & storage)
    checked, frames = controls()
    cases = [score(sample, f) for f in frames]
    combined = [(fit.joint(list(a)), min(b), min(c)) for values in zip(*cases, strict=True)
                for a, b, c in [zip(*values, strict=True)]]
    labels = [f"{v['shape']}-{v['dt']*1000:g}ms" for v in checked]+['joint']
    rows = [dict(case=name, **{k: summarize(scores, group, previous) for k, group in groups.items()})
            for name, scores in zip(labels, [*cases, combined], strict=True)]
    require(pins == sources(), 'Changed study inputs')
    return dict(sources=pins, controls=checked, gearKg=frames[0][0].gear, addedKg=ADDED,
                priorNominal60=len(previous), wearerKg=[60, 120], framesPerDrawing=9,
                rows=rows, actualPacking=None, physicalFit=None, adjustmentVerified=None, loadedMotion=None,
                scope='Floor only. Gains and losses compare nominal 50 m standing on the same subset. '
                      'Geometry uses 51 earlier poses and storage only the 10 selected poses. '
                      'Four frozen 22 s allocations, no prediction of contents for a survey drawing.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('folder', 'turns', 'output'):
        parser.add_argument('--'+key, type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    data = report(args.folder, args.turns)
    with args.output.open('x', encoding='utf8', newline='\n') as fp:
        json.dump(data, fp, allow_nan=False, indent=2)
        fp.write('\n')
