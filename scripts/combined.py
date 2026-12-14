"""Pair four whole-harness layouts at two wrist directions. Export aggregate counts only."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess

from scripts import hand_replay as hand, rig_coverage as coverage

PROJECT = hand.ROOT / 'project'
MODES = ('original', 'midpoint')
LAYOUTS = ('original', 'chest', 'legs', 'combined')


def paired(base, changed):
    pairs = list(zip(base, changed, strict=True))
    return dict(total=sum(changed), added=pairs.count((False, True)), cleared=pairs.count((True, False)))


def summary(rows, detail=True):
    out = dict(n=len(rows))
    for mode in MODES:
        group = [row[mode] for row in rows]
        result = out[mode] = {}
        for layout in LAYOUTS if detail else ('original', 'combined'):
            result[layout] = {key: paired([r['original'][key] for r in group], [r[layout][key] for r in group])
                              for key in ('harness', 'gear')}
        if detail:
            def issues(case):
                return set(case['parts'] + case['other'])
            old = [issues(r['original']) for r in group]
            new = [issues(r['combined']) for r in group]
            if any(bool(issues(c)) != c['harness'] for r in group for c in r.values()):
                raise ValueError('Incomplete attribution')
            result['issues'] = {k: paired([k in s for s in old], [k in s for s in new])
                                for k in sorted(set().union(*old, *new))}
            # These drawings pass only when both changes are applied together.
            result['needsBoth'] = sum(r['original']['harness'] and r['legs']['harness']
                                      and r['chest']['harness'] and not r['combined']['harness'] for r in group)
            result['vsSingle'] = {k: paired([r[k]['harness'] for r in group],
                                           [r['combined']['harness'] for r in group])
                                  for k in ('chest', 'legs')}
    if detail:
        out['wristChange'] = {k: paired([r['original']['combined'][k] for r in rows],
                                        [r['midpoint']['combined'][k] for r in rows])
                              for k in ('harness', 'gear')}
    return out


def compute(frames):
    batches = [frames[i:i+29] for i in range(0, len(frames), 29)]
    with ThreadPoolExecutor(max_workers=6) as pool:
        parts = pool.map(lambda batch: hand.worker(batch, Path(__file__).with_suffix('.js')), batches)
        return [row for part in parts for row in part]


def survey_batch(records):
    rows = [{k: r[k] for k in coverage.rig.MM} for r in records]
    proc = subprocess.run(['node', str(Path(__file__).with_suffix('.js'))], timeout=300, text=True,
                          input=json.dumps(dict(survey=rows), allow_nan=False), capture_output=True)
    if proc.returncode:
        raise ValueError(proc.stderr[:500])
    result = json.loads(proc.stdout)
    if len(rows) != len(result):
        raise ValueError('Incomplete survey batch')
    return result


def survey_summary(rows, poses, detail=True):
    out = dict(n=len(rows))
    if len(rows) < 30:
        raise ValueError('Small subgroup')
    for layout in ('original', 'combined'):
        out[layout] = {key: sum(any(r[p][layout][key] for p in poses) for r in rows)
                       for key in ('harness', 'gear')}
    for key in ('harness', 'gear'):
        out[key] = paired(*[[any(r[p][layout][key] for p in poses) for r in rows]
                            for layout in ('original', 'combined')])
    if detail:
        def issues(layout):
            return [set(x for p in poses for x in r[p][layout]['parts'] + r[p][layout]['other']) for r in rows]
        old, new = issues('original'), issues('combined')
        out['issues'] = {k: paired([k in s for s in old], [k in s for s in new])
                         for k in sorted(set().union(*old, *new))}
    return out


def survey():
    rig = coverage.rig
    records = rig.survey()
    if len(records) != 5428 or rig.report(records) != json.loads((PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Changed survey')
    with ThreadPoolExecutor(max_workers=4) as pool:
        batches = [records[i:i+230] for i in range(0, len(records), 230)]
        rows = [r for part in pool.map(survey_batch, batches) for r in part]
    prior = json.loads((PROJECT/'leg-gap-survey.json').read_bytes())
    poses = ('standing', 'rightStep')
    out = {p: survey_summary(rows, [p]) for p in poses}
    out['either'] = survey_summary(rows, poses)
    for k, result in out.items():
        for key in ('harness', 'gear'):
            if result['original'][key] != prior[k]['current'][key]['total']:
                raise ValueError((k, key, 'Survey baseline mismatch'))
    if out['standing']['issues']['Chest']['total'] != 169:
        raise ValueError('Changed standing chest model')
    out['byMass'] = []
    for (lo, hi), old in zip(coverage.BANDS, prior['byMass'], strict=True):
        subset = [r for rec, r in zip(records, rows, strict=True) if lo <= rec['mass'] <= hi]
        sub = survey_summary(subset, poses, False)
        if sub['n'] != old['n'] or sub['original']['harness'] != old['current']['harness']['total']:
            raise ValueError('Mass group mismatch')
        out['byMass'].append(dict(minKg=lo/10, maxKgInclusive=hi/10, **sub))
    out['revision'] = rig.fit_study.REVISION
    return out


def recheck(sampled, builds):
    flagged = [(frame, p, row) for frame, cases in sampled for p, row in zip(builds, cases, strict=True)
               if row['midpoint']['combined']['harness'] and
               (not row['original']['combined']['harness'] or not row['midpoint']['chest']['harness'])]
    inputs = [dict(profile=p['id'], pose=f['pose'], arms=f['arms']) for f, p, _ in flagged]
    proc = subprocess.run(['node', str(Path(__file__).with_suffix('.js'))], timeout=120, text=True,
                          input=json.dumps(dict(recheck=inputs), allow_nan=False), capture_output=True, check=True)
    out = []
    for (frame, p, row), checks in zip(flagged, json.loads(proc.stdout), strict=True):
        for key, case in checks['28'].items():
            mode, layout = key.split('_')
            if case['harness'] != row[mode][layout]['harness']:
                raise ValueError('Changed recheck')
        out.append(dict(build=p['id'], clip=frame['clip'], group=frame['group'], checks=checks))
    return out


def report():
    frames = [r for r in hand.inputs() if r.get('scheduled') or r['viewer']]
    rows = compute(frames)
    builds = json.loads((PROJECT/'rig-profiles.json').read_bytes())['profiles']
    wrist = json.loads((PROJECT/'wrist-replay.json').read_bytes())
    if {r['group']: r['arms'] for r in frames if r['viewer']} != wrist['arms']:
        raise ValueError('Viewer wrist mismatch')
    sampled = [(r, cases) for r, cases in zip(frames, rows, strict=True) if r.get('scheduled')]
    viewer = [case for r, cases in zip(frames, rows, strict=True) if r['viewer'] for case in cases]
    out = dict(sampled=summary([case for _, cases in sampled for case in cases]), viewer=summary(viewer),
               byBuild={p['id']: summary([cases[i] for _, cases in sampled], False)
                        for i, p in enumerate(builds)},
               byClip={k: summary([case for r, cases in sampled if r['clip'] == k for case in cases])
                       for k in sorted({r['clip'] for r, _ in sampled})})
    for name in ('sampled', 'viewer'):
        if out[name]['n'] != wrist[name]['n']:
            raise ValueError('Changed schedule')
        for mode in MODES:
            for key in ('gear', 'harness'):
                old = wrist[name][key][mode]
                expected = old if mode == 'original' else old['total']
                if out[name][mode]['original'][key]['total'] != expected:
                    raise ValueError((mode, name, key, 'Changed reference'))
    base = out['sampled']['original']
    legs = json.loads((PROJECT/'leg-drop.json').read_bytes())['sampled']['quarterMatched']
    chest = json.loads((PROJECT/'chest-shapes.json').read_bytes())['sampled']['dip']
    for key in ('harness', 'gear'):
        if base['legs'][key] != legs[key] or base['chest'][key]['total'] != chest[key]['total']:
            raise ValueError((key, 'Changed isolated modification'))
    out['rechecks'] = recheck(sampled, builds)
    out['survey'] = survey()
    return out


if __name__ == '__main__':
    (PROJECT/'combined.json').write_text(json.dumps(report(), indent=2, allow_nan=False)+'\n',
                                         encoding='utf-8', newline='\n')
