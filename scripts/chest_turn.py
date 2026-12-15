"""Screen the same full-body drawings in a right step and scheduled left turns."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import chest_entry as entry, turn_check

ROOT, read, require, pilot = entry.ROOT, entry.read, entry.require, entry.pilot
OUTPUT = 'project/chest-turn.json'
JS = 'scripts/chest_turn.js'
GRIDS = ('28','56')
METHODS = ('overlap','direct')
FIELDS = ('chest','beyond','belt','body','hipBody','thighBody','fold','panels',
          'thighBands','hipBelt','other','any')


def sources():
    require(entry.sources()==read(entry.OUTPUT)['sources'],'Changed entry comparison')
    files = [JS,'scripts/chest_turn.py',entry.OUTPUT,'project/rim-sample.json','project/leg-drop.json',
             'scripts/thigh_choice.js','desk/thigh-choice.js','desk/leg-audit.js','desk/rig-panels.js',
             'scripts/turn_check.py','scripts/turn_check.js','scripts/hand_replay.py','scripts/rig_replay.py',
             'scripts/rig_poses.py','project/rig-poses.json','scripts/rig_audit.js','scripts/belt_map.js']
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files}


def evaluate(tasks,turns=None):
    def part(group):
        payload = json.dumps(dict(tasks=group,turns=turns),allow_nan=False)
        result = json.loads(subprocess.check_output(['node',JS],input=payload,cwd=ROOT,text=True,timeout=480))
        require(len(result)==len(group),'Missing drawing')
        return result
    with ThreadPoolExecutor(max_workers=8) as pool:
        size = 4 if turns else 170
        chunks = pool.map(part,[tasks[i:i+size] for i in range(0,len(tasks),size)],timeout=600)
        return [r for batch in chunks for r in batch]


def controls(data):
    old = read('project/rim-sample.json')['step']
    require(len(data)==old['n']==5428,'Survey control size changed')
    for key,prior in [('overlap','remesh'),('direct','direct')]:
        rows = [x[key] for x in data if x[key]]
        archived = old[prior]['hits']
        require(len(rows)==archived['n'] and Counter(v for r in rows for v in r)==archived['byName'],
                'Lost step failures')
    original, = (r for r in data if r['overlap'])
    require(all(original[k]==old[p]['priorException']['hits'] for k,p in zip(METHODS,['remesh','direct'])),
            'Changed exception pairing')
    return dict(drawings=len(data),overlap=sum(bool(r['overlap']) for r in data),
                direct=sum(bool(r['direct']) for r in data),
                newDirect=sum(bool(r['direct']) and not r['overlap'] for r in data))


def counts(rows):
    def flags(k):
        return {field:sum(r[k][field] for r in rows) for field in FIELDS}
    def changes(key):
        old,new = METHODS
        return dict(added=sum(r[new][key] and not r[old][key] for r in rows),
                    removed=sum(r[old][key] and not r[new][key] for r in rows))
    return dict(n=len(rows),overlap=flags('overlap'),direct=flags('direct'),
                changed={key:changes(key) for key in FIELDS},
                newPair=sum(r['newPair'] for r in rows),lostPair=sum(r['lostPair'] for r in rows))


def section(data,indices):
    paired = [(r['28'][i],r['56'][i]) for r in data for i in indices]
    groups = dict(apart=[],overlap=[],disagree=[])
    for a,b in paired:
        group = 'disagree' if a['thighs']!=b['thighs'] else ('overlap' if a['thighs'] else 'apart')
        groups[group].append((a,b))

    def summarize(pairs):
        out = {g:counts([pair[j] for pair in pairs]) for j,g in enumerate(GRIDS)}
        def added(row,key):
            return row['direct'][key] and not row['overlap'][key]
        out['addedBoth'] = {k:sum(added(a,k) and added(b,k) for a,b in pairs) for k in FIELDS}
        out['newBodyEither'] = sum(a['newPair'] or b['newPair'] for a,b in pairs)
        common = [set(a['bodyPairs']) & set(b['bodyPairs']) for a,b in pairs]
        out['sameBodyPair'] = sum(map(bool,common))
        out['commonPairs'] = dict(sorted(Counter(key for group in common for key in group).items()))
        out['otherBoth'] = sum(a['direct']['other'] and b['direct']['other'] for a,b in pairs)
        out['otherEither'] = sum(a['direct']['other'] or b['direct']['other'] for a,b in pairs)
        out['clearedBoth'] = sum(all(x['overlap']['any'] and not x['direct']['any'] for x in pair)
                                 for pair in pairs)
        return out
    affected = 0
    for r in data:
        if any(not r['28'][i]['thighs'] and not r['56'][i]['thighs'] and
               r['28'][i]['direct']['other'] and r['56'][i]['direct']['other'] for i in indices):
            affected += 1
    return dict(affectedApart=affected,all=summarize(paired),**{k:summarize(v) for k,v in groups.items()})


def report():
    pin = sources()
    with ThreadPoolExecutor(max_workers=2) as pool:
        recovery = pool.submit(turn_check.recover)
        population = pilot.survey.survey()
        all_tasks = [{k:r[k] for k in pilot.survey.rig.MM} for r in population]
        check = controls(evaluate(all_tasks))
        frames,indices,history = recovery.result(timeout=600)
    require(len(frames)==25 and indices==[24] and len(history)==4,'Changed historical turn')
    turns = [f['pose'] for f in frames]
    tasks = [all_tasks[i] for i in pilot.indices(len(all_tasks))]
    data = evaluate(tasks,turns)
    require(len(data)==64 and all(len(r[g])==26 for r in data for g in GRIDS),'Incomplete poses')
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,controls=check,recoveredHipCases=len(history),drawings=len(data),
                turnSamples=len(turns),changedLower=sum(r['change'] for r in data),
                step=section(data,[0]),turn=section(data,range(1,26)),
                fitVerified=None,loadedMovement=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    text = json.dumps(report(),separators=(',',':'),allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
