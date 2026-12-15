"""Align named synthetic profiles across separate pose, standing and motion models."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_turn_pair as pair

cases, require, read, ROOT = pair.cases, pair.require, pair.read, pair.ROOT
OUTPUT = 'project/nine-profile-link.json'
PROFILES = 'project/rig-profiles.json'
MATRIX = 'project/nine-return-matrix.json'
SERIES = {('short',60):'row',('short',120):'row-heavy',('tall',60):'tall',('tall',120):'tall'}
PLANES = {'short':155,'middle':155,'tall':160}


def sources():
    pinned = pair.sources()
    require(pinned==read(pair.OUTPUT)['sources'],'Different pose comparison')
    studies = [MATRIX]+[f'project/nine-{name}-{kind}.json' for name in sorted(set(SERIES.values()))
                        for kind in ('motion','gap')]
    for study in studies:
        for path,digest in read(study)['sources'].items():
            require(pinned.setdefault(path,digest)==digest,'Conflicting pin '+path)
    for key in [PROFILES,'scripts/nine_profile_link.py',pair.OUTPUT,*studies]:
        pinned.setdefault(key,sha256((ROOT/key).read_bytes()).hexdigest())
    for key,digest in pinned.items():
        require(sha256((ROOT/key).read_bytes()).hexdigest()==digest,'Changed file '+key)
    return pinned


def match(record,plane,clear,minimum):
    shape,kg,dt = record['shape'],record['kg'],record['stepMs']/1000
    series = SERIES[shape,kg]
    def take(kind):
        d = read(f'project/nine-{series}-{kind}.json')
        require(d['shape']==shape and d.get('kg',kg)==kg,'Different profile')
        row, = [r for r in d['rows'] if r.get('kg',kg)==kg and r['case']=='revised' and r['dt']==dt]
        require((row['order'],row['stepMm'],row['planeMm'])==('LBD',10,plane),'Different setting')
        return d,row
    study,gap = take('gap')
    _,motion = take('motion')
    summary = motion['summary']
    require(motion['rawHash']==gap['rawHash'] and
            summary['endS']==gap['endS']==record['endS'] and summary['freeMs']==record['freeMs']
            and motion['gearKg']==record['gearKg'] and abs(record['gearKg']-30.511495584)<1e-8
            and abs(motion['body']['movingKg']-kg-record['gearKg'])<1e-8
            and (motion['body']['ratio'],motion['body']['capacityAh'])==(16,9),'Unmatched replay')
    space = gap['lowerMm']-study['radiusMm']
    hold = (summary['stage']=='complete' and record['endS']==24 and (record['minWallN'] or 0)>0
            and (record['minFloorPercent'] or 0)>0)
    return dict(record,frameGapMm=space,recording=motion['rawHash'],
                combined=clear and minimum is not None and minimum<=kg and space>0 and hold)


def report():
    pin = sources()
    shapes = [next(p for p in read(PROFILES)['profiles'] if p['id']==s) for s in PLANES]
    left,right = cases.scheduled()
    step, = [r for r in read('project/rig-poses.json')['poses'] if r['id']=='right-step']
    data = dict(tasks=shapes,turns=[step,*[r['pose'] for r in left+right]],
                layout=cases.prior.rows.geometry('LBD',10))
    raw = json.loads(subprocess.check_output(['node','-e',cases.WORKER],input=json.dumps(data,allow_nan=False),
                                            cwd=ROOT,timeout=180,text=True))
    require(all(d['plane']==PLANES[s] and d['minCos']>0 and
                all(len(d[g])==51 for g in ('28','56')) for s,d in zip(PLANES,raw,strict=True)),
            'Profile placement or sample count changed')
    events = pair.events(raw)['all','right']
    tables = cases.joint.intervals([dict(profile=p,planeMm=d['plane']) for p,d in zip(shapes,raw,strict=True)])
    profiles = []
    for i,p in enumerate(shapes):
        shape = p['id']
        plane = PLANES[shape]
        geometry = {k:sorted({label for n,j,label in group if n==i})
                    for k,group in zip(('gear','harness'),events,strict=True)}
        minimum = {pack:tables[pack,'base'][i] for pack in ('nominal','allowance','both')}
        selected = [r for r in read(MATRIX)['rows'] if r['shape']==shape and not r['diagnostic']]
        require(sorted((r['kg'],r['stepMs']) for r in selected)==
                [(kg,dt) for name,kg in SERIES if name==shape for dt in (.25,.5)],'Missing replay')
        runs = [match(r,plane,not any(geometry.values()),minimum['nominal']) for r in selected]
        profiles.append(dict(shape=shape,planeMm=plane,statureMm=p['stature'],geometry=geometry,
                             minimumKg=minimum,forwardBothKg=tables['both','forward'][i],runs=runs))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,profiles=profiles,poses=51,variant='right',order='LBD',stepMm=10,
                loadedSurfaceClearance=None,donningValidated=None,physicalFit=None,pricedDrive=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
