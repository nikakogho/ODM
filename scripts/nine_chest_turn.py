"""Keep unaffected gear, harness and standing failures in a paired turn comparison."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_chest_turn_cases as cases

pair,read,ROOT,require = cases.pair,cases.read,cases.ROOT,cases.require
OUTPUT = 'project/nine-chest-turn.json'
GROUPS = ('old','right','all')


def sources():
    name = 'scripts/nine_chest_turn.py'
    return {**cases.sources(),name:sha256((ROOT/name).read_bytes()).hexdigest()}


def load(folder,raw):
    require(json.loads((folder/'identity.json').read_bytes())==cases.sources(),'Changed worker')
    ids = sorted(int(p.stem) for p in folder.glob('[0-9]*.json'))
    require(set(cases.pilots(raw))<=set(ids)<=set(range(128)), 'Missing pilot')
    digest = sha256()
    saved = {}
    valid = True
    for i in ids:
        blob = (folder/f'{i}.json').read_bytes()
        digest.update(str(i).encode()+b' '+blob)
        saved[i] = row = json.loads(blob)
        valid &= cases.verify(row,raw[i])
        require(row['joins']<1e-8 and row['minCos']>0,'Changed join or triangle orientation')
    return saved,digest.hexdigest(),valid


def event_sets(saved,index):
    harness,gear = set(),set()
    for i,r in saved.items():
        for g in ('28','56'):
            for j,v in enumerate(r[g]):
                harness.update((i,j,k) for k in v[index]['labels'])
                gear.update((i,j,k) for k in v[index]['gear'])
    return harness,gear


def compare(sample,raw,old,new):
    original = pair.events(raw)
    table = cases.arm.joint.earlier.intervals(sample)['both','base']
    standing = {i for i,v in enumerate(table) if v==60}
    rows = []
    for group in GROUPS:
        gear,harness = original[group,'right']
        def inside(hits):
            return {e for e in hits if e[1] in pair.GROUPS[group]}
        require(inside(old[0])=={e for e in harness if 'Chest' in e[2]} and not gear and not old[1],
                'Lost previous arm controls')
        updated = dict(before=(gear,harness),after=(gear|inside(new[1]),
                       (harness-inside(old[0]))|inside(new[0])))
        for name,ids in pair.SAMPLES.items():
            baseline = (ids-pair.ids(gear)-pair.ids(harness))&standing
            for variant,(g,h) in updated.items():
                clear = ids-pair.ids(g)-pair.ids(h)
                passed = clear&standing
                rows.append(dict(group=group,variant=variant,sample=name,gear=len(pair.ids(g)&ids),
                                 harness=len(pair.ids(h)&ids),geometryClear=len(clear),allClear=len(passed),
                                 gained=len(passed-baseline),lost=len(baseline-passed)))
            if name=='pooled':
                require(len(baseline)==read(cases.arm.OUTPUT)[group]['before'],'Changed joint result')
    return rows


def report(prior,folder):
    pin = sources()
    raw,digest = pair.load(prior)
    require(digest==read(pair.OUTPUT)['rawHash'],'Changed baseline')
    saved,identity,valid = load(folder,raw)
    old,new = [event_sets(saved,k) for k in (0,1)]
    complete = valid and len(saved)==128
    stop = None if complete else 'new conflict' if not valid else 'no pilot gain'
    rows = None
    if complete:
        sample = pair.cases.prior.sample()
        for x,v in zip(sample,raw,strict=True):
            x['planeMm'] = v['plane']
        rows = compare(sample,raw,old,new)
    def details(before,after):
        return dict(before=len(before),after=len(after),added=len(after-before),removed=len(before-after),
                    priorLabels=pair.details(before),newLabels=pair.details(after))
    def arms(group,grid):
        result = []
        for k in (0,1):
            result.append({(i,j,t) for i,v in saved.items() for j in pair.GROUPS[group]
                           for t in v[grid][j][k]['labels']})
        return details(*result)
    require(pin==sources(),'Changed sources')
    return dict(sources=pin,rawHash=identity,complete=complete,stop=stop,drawings=128,
                tested=len(saved),pilot=len(cases.pilots(raw)),poses=51,shift=cases.SHIFT,
                joins=max(v['joins'] for v in saved.values()),minCos=min(v['minCos'] for v in saved.values()),
                maxEdge=max(v['maxEdge'] for v in saved.values()),
                maxAreaChange=max(v['maxAreaChange'] for v in saved.values()),
                harness=details(old[0],new[0]),gear=details(old[1],new[1]),
                byMesh={group:{g:arms(group,g) for g in ('28','56')} for group in GROUPS},
                rows=rows,physicalFit=None,materialResponse=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prior',type=Path,required=True)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report(args.prior,args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
