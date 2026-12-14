"""Recover prior adverse left turns and replay only the standing switch group. No individual output."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import thigh_choice as study, hand_replay as hand

ROOT, JS = study.ROOT, Path(__file__).with_suffix('.js')
GRIDS, MODES = ('28','56'), ('original','midpoint')


def hashes():
    names = ('scripts/turn_check.py','scripts/turn_check.js','scripts/leg_drop.js','scripts/hand_replay.py',
             'scripts/rig_replay.py','scripts/rig_poses.py','scripts/body_lateral.py','desk/hand.js',
             'work/body-lateral-v1/protocol.json','project/leg-drop.json','project/thigh-choice.json')
    return {**study.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def call(payload,script=JS):
    task = subprocess.run(['node',str(script)],input=json.dumps(payload,allow_nan=False),text=True,
                          capture_output=True,timeout=300)
    if task.returncode:
        raise ValueError(task.stderr[:500])
    return json.loads(task.stdout)


def batches(tasks,method,frames=None,size=12,script=JS):
    def work(group):
        results = call(dict(method=method,tasks=group,frames=frames),script)
        if len(results)!=len(group):
            raise ValueError('Incomplete results')
        return results
    with ThreadPoolExecutor(max_workers=5) as pool:
        groups = pool.map(work,[tasks[i:i+size] for i in range(0,len(tasks),size)])
        return [r for group in groups for r in group]


def selected():
    rig = study.rig
    rows = rig.survey()
    if rig.report(rows)!=json.loads((ROOT/'project/rig-profiles.json').read_bytes()):
        raise ValueError('Survey changed')
    tasks = [{k:r[k] for k in rig.MM} for r in rows]
    scores = batches(tasks,'select',size=225)
    old = json.loads((ROOT/'project/thigh-choice.json').read_bytes())['selection']['baseline']
    if (sum(v['change'] for v in scores)!=old['switches'] or
        sum(v['lower']['bands'] for v in scores)!=old['bands'] or
        sum(v['lower']['thighs'] for v in scores)!=old['thighs']):
        raise ValueError('Changed standing selection')
    return [p for p,v in zip(tasks,scores,strict=True) if v['change']]


def recover():
    frames = [r for r in hand.inputs() if r.get('scheduled') and r['group']=='left-turn']
    rows = call(dict(method='recover',frames=frames))
    expected = json.loads((ROOT/'project/leg-drop.json').read_bytes())['newHipChecks']
    checks = [dict(build=r['build'],checks=r['checks'],group='left-turn') for r in rows]
    if checks!=[r for r in expected if r['group']=='left-turn']:
        raise ValueError('Changed archived controls')
    if not checks or not all(r['checks'][m][n]['halfMatched']['hits']==['R hip / R thigh'] and
                             not r['checks'][m][n]['quarterMatched']['hits']
                             for r in rows for m in MODES for n in (*GRIDS,'84')):
        raise ValueError('Expected hip contact absent')
    return frames, sorted({r['index'] for r in rows}), rows


def summary(results,n,mode,times):
    pairs = [row[n][mode][i] for row in results for i in range(times)]
    score = study.summary(pairs)
    score['newHip'] = sum(any(k.startswith(('L hip /','R hip /')) for k in set(b['pairs'])-set(a['pairs']))
                          for a,b in pairs)
    score['newPairAlreadyFlagged'] = sum(a['harness'] and bool(set(b['pairs'])-set(a['pairs'])) for a,b in pairs)
    score['newPairBuilds'] = sum(any(set(b['pairs'])-set(a['pairs']) for a,b in row[n][mode]) for row in results)
    return score


def report():
    before = hashes()
    frames,indices,cases = recover()
    affected = selected()
    payload = [frames[i] for i in indices]
    profiles = {p['id']:p for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']}
    controls = [profiles[p['build']] for p in cases]
    if len(indices)!=1:
        raise ValueError('Report separate historical times')
    out = dict(sources=before,scheduled=len(frames),historicalCases=len(cases),times=len(indices),
               builds=len(affected),clips=sorted({r['clip'] for r in payload}))
    for key,tasks in [('controls',controls),('switched',affected)]:
        results = batches(tasks,'compare',payload)
        out[key] = {n:{m:summary(results,n,m,len(payload)) for m in MODES} for n in GRIDS}
    if before!=hashes():
        raise ValueError('Sources changed')
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(json.dumps(result,indent=2,allow_nan=False),file=dest)
