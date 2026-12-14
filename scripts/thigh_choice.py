"""Compare a standing choice on all survey builds, replaying only changed builds."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import current_survey as survey

ROOT, JS = survey.ROOT, Path(__file__).with_suffix('.js')
rig = survey.coverage.rig
CONDITIONS = {'baseline':('standing','1.2'),'round':('standing','1'),'narrow':('standing','1.3'),
              'closer':('closer','1.2'),'wider':('wider','1.2'),'fine':('standing','1.2')}


def hashes():
    names = ('scripts/thigh_choice.js','scripts/thigh_choice.py','desk/thigh-choice.js','desk/leg-audit.js',
             'scripts/waist_rims.js','scripts/panel_spacing.js','scripts/rig_adjust.js','scripts/panel_motion.js',
             'project/thigh-shape.json','project/current-survey.json','project/rig-poses.json')
    return {**survey.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def batch(job):
    n, profiles = job
    data = dict(n=n,profiles=[{k:r[k] for k in rig.MM} for r in profiles])
    task = subprocess.run(['node',str(JS)],input=json.dumps(data,allow_nan=False),text=True,
                          capture_output=True,timeout=270)
    if task.returncode:
        raise ValueError(task.stderr[:450])
    result = json.loads(task.stdout)
    if len(result)!=len(profiles):
        raise ValueError('Incomplete run')
    return result


def execute(records,n=None):
    size = 8 if n else 160
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = [(n,records[i:i+size]) for i in range(0,len(records),size)]
        return [r for group in pool.map(batch,jobs) for r in group]


def selections(rows):
    ref = json.loads((ROOT/'project/thigh-shape.json').read_bytes())['all']
    out = {}
    for k,(pose,ratio) in CONDITIONS.items():
        cases = [r[k] for r in rows]
        lower = [r['lower'] for r in cases]
        old = ref[pose][ratio]
        tally = dict(bands=sum(r['bands'] for r in lower),thighs=sum(r['thighs'] for r in lower),
                     bandsOnly=sum(r['bands'] and not r['thighs'] for r in lower))
        if any(tally[name]!=old[name] for name in tally):
            raise ValueError('Changed standing results '+k)
        out[k] = dict(**tally,switches=sum(r['change'] for r in cases),
                      sameSwitch=sum(r['baseline']['change'] and r[k]['change'] for r in rows),
                      frozenBands=sum(r[k]['lowest' if r['baseline']['change'] else 'lower']['bands'] for r in rows))
    return out


def summary(pairs):
    result = dict(n=len(pairs))
    for name in ('harness','gear'):
        result[name] = dict(before=sum(a[name] for a,_ in pairs),after=sum(b[name] for _,b in pairs),
                            added=sum(b[name] and not a[name] for a,b in pairs),
                            cleared=sum(a[name] and not b[name] for a,b in pairs))
    for name in ('issues','pairs'):
        missing = [set(a[name])-set(b[name]) for a,b in pairs]
        gained = [set(b[name])-set(a[name]) for a,b in pairs]
        names = lambda items:dict(sorted(Counter(k for row in items for k in row).items()))
        result[name] = dict(added=sum(map(bool,gained)),cleared=sum(map(bool,missing)),
                            gained=names(gained),lost=names(missing))
    result['hipGrowth'] = {key:round(max(pair[i]['growth'] for pair in pairs),6)
                           for i,key in enumerate(('before','after'))}
    return result


def analyse(rows,n):
    ids = list(rows[0]['lower'])
    if len(ids)!=17 or ids[0]!='stand':
        raise ValueError('Changed poses')
    pairs = {k:[(r['lower'][k],r['lowest'][k]) for r in rows] for k in ids}
    if not all('opposite' in a['issues'] and 'opposite' not in b['issues'] for a,b in pairs['stand']):
        raise ValueError('Changed standing choice')
    by_pose = {k:summary(p) for k,p in pairs.items()}
    all_moving = summary([row for k in ids[1:] for row in pairs[k]])
    old = json.loads((ROOT/'project/current-survey.json').read_bytes())[str(n)]
    survey_counts = {}
    for name,keys in [('standing',['stand']),('rightStep',['right-step']),('either',['stand','right-step'])]:
        base = old[name]['current']['harness']
        changed = [(any(r['lower'][k]['harness'] for k in keys),any(r['lowest'][k]['harness'] for k in keys))
                   for r in rows]
        gained,lost = changed.count((False,True)),changed.count((True,False))
        survey_counts[name] = dict(before=base,after=base+gained-lost,added=gained,cleared=lost)
    return dict(survey=survey_counts,byPose=by_pose,moving=all_moving)


def report():
    before = hashes()
    records = rig.survey()
    if rig.report(records)!=json.loads((ROOT/'project/rig-profiles.json').read_bytes()):
        raise ValueError('Changed survey')
    picks = execute(records)
    selection = selections(picks)
    changed = [r for r,p in zip(records,picks,strict=True) if p['baseline']['change']]
    result = dict(sources=before,n=len(records),selection=selection)
    for n in (28,56):
        result[str(n)] = analyse(execute(changed,n),n)
    if before!=hashes():
        raise ValueError('Changed sources')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(json.dumps(result,indent=2,allow_nan=False),file=dest)
