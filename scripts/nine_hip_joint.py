"""Intersect the revised right hip masks with fixed-setting standing checks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_hip_cell as hip, nine_donning as fit

read, require, ROOT = hip.read, hip.require, hip.ROOT
OUTPUT = 'project/nine-hip-joint.json'
miss = hip.pilot.ref


def sources():
    pin = {}
    for study in (fit,hip):
        inputs = study.sources()
        require(inputs==read(study.OUTPUT)['sources'],'Changed study '+study.OUTPUT)
        for key,value in inputs.items():
            require(pin.setdefault(key,value)==value,'Conflicting input '+key)
    return {**pin, **{k:sha256((ROOT/k).read_bytes()).hexdigest()
                      for k in (fit.OUTPUT,hip.OUTPUT,'scripts/nine_hip_joint.py')}}


def shapes(folder,cache):
    sample = fit.prior.sample()
    if cache:
        saved = read(cache)
        require(saved['sampleHash']==sha256(json.dumps(sample).encode()).hexdigest()
                and saved['pins']==read(fit.prior.OUTPUT)['sources'],'Changed population')
        raw = saved['raw']
    else:
        raw = fit.replay(sample,[fit.rows.geometry('LBD',s) for s in fit.prior.STEPS])
    # Reuse the verified body screen while replaying the hip aggregation. Its
    # combine function independently verifies the complete old flag digest.
    combine = hip.combine
    events = {}
    def capture(hits,source):
        events.update(hits)
        return combine(hits,source)
    with patch.object(hip,'combine',capture),patch.object(fit,'replay',return_value=raw):
        report = hip.report(folder,cache)
    require(json.loads(json.dumps(report))==read(hip.OUTPUT),'Changed panel comparison')
    gear,harness = fit.prior.masks(raw,'combined')
    baseline = miss.flags(raw,'28')|miss.flags(raw,'56')
    require({(i,j) for i,j,_ in baseline}==harness,'Different body conflicts')
    rest = {i for i,j,label in baseline if label!=miss.HIP}
    masks = dict(baseline={i for i,j in harness})
    for name,shift in [('refined',0),('bow',.5)]:
        masks[name] = rest | {i for n in hip.pilot.GRIDS for i,j in events[shift,n]}
    for r,item in zip(sample,raw,strict=True):
        r['planeMm'] = item['plane']
    return sample,{i for i,j in gear[10]},masks


def intervals(sample):
    frames,_ = fit.rows.stance.templates()
    gap = fit.edge.contrast()[1]
    layout = fit.rows.geometry('LBD',10)
    tables = {}
    for pack,original in frames.items():
        moved = fit.rows.moved(original,fit.rows.shift(layout,pack))
        require(len(moved)==9,'Missing frame')
        for edge,offset in [('base',0.),('forward',gap),('rearward',-gap)]:
            tables[pack,edge] = [fit.joint([fit.bounds(f,item['profile']['stature'],
                                    item['planeMm'],offset) for f in moved]) for item in sample]
    for edge in ('base','forward','rearward'):
        tables['both',edge] = [fit.joint(list(pair)) for pair in
                               zip(*(tables[p,edge] for p in fit.PACKS),strict=True)]
    return tables


def report(folder,cache=None):
    pin = sources()
    sample,gear,masks = shapes(folder,cache)
    require(len(sample)==128,'Changed population')
    tables = intervals(sample)
    rows = []
    for group,start in [('original',0),('next',64)]:
        drawings = set(range(start,start+64))
        old = read(fit.OUTPUT)[group]['fixed10']
        for variant,harness in masks.items():
            clear = drawings-gear-harness
            cases = {}
            for pack in (*fit.PACKS,'both'):
                def passed(ids,edge='base'):
                    return {i for i in ids if tables[pack,edge][i]==60}
                now = passed(clear)
                before = passed(drawings-gear-masks['refined'])
                result = dict(allClear=len(now),lostAt60=len(clear-now),
                              gained=len(now-before),lost=len(before-now),
                              minimumKg=fit.joint([tables[pack,'base'][i] for i in clear]),
                              forward=len(passed(clear,'forward')),rearward=len(passed(clear,'rearward')))
                if variant=='baseline':
                    control = old['cases'][pack]
                    require(all(result[k]==control[k] for k in ('allClear','minimumKg','lostAt60'))
                            and all(result[k]==control[k]['allClear'] for k in ('forward','rearward'))
                            and len(clear)==old['geometryClear'],'Failed fixed-setting control')
                cases[pack] = result
            rows.append(dict(group=group,variant=variant,harness=len(drawings&harness),
                             gear=len(drawings&gear),geometryClear=len(clear),cases=cases))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,rows=rows,drawings=128,wearerKg=[60,120],stepMm=10,
                physicalFit=None,loadedMotion=None,addedMass=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--cache',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report(args.folder,args.cache)
    with args.output.open('x',encoding='utf8',newline='\n') as out:
        json.dump(data,out,allow_nan=False,indent=2)
        out.write('\n')
