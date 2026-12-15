"""Compare both recorded turn directions on the same drawings and fixed gear layout."""
import argparse
from collections import Counter,defaultdict
from hashlib import sha256
import json
from math import atan2,degrees
from pathlib import Path

from scripts import nine_turn_pair_cases as cases

ROOT,read,require = cases.ROOT,cases.read,cases.require
OUTPUT = 'project/nine-turn-pair.json'
GROUPS = dict(control=range(27),old=range(27),right=range(27,51),all=range(51))
SAMPLES = dict(original=set(range(64)),next=set(range(64,128)),pooled=set(range(128)))


def sources():
    path = 'scripts/nine_turn_pair.py'
    return {**cases.sources(),path:sha256((ROOT/path).read_bytes()).hexdigest()}


def select(entry,refineLeft=True):
    labels = set(entry['labels'])
    for side in ('L','R'):
        probes = entry[side]
        require(len(probes)==2 and all(isinstance(v,bool) for v in probes),'Missing thigh probes')
        if (side=='R' or refineLeft) and any(probes):
            labels.add(f'{side} hip / {side} thigh')
    return labels


def load(folder):
    require(json.loads((folder/'identity.json').read_bytes())==cases.sources(),'Changed solver')
    rows,digest = [],sha256()
    for start in range(0,128,4):
        blob = (folder/f'{start}.json').read_bytes()
        group = json.loads(blob)
        require(len(group)==4,'Incomplete batch')
        rows.extend(group)
        digest.update(blob)
    for r in rows:
        require(r['plane']>0 and r['minCos']>0 and r['maxAreaChange']>=0 and r['maxEdge']>=0,
                'Invalid curve comparison')
        require(all(len(r[g])==51 and all(len(v)==3 for v in r[g]) for g in ('28','56')),
                'Missing samples or variants')
    return rows,digest.hexdigest()


def events(rows):
    result = {}
    for group,poses in GROUPS.items():
        for k,variant in enumerate(cases.VARIANTS):
            gear,harness = set(),set()
            for i,row in enumerate(rows):
                for grid in ('28','56'):
                    for j in poses:
                        entry = row[grid][j][k]
                        gear.update((i,j,label) for label in entry['hits'])
                        harness.update((i,j,label) for label in select(entry,group!='control'))
            result[group,variant] = gear,harness
    return result


def ids(hits):
    return {i for i,j,label in hits}


def masks(folder):
    rows,digest = load(folder)
    archive = read(OUTPUT)
    require(archive['rawHash']==digest and archive['sources']==sources(),'Unmatched turn comparison')
    sample = cases.prior.sample()
    for r,entry in zip(sample,rows,strict=True):
        r['planeMm'] = entry['plane']
    return sample,{k:(ids(g),ids(h)) for k,(g,h) in events(rows).items()}


def count(sample,group,variant,all_events):
    index = SAMPLES[sample]
    def subset(arg):
        return tuple({e for e in hits if e[0] in index} for hits in all_events[group,arg])
    gear,harness = subset(variant)
    old_g,old_h = subset('baseline')
    clear = index-ids(gear)-ids(harness)
    before = index-ids(old_g)-ids(old_h)
    return dict(group=group,variant=variant,sample=sample,gear=len(ids(gear)),harness=len(ids(harness)),
                geometryClear=len(clear),before=len(before),gained=len(clear-before),lost=len(before-clear),
                gearEvents=len(gear),harnessEvents=len(harness),
                newGear=len(gear-old_g),lostGear=len(old_g-gear),
                newHarness=len(harness-old_h),lostHarness=len(old_h-harness))


def details(hits):
    named = defaultdict(set)
    for i,j,label in hits:
        named[label].add(i)
    return {name:len(v) for name,v in sorted(named.items())}


def extra_change(group,events):
    # Equal totals can hide changes in the affected drawings or pairs.
    old_g,old_h = events[group,'right']
    new_g,new_h = events[group,'paired']
    old,new = ids(old_g)|ids(old_h),ids(new_g)|ids(new_h)
    return dict(gained=len(old-new),lost=len(new-old),addedGear=details(new_g-old_g),
                removedGear=details(old_g-new_g),addedHarness=details(new_h-old_h),
                removedHarness=details(old_h-new_h))


def pose_ranges(records):
    """Describe projections of avatar vectors, not human joint angles."""
    def span(values):
        return [min(values),max(values)]
    poses = [r['pose'] for r in records]
    def leg(side):
        return span([degrees(atan2(v[2],-v[1])) for v in (p[side]['upperLeg'] for p in poses)])
    yaw = span([degrees(atan2(p['torsoRight'][2],p['torsoRight'][0])) for p in poses])
    return dict(torsoRightXZ=yaw,leftLegYZ=leg('left'),rightLegYZ=leg('right'))


def check(raw,all_events,rows):
    # Check named events on both meshes, before adding 112/224 thigh tests.
    old = read(cases.joint.miss.OUTPUT)
    for start,name in [(0,'original'),(64,'next')]:
        for g in ('28','56'):
            current = {(i,j,k) for i,r in enumerate(raw[start:start+64])
                       for j,v in enumerate(r[g][:27]) for k in v[0]['labels']}
            require(cases.joint.miss.summarize(current,64)==old[name][g],'Lost original harness controls')
    for r in read(cases.joint.OUTPUT)['rows']:
        if r['variant']=='baseline':
            continue
        variant = {'refined':'baseline','bow':'right'}[r['variant']]
        now, = [v for v in rows if (v['sample'],v['group'],v['variant'])==(r['group'],'control',variant)]
        require(all(now[k]==r[k] for k in ('harness','gear','geometryClear')),'Lost old panel scope')
    for variant in cases.VARIANTS:
        for a,b,c in zip(all_events['old',variant],all_events['right',variant],
                         all_events['all',variant],strict=True):
            require(a|b==c and not a&b,'Mismatched turn coverage')


def report(folder):
    pin = sources()
    raw,digest = load(folder)
    all_events = events(raw)
    rows = [count(s,g,v,all_events) for s in SAMPLES for g in GROUPS for v in cases.VARIANTS]
    check(raw,all_events,rows)
    pairs = {g:{v:dict(gear=details(all_events[g,v][0]),harness=details(all_events[g,v][1]))
                for v in cases.VARIANTS} for g in GROUPS}
    left,right = cases.scheduled()
    counts = {k:dict(Counter(r['clip'] for r in records)) for k,records in [('left',left),('right',right)]}
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,rawHash=digest,drawings=128,poses=51,leftCount=len(left),rightCount=len(right),
                recordings=counts,rows=rows,pairs=pairs,
                pairedVsRight={g:extra_change(g,all_events) for g in GROUPS},
                projectionDeg=dict(left=pose_ranges(left),right=pose_ranges(right)),
                minCos=min(v['minCos'] for v in raw),maxEdge=max(v['maxEdge'] for v in raw),
                maxAreaChange=max(v['maxAreaChange'] for v in raw),
                scope='Pair by drawing, not by angle. Standing, right step and 25 recorded left turns '
                      'make up the old set. Control keeps its prior right-only thigh refinement. '
                      'The right set adds 24 actual right-turn samples. Fixed LBD +10. '
                      '28 and 56 primary meshes with 112 and 224 same-side hip to thigh probes.',
                physicalFit=None,loadedMotion=None,materialResponse=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
