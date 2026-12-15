"""Compare fixed local panel bows, followed by paired checks on the other poses."""
import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

from scripts import nine_hip_cell_cases as pilot, nine_hip_cell_remaining as extra

ROOT, read, require = pilot.ROOT, pilot.read, pilot.require
OUTPUT = 'project/nine-hip-cell.json'


def sources():
    path = 'scripts/nine_hip_cell.py'
    return {**extra.sources(),path:sha256((ROOT/path).read_bytes()).hexdigest()}


def comparison(raw, poses, shifts):
    require(len(raw)==128 and shifts[0]==0, 'Incomplete comparison')
    observations = []
    for i,record in enumerate(raw):
        for source in ('28','56'):
            for pose,row in zip(poses,record[source],strict=True):
                require(len(row)==len(shifts),'Missing bow')
                for item in row:
                    require(len(item['thigh'])==4 and all(type(v)==int and v>=0 for v in item['thigh']),
                            'Missing face counts')
                    require(all(isfinite(item[k]) for k in ('minCos','maxEdge','areaChange'))
                            and item['minCos']>0,'Invalid mesh change')
                observations.append((i,pose,source,row))
    def conflicts(k):
        return {(i,pose,s,label) for i,pose,s,row in observations for label in row[k]['conflicts']}
    def mask(k):
        return {(i,pose,n) for i,pose,s,row in observations for n,hits in
                zip(pilot.GRIDS,row[k]['thigh'],strict=True) if hits}
    base,control = conflicts(0),mask(0)
    rows = []
    for k,shift in enumerate(shifts):
        rest,changed = conflicts(k),mask(k)
        grids = []
        for pose in poses:
            for n in pilot.GRIDS:
                def identify(events):
                    return {i for i,p,g in events if p==pose and g==n}
                old,new = identify(control),identify(changed)
                grids.append(dict(grid=n,pose=pose,before=len(old),after=len(new),
                                  added=len(new-old),removed=len(old-new),
                                  original=sum(i<64 for i in new),next=sum(i>=64 for i in new)))
        values = [row[k] for i,p,s,row in observations]
        rows.append(dict(shift=shift,minCos=min(v['minCos'] for v in values),
                         maxEdge=max(v['maxEdge'] for v in values),
                         maxAreaChange=max(v['areaChange'] for v in values),
                         conflicts=dict(base=len(base),after=len(rest),
                                        added=len(rest-base),removed=len(base-rest)),grids=grids))
    return rows


def combine(events,cache):
    """Replace just this named pair in the existing mesh union."""
    sample = pilot.ref.prior.sample()
    if cache:
        saved = json.loads(cache.read_bytes())
        require(saved['sampleHash']==sha256(json.dumps(sample).encode()).hexdigest()
                and saved['pins']==read(pilot.ref.prior.OUTPUT)['sources'],'Unmatched sample')
        raw = saved['raw']
    else:
        raw = pilot.ref.d.replay(sample,[pilot.ref.d.rows.geometry('LBD',s) for s in pilot.ref.prior.STEPS])
    require(sha256(json.dumps(raw,sort_keys=True,separators=(',',':')).encode()).hexdigest()
            ==pilot.ref.RAW,'Different flags')
    baseline = pilot.ref.flags(raw,'28')|pilot.ref.flags(raw,'56')
    prior = {(i,j) for i,j,label in baseline if label==pilot.ref.HIP}
    rest = {i for i,j,label in baseline if label!=pilot.ref.HIP}
    require(prior==events[0,56]|events[0,28],'Lost right hip controls')
    out = []
    for grids in (pilot.GRIDS[:2],pilot.GRIDS):
        def missed(shift):
            return rest | {i for n in grids for i,j in events[shift,n]}
        old,new = missed(0),missed(.5)
        out.append(dict(grids=grids,before=len(old),after=len(new),recovered=len(old-new),
                        added=len(new-old),original=sum(i<64 for i in new),next=sum(i>=64 for i in new)))
    return out


def report(folder,cache=None):
    pin = sources()
    events = {(s,g):set() for s in extra.SHIFTS for g in pilot.GRIDS}
    def analyze(module,filename):
        blob = (folder/filename).read_bytes()
        data = json.loads(blob)
        require(data['sources']==module.sources(),'Unmatched run')
        for i,record in enumerate(data['rows']):
            for source in ('28','56'):
                for j,variants in zip(module.POSES,record[source],strict=True):
                    for s in extra.SHIFTS:
                        for n,hits in zip(pilot.GRIDS,variants[module.SHIFTS.index(s)]['thigh'],strict=True):
                            if hits:
                                events[s,n].add((i,j))
        return comparison(data['rows'],module.POSES,module.SHIFTS),sha256(blob).hexdigest()
    rows,first = analyze(pilot,'raw.json')
    remaining,second = analyze(extra,'remaining.json')
    prior = read(pilot.ref.OUTPUT)
    for check in [*rows[0]['grids'],*remaining[0]['grids']]:
        if check['pose']==26:
            control, = [r for r in prior['hipProbe'] if r['grid']==check['grid']]
            require(check['before']==control['drawings'] and all(
                    check[k]==control[k] for k in ('original','next')),'Lost terminal pose')
        elif check['grid'] in (28,56):
            require(check['before']==0,'Lost original hip control')
    combined = combine(events,cache)
    require(sorted((*pilot.POSES,*extra.POSES))==list(range(27)) and pin==sources(),'Changed coverage')
    require(all(not r['conflicts']['after'] for r in rows+remaining if r['shift'] in extra.SHIFTS),
            'Recheck other pairs before replacing masks')
    return dict(sources=pin,drawings=128,poses=pilot.POSES,rows=rows,otherPoses=extra.POSES,
                remaining=remaining,probeHash=first,remainingHash=second,
                scope='Only the right hip panel changes. Each thigh count unions the two panel sources. '
                      'Other conflicts refer to the changed panel against both original meshes, '
                      'including self and fixed LBD +10 gear. Distances use drawing coordinates.',
                harnessMisses=combined,materialResponse=None,physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--cache',type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report(args.folder,args.cache)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
