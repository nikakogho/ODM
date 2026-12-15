"""Attach pose-specific evidence to the existing storage overlays."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_place as place, nine_position_view as view, nine_elevation as high

read, ROOT, require = place.read, place.ROOT, place.require
BALANCE = 'project/nine-placebalance.json'
FRAME = 'project/nine-frame-store.json'
MIDDLE = 'project/nine-turn-view.json'
OUTPUT = 'project/nine-location-link.json'


def sources():
    pins = {}
    for path in (BALANCE,FRAME,MIDDLE,view.OUTPUT,place.OUTPUT,high.OUTPUT):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
        for k,v in read(path)['sources'].items():
            require(pins.setdefault(k,v)==v,'Conflicting input '+k)
    for k,v in pins.items():
        require(sha256((ROOT/k).read_bytes()).hexdigest()==v,'Stale '+k)
    pins['scripts/nine_location_link.py'] = sha256(Path(__file__).read_bytes()).hexdigest()
    return pins


def visible():
    poses = read(MIDDLE)['poses']
    require([p['id'] for p in poses]==['stand','left-turn','right-turn'],'Different selection')
    cases = place.prior.pair.cases
    groups = cases.scheduled()
    turns,indices = [],[0]
    base = 2
    for p,group in zip(poses[1:],groups,strict=True):
        i = p['scheduledIndex']
        sample = group[i]
        require((p['clip'],p['id'])==(sample['clip'],sample['group']),'Different recording')
        turns.append(sample['pose'])
        indices.append(base+i)
        base += len(group)
    # Index 18 follows standing, a step and 16 prior left-turn samples.
    turns.append(groups[0][16]['pose'])
    indices.append(18)
    profiles = {p['id']:p for p in read('project/rig-profiles.json')['profiles']}
    args = dict(tasks=[profiles[k] for k in place.prior.SHAPES],turns=turns,
                layout=cases.prior.rows.geometry('LBD',10))
    raw = json.loads(subprocess.check_output(['node','-e',place.WORKER],input=json.dumps(args,allow_nan=False),
                                              cwd=ROOT,text=True,timeout=120))
    args.update(tests=[dict(level='chest',frame='torso',variant='front-compact',
                            litres=read(place.OUTPUT)['reserveL'])])
    elevated = json.loads(subprocess.check_output(['node','-e',high.WORKER],input=json.dumps(args,allow_nan=False),
                                                  cwd=ROOT,text=True,timeout=120))
    return raw,elevated,indices,[p['id'] for p in poses]+['hand']


def report():
    pins = sources()
    raw,elevated,indices,ids = visible()
    prior = read(place.OUTPUT)
    balance = read(BALANCE)
    frame = read(FRAME)
    require(prior['reserveL']==frame['reserveL'],'Different reserve volume')
    results = {}
    for r in prior['rows']:
        shape,v = key = r['shape'],r['variant']
        def take(rows):
            item, = [s for s in rows if (s['shape'],s['variant'])==key]
            return item
        tested = take(raw)
        static = take(balance['rows'])
        require(tested['boxes']==r['boxes'] and tested['planeMm']==static['planeMm']==r['planeMm'],
                'Changed position')
        hits = []
        for j,index in enumerate(indices):
            labels = set()
            for g in ('28','56'):
                require(bool(tested[g][j])==(index in r['hitPoseIndices'][g]),'Different pose outcome')
                labels.update(tested[g][j])
            hits.append(sorted(labels))
        frames = [s for s in frame['frames'] if s['shape']==shape]
        require(sorted(s['kg'] for s in frames)==([] if shape=='middle' else [60,120]),'Unmatched frame')
        gaps = []
        for f in frames:
            item, = [x for x in f['placements'] if x['variant']==v]
            require(abs(sum(b['sizeMm'][0]*b['sizeMm'][1]*b['sizeMm'][2]*1e-6 for b in item['boxes'])
                        -prior['reserveL'])<1e-8,'Different frame volume')
            gaps.append(item['spaceMm'])
        poses = r['byMesh']['either']['poses']
        require(static['poseClear']==(poses==0),'Different clearance flag')
        results.setdefault(shape,{})[v] = dict(poses=poses,hits=hits,minimumKg=static['minimumKg'],
                                                frameMm=min(gaps) if gaps else None)
    for test in elevated:
        shape = test['shape']
        ref, = [r for r in read(high.OUTPUT)['rows'] if r['shape']==shape and r['level']=='chest'
                and r['frame']=='torso' and r['variant']=='front-compact' and r['litres']==prior['reserveL']]
        hits = []
        for j,index in enumerate(indices):
            for g in ('28','56'):
                require(bool(test[g][j])==(index in ref['hitPoseIndices'][g]),'Different raised outcome')
            hits.append(sorted(set(test['28'][j])|set(test['56'][j])))
        require(any('L hand' in k for k in hits[-1]),'Lost left hand control')
        results[shape]['raised'] = dict(poses=ref['byMesh']['either']['poses'],hits=hits,
                                        minimumKg=None,frameMm=None)
    require(len(raw)==len(prior['rows'])==15 and len(elevated)==3 and pins==sources(),'Changed comparison')
    return dict(sources=pins,poses=ids,indices=indices,litres=prior['reserveL'],results=results,
                physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
