"""A standing choice across representative poses and left turns. Export aggregates only."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from scripts import step_run

ROOT, control = step_run.ROOT, step_run.control
OPTIONS = ('small','full')


def hashes():
    return {**step_run.hashes(), 'scripts/step_replay.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def compare(items, name):
    pairs = [(row['current'],row[name]) for row in items]
    report = control.study.summary(pairs)
    report['unresolved'] = sum(a['harness'] and b['harness'] for a,b in pairs)
    report['newPairOnFlagged'] = sum(a['harness'] and bool(set(b['pairs'])-set(a['pairs'])) for a,b in pairs)
    return report


def summarize(items):
    if not items:
        return {'n':0}
    out = dict(n=len(items))
    for name in OPTIONS:
        out[name] = compare(items,name)
    out['onlySmall'] = sum(r['small']['harness'] and not r['full']['harness'] for r in items)
    out['onlyFull'] = sum(r['full']['harness'] and not r['small']['harness'] for r in items)
    return out


def partition(rows,n,indices):
    items = [r[n][j] for r in rows for j in indices]
    return {name:summarize([v for v in items if v['cross']==flag])
            for name,flag in [('apart',False),('overlap',True)]}


def across(rows,indices):
    out = {}
    for key in OPTIONS:
        counts = Counter(differentOverlap=0)
        for row in rows:
            for i in indices:
                a,b = (row[n][i] for n in control.GRIDS)
                if a['cross']!=b['cross']:
                    counts['differentOverlap'] += 1
                if a['cross'] or b['cross']:
                    continue
                counts['bothApart'] += 1
                for name in ('harness','gear'):
                    counts[name+'ClearedBoth'] += int(all(v['current'][name] and not v[key][name] for v in (a,b)))
                    counts[name+'AddedEither'] += int(any(v[key][name] and not v['current'][name] for v in (a,b)))
                counts['newPairEither'] += int(any(set(v[key]['pairs'])-set(v['current']['pairs']) for v in (a,b)))
                counts['newIssueEither'] += int(any(set(v[key]['issues'])-set(v['current']['issues']) for v in (a,b)))
        out[key] = dict(counts)
    return out


def summarize_all(data):
    before,rows,j = data
    if before!=step_run.hashes():
        raise ValueError('Stale control')
    poses = json.loads((ROOT/'project/rig-poses.json').read_bytes())['poses']
    old = json.loads((ROOT/'project/thigh-choice.json').read_bytes())
    turn = json.loads((ROOT/'project/turn-check.json').read_bytes())
    steps = json.loads((ROOT/'project/turn-steps.json').read_bytes())
    if len(poses)!=16 or turn['scheduled']!=25 or len(rows)!=turn['builds'] or not 17<=j<42:
        raise ValueError('Unexpected sample')
    used = dict(sorted(Counter(str(r['pick']) for r in rows).items()))
    if used!=steps['five']['used']:
        raise ValueError('Changed choices')
    groups = dict(standing=[0],representative=range(1,17),leftTurns=range(17,42))
    result = dict(sources=hashes(),builds=len(rows),used=used)
    step = 1+next(i for i,q in enumerate(poses) if q['id']=='right-step')
    for n in control.GRIDS:
        for i,name in enumerate(['stand']+[p['id'] for p in poses]):
            pair = compare([r[n][i] for r in rows],'full')
            if any(pair[k]!=v for k,v in old[n]['byPose'][name].items()):
                raise ValueError('Changed representative replay '+n+' '+name)
        for key,ref in [('full','end'),('small','five')]:
            got = compare([r[n][j] for r in rows],key)
            if got['pairs']['gained']!=steps[ref][n]['gained']:
                raise ValueError('Changed turn result')
            if key=='full' and got['harness']!=turn['switched'][n]['original']['harness']:
                raise ValueError('Changed whole model')
        section = result[n] = {name:partition(rows,n,ids) for name,ids in groups.items()}
        orig = old[n]['survey']['either']
        for key in OPTIONS:
            changes = [(any(r[n][i]['current']['harness'] for i in (0,step)),
                        any(r[n][i][key]['harness'] for i in (0,step))) for r in rows]
            gained,lost = changes.count((False,True)),changes.count((True,False))
            section[key+'Survey'] = dict(before=orig['before'],after=orig['before']+gained-lost,added=gained,cleared=lost)
        if section['fullSurvey']!=orig:
            raise ValueError('Changed two-pose survey')
    result['agreement'] = {name:across(rows,ids) for name,ids in groups.items()}
    return result


def report():
    before = hashes()
    out = summarize_all(step_run.compute())
    if out['sources']!=before:
        raise ValueError('Changed sources')
    return out


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
