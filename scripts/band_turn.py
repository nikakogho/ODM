"""Compare frozen thigh-band positions on paired drawings. Save aggregate counts only."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import chest_turn as prior

ROOT, read, require, pilot = prior.ROOT, prior.read, prior.require, prior.pilot
OUTPUT = 'project/band-turn.json'
JS = 'scripts/band_turn.js'
METHODS = ('rule','lower')
TARGET = 'R thigh band / Pelvis'


def sources():
    require(prior.sources()==read(prior.OUTPUT)['sources'],'Changed chest comparison')
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in (JS,'scripts/band_turn.py',prior.OUTPUT)}


def evaluate(tasks,turns):
    def part(group):
        payload = json.dumps(dict(tasks=group,turns=turns),allow_nan=False)
        result = json.loads(subprocess.check_output(['node',JS],input=payload,cwd=ROOT,text=True,timeout=420))
        require(len(result)==len(group),'Incomplete drawings')
        return result
    with ThreadPoolExecutor(max_workers=8) as pool:
        groups = pool.map(part,[tasks[i:i+4] for i in range(0,len(tasks),4)],timeout=540)
        return [r for group in groups for r in group]


def changes(paired):
    return dict(rule=sum(bool(a) for a,b in paired),lower=sum(bool(b) for a,b in paired),
                removed=sum(bool(a) and not b for a,b in paired),
                added=sum(bool(b) and not a for a,b in paired))


def counts(paired):
    names = sorted({key for pair in paired for hits in pair for key in hits})
    return dict(any=changes(paired),byName={key:changes([(key in a,key in b) for a,b in paired])
                                          for key in names},
                newPair=sum(bool(b-a) for a,b in paired),lostPair=sum(bool(a-b) for a,b in paired))


def section(data,indices,old=None):
    groups = dict(apart=[],overlap=[],disagree=[],all=[])
    for d,row in enumerate(data):
        for i in indices:
            a,b = row['28'][i],row['56'][i]
            k = 'disagree' if a['thighs']!=b['thighs'] else ('overlap' if a['thighs'] else 'apart')
            groups[k].append((d,a,b))
            groups['all'].append((d,a,b))
    out = {}
    for k,rows in groups.items():
        result = out[k] = dict(n=len(rows))
        for j,g in enumerate(prior.GRIDS,1):
            grid = [r[j] for r in rows]
            result[g] = counts([(set(r['rule']['hits']),set(r['lower']['hits'])) for r in grid])
            for method in METHODS:
                flags = {f:sum(r[method]['flags'][f] for r in grid) for f in prior.FIELDS}
                result[g][method] = flags
                if old and method=='rule':
                    require(len(grid)==old[k][g]['n'] and flags==old[k][g]['direct'],'Changed control')
        if old:
            common = Counter(name for _,a,b in rows for name in set(a['rule']['pairs']) & set(b['rule']['pairs']))
            require(common==old[k]['commonPairs'],'Changed control pair')
        result['common'] = counts([tuple(set(a[m]['hits']) & set(b[m]['hits']) for m in METHODS)
                                   for _,a,b in rows])
        for label,op in [('both',all),('either',any)]:
            flags = [(d,*(op(r[m]['flags']['any'] for r in (a,b)) for m in METHODS)) for d,a,b in rows]
            result[label] = changes([(a,b) for d,a,b in flags])
            sets = [{r[0] for r in flags if r[j]} for j in (1,2)]
            result[label]['drawings'] = changes([(d in sets[0],d in sets[1]) for d in range(len(data))])
    return out


def exceptions(data):
    cases = [case for row in data for case in row['exceptions']]
    return {g:dict(n=len(cases),overlap=sum(x[g]['thighs'] for x in cases),
                   **counts([(set(x[g]['rule']),set(x[g]['lower'])) for x in cases]))
            for g in ('28','56','84','112')}


def report():
    pin = sources()
    old = read(prior.OUTPUT)
    turns = [f['pose'] for f in prior.turn_check.hand.inputs() if f.get('scheduled') and f['group']=='left-turn']
    rows = pilot.survey.survey()
    tasks = [{k:rows[i][k] for k in pilot.survey.rig.MM} for i in pilot.indices(len(rows))]
    require(len(tasks)==64 and len(turns)==25,'Changed sample')
    data = evaluate(tasks,turns)
    require(all(len(r[g])==27 for r in data for g in prior.GRIDS),'Incomplete sequence')
    same = sum(r['change'] for r in data)
    require(same==old['changedLower']==2,'Changed selection')
    result = dict(sources=pin,drawings=len(data),alreadyLower=same,standing=section(data,[0]),
                  step=section(data,[1],old['step']),turn=section(data,range(2,27),old['turn']),
                  sequence=section(data,range(27)),recheck=exceptions(data),loadedMotion=None,fitVerified=None)
    apart = result['turn']['apart']
    require(apart['common']['byName'][TARGET]['rule']==45 and apart['both']['rule']==90 and
            apart['both']['drawings']['rule']==49,'Missing prior failures')
    require(pin==sources(),'Inputs changed')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    text = json.dumps(report(),separators=(',',':'),allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
