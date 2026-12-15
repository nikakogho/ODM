"""Check two nine-box layouts with one shared standing setting per synthetic body."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import subprocess

from scripts import box_audit as audit

ROOT, require = audit.ROOT, audit.require
JS = 'scripts/nine_boxes.js'
OUTPUT = 'project/nine-boxes.json'
GRIDS = (28,56)
MODES = ('flat','stack')
SETTINGS = ('fixed','adjusted')


def read(name):
    return json.loads((ROOT/name).read_bytes())


def sources():
    require(audit.report()==read(audit.OUTPUT),'Changed inventory')
    files = [JS,'scripts/nine_boxes.py',audit.OUTPUT,'project/band-turn.json','project/rig-profiles.json',
             'project/rig-poses.json','project/belt-joint.json','scripts/divided_replay.js','scripts/belt_front.js',
             'scripts/chest_turn.js','scripts/thigh_choice.js','scripts/light_balance.py']
    files.extend('desk/'+k+'.js' for k in ('carried','divided-boxes','rig-model','rig-bands','rig-panels',
                 'belt-curve','chest-rim','waist-rims','thigh-choice','shoulder-shape','leg-audit'))
    return {**audit.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def batch(ids,control):
    def run(name):
        payload = json.dumps(dict(ids=[name],control=control))
        return json.loads(subprocess.check_output(['node',JS],cwd=ROOT,input=payload,text=True,timeout=150))
    with ThreadPoolExecutor(max_workers=6) as pool:
        groups = list(pool.map(run,ids,timeout=300))
    result = {k:groups[0][k] for k in ('layouts','fixed','collisions')}
    require(all(all(g[k]==v for k,v in result.items()) for g in groups),'Changed boxes or reference')
    result['runs'] = [r for g in groups for r in g['runs']]
    require([(x['profile'],x['mesh']) for x in result['runs']]==[(i,n) for i in ids for n in GRIDS],
            'Incomplete screen')
    return result


def describe(items,collisions,inventory):
    expected = inventory['boxes']
    require(Counter(v['key'] for v in items)=={k:b['quantity'] for k,b in expected.items()} and
            all(x['index']==i and sorted(x['mm'])==sorted(expected[x['key']]['mm']) for i,x in enumerate(items)),
            'Changed equipment size or count')
    def gap(a,b):
        return max(abs(x-y)-(u+v)/2 for x,y,u,v in zip(a['centre'],b['centre'],a['mm'],b['mm']))
    pairs = list(combinations(items,2))
    require(len(pairs)==36 and collisions==[[a['index'],b['index']] for a,b in pairs if gap(a,b)<-1e-7],
            'Different collision counts')
    def box(x,sign):
        a,b,c = x['centre']
        return (sign*a,b,c,*x['mm'])
    require(Counter(box(x,1) for x in items)==Counter(box(x,-1) for x in items),'Asymmetric geometry')
    def extent(j):
        ends = [x['centre'][j]+s*x['mm'][j]/2 for s in (-1,1) for x in items]
        return round(max(ends)-min(ends),5)
    gear = read('project/harness-room.json')['carriedKg']
    old = read('project/packed-layout.json')['rows'][0]['items']
    weights = {x['key']:x['kg'][0] for x in old if x['key'] in ('controller','other')}
    require(sum(weights.values())==gear['electronics'],'Different electronics')
    weights.update(drive=gear['drivePair']/2,power=gear['power'],limiter=gear['limiterPair']/2)
    offset = {}
    for k,c in inventory['cases'].items():
        weights['brake'] = c['brakePairKg']/2
        kg = sum(weights[x['key']] for x in items)
        require(abs(kg-c['boxedAllowanceKg'])<1e-7,'Different boxed mass')
        offset[k] = round(-sum(weights[x['key']]*x['centre'][2] for x in items)/kg,4)
    return dict(items=items,boxPairs=len(pairs),collisions=collisions,widthMm=extent(0),heightMm=extent(1),
                depthMm=extent(2),centreBehindPlaneMm=offset)


def hits(rows,key):
    return {(r['profile'],x['pose']):x['results'][key] for r in rows for x in r['rows']}


def section(runs,key):
    grids = [hits([r for r in runs if r['mesh']==n],key) for n in GRIDS]
    require(grids[0].keys()==grids[1].keys(),'Unpaired frames')
    flags = []
    result = {}
    for n,grid in zip(GRIDS,grids):
        flagged = {k for k,v in grid.items() if v['body'] or v['harness']}
        flags.append(flagged)
        row = result[str(n)] = dict(samples=len(grid),any=len(flagged),
            standing=sum(p=='stand' for i,p in flagged),profiles=sorted({i for i,p in flagged}))
        for kind in ('body','harness'):
            pairs = Counter(f'{idx} / {name}' for v in grid.values() for idx,name in v[kind])
            row[kind] = sum(bool(v[kind]) for v in grid.values())
            row[kind+'Pairs'] = dict(sorted(pairs.items()))
    either,both = flags[0]|flags[1],flags[0]&flags[1]
    result.update(both=len(both),either=len(either),affected=sorted({i for i,p in either}),
                  poses=dict(sorted(Counter(p for i,p in either).items())))
    return result,either


def report():
    pin = sources()
    profiles = read('project/rig-profiles.json')['profiles']
    ids = [p['id'] for p in profiles]
    poses = ['stand',*[p['id'] for p in read('project/rig-poses.json')['poses']]]
    require(len(set(ids))==len(ids)==13 and len(set(poses))==len(poses)==17,'Changed sample')
    control = batch(ids,True)
    require(control['runs']==read('project/light-balance.json')['geometry'],'Earlier shape failures changed')
    inventory = read(audit.OUTPUT)
    layouts = {k:describe(control['layouts'][k],control['collisions'][k],inventory) for k in MODES}
    check = batch(ids,False)
    require(all(check[k]==control[k] for k in ('layouts','collisions','fixed')),'Unpaired control')
    runs = check['runs']
    require(all([x['pose'] for x in r['rows']]==poses for r in runs),'Changed poses')
    planes = {r['profile']:r['plane'] for r in runs}
    require(all(r['plane']==planes[r['profile']] for r in runs) and planes['middle']==check['fixed'],
            'Changed setting across meshes')
    for k,d in layouts.items():
        before,after = [section(runs,k+'-'+s) for s in SETTINGS]
        d.update(fixed=before[0],adjusted=after[0],removed=len(before[1]-after[1]),added=len(after[1]-before[1]))
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,oldAffected=inventory['oldCrossingProfiles'],fixedMm=check['fixed'],
                planesMm=planes,profiles=len(ids),poses=len(poses),layouts=layouts,
                massCases=inventory['cases'],unboxedKg=inventory['unboxedKg'],loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    text = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
