"""Intersect both turn directions and the original standing tests on each drawing."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_turn_pair as pair, nine_hip_joint as earlier

read, ROOT, require = earlier.read, earlier.ROOT, earlier.require
OUTPUT = 'project/nine-turn-joint.json'
VARIANTS = ('baseline','right','paired')
GROUPS = ('control','old','right','all')


def sources():
    pins = {}
    for study in (pair,earlier):
        current = study.sources()
        require(current==read(study.OUTPUT)['sources'],'Changed supporting analysis')
        for k,v in current.items():
            require(pins.setdefault(k,v)==v,'Conflicting source '+k)
    for path in (pair.OUTPUT,earlier.OUTPUT,'scripts/nine_turn_joint.py'):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    return pins


def intersect(masks,tables,cohort,drawings):
    rows = []
    for group in GROUPS:
        reference = {}
        for variant in (VARIANTS[:2] if group=='control' else VARIANTS):
            gear,harness = masks[group,variant]
            require((gear|harness)<=set(range(128)),'Unexpected drawing')
            clear = drawings-gear-harness
            cases = {}
            for pack in (*earlier.fit.PACKS,'both'):
                def survivors(edge):
                    return {i for i in clear if tables[pack,edge][i]==60}
                now = survivors('base')
                before = reference.setdefault(pack,now)
                threshold = earlier.fit.joint([tables[pack,'base'][i] for i in clear]) if clear else None
                cases[pack] = dict(allClear=len(now),lostAt60=len(clear-now),
                                   minimumKg=threshold,forward=len(survivors('forward')),
                                   rearward=len(survivors('rearward')),
                                   gained=len(now-before),lost=len(before-now))
            rows.append(dict(group=group,variant=variant,cohort=cohort,gear=len(gear&drawings),
                             harness=len(harness&drawings),overlap=len(gear&harness&drawings),
                             geometryClear=len(clear),cases=cases))
    return rows


def report(folder):
    pin = sources()
    sample,masks = pair.masks(folder)
    require(len(sample)==128,'Changed population')
    for variant in VARIANTS:
        for all_ids,a,b in zip(masks['all',variant],masks['old',variant],
                               masks['right',variant],strict=True):
            require(all_ids==a|b,'Unmatched turn comparison')
    tables = earlier.intervals(sample)
    rows = [row for cohort,start in [('original',0),('next',64)]
            for row in intersect(masks,tables,cohort,set(range(start,start+64)))]
    controls = read(earlier.OUTPUT)['rows']
    for r in rows:
        if r['group']!='control':
            continue
        variant = 'refined' if r['variant']=='baseline' else 'bow'
        old, = [c for c in controls if (c['group'],c['variant'])==(r['cohort'],variant)]
        for key in ('gear','harness','geometryClear','cases'):
            require(old[key]==r[key],'Changed control '+key)
    require(pin==sources() and len(rows)==22,'Changed or incomplete comparison')
    return dict(sources=pin,drawings=128,wearerKg=[60,120],stepMm=10,rows=rows,
                addedMass=None,physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write('\n')
