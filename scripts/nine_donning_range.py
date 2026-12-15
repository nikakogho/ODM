"""Check the hidden drawing-specific rear plane on the 60-pose transfer cohort."""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import subprocess

from scripts import nine_holdout_joint as prior, nine_holdout_stance as stance

ROOT, read, require = prior.ROOT, prior.read, prior.require
OUTPUT = 'project/nine-donning-range.json'


def sources():
    pin = prior.sources()
    require(pin == read(prior.OUTPUT)['sources'], 'Changed holdout controls')
    for study in (stance, stance.base, stance.base.stance):
        current = study.sources()
        require(current == read(study.OUTPUT)['sources'], 'Changed standing controls')
        for key, value in current.items():
            require(pin.setdefault(key,value)==value, 'Conflicting input '+key)
    for key in (prior.OUTPUT, 'scripts/nine_donning_range.py', 'scripts/nine_chest_dip.js',
                'desk/rig-model.js', 'desk/divided-boxes.js', 'desk/carried.js'):
        pin[key] = sha256((ROOT/key).read_bytes()).hexdigest()
    return pin


# Reuse the exact pre-measurement scene of the 60-pose study, including its
# right hip and its individual plane. Change only the nine box positions.
MARKER = '   const checked=together.measure(p,q,fixed,kits);'
WORKER = prior.WORKER.split(MARKER)[0].replace(
    'const {tasks,turns,layout}', 'const {tasks,turns,layout,settings}') + r"""
   if(turns.length!==0)throw Error('Standing only');
   return settings.map(mm=>{
     const moved=boxes.place(layout,mm), hits=boxes.check(p,q,fixed,moved);
     if(moved.length!==9)throw Error('Missing equipment');
     return {mm,clear:!hits.body.length&&!hits.harness.length};
   });
  });
 }
 return out;
}
process.stdout.write(JSON.stringify(tasks.map(run)));
"""


def span(values):
    return dict(n=len(values),minMm=min(values),maxMm=max(values),spanMm=max(values)-min(values),
                distinct=len(set(values)))


def summarize(planes,gear,floor,kept):
    settings = sorted(set(planes))
    ids = set(range(len(planes)))
    require(kept and kept<=ids and all(type(p) is int and p>0 for p in planes)
            and set(gear)==set(floor)==set(settings), 'Missing drawings or settings')
    clear,rows = {},[]
    for p in settings:
        require(gear[p]<=ids and floor[p]<=ids, 'Unknown drawing')
        g,h = kept-gear[p], kept-floor[p]
        clear[p] = kept-(g|h)
        rows.append(dict(planeMm=p,gearMiss=len(g),floorMiss=len(h),bothMiss=len(g&h),
                         clear=len(clear[p])))
    require(all(i in clear[planes[i]] for i in kept),'Original settings failed')
    best = max(settings,key=lambda p:len(clear[p]))
    # Only the observed plane grid. A drawing may keep either setting that
    # passes both checks, but it must use the same one for all static loads.
    cover = next(combo for n in range(1,len(settings)+1) for combo in combinations(settings,n)
                 if set().union(*(clear[p] for p in combo))==kept)
    return dict(all=span(planes),matched=span([planes[i] for i in kept]),fixed=rows,
                best=dict(settings=[best],clear=len(clear[best])),
                cover=dict(settings=list(cover),clear=len(kept)))


def equipment(sample,layout,planes):
    require(prior.WORKER.count(MARKER)==1,'Changed scene worker')
    inputs = dict(tasks=[r['profile'] for r in sample],turns=[],layout=layout,
                  settings=sorted(set(planes)))
    out = json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,text=True,
                     input=json.dumps(inputs,allow_nan=False),timeout=180))
    settings = sorted(set(planes))
    clear = {p:set() for p in settings}
    for i,(row,p) in enumerate(zip(out,planes,strict=True)):
        require(row['plane']==p and row['minCos']>0,'Changed standing plane or panel')
        flags = []
        for mesh in ('28','56'):
            checks, = row[mesh]
            require([v['mm'] for v in checks]==settings and
                    all(type(v['clear']) is bool for v in checks),'Wrong equipment grid')
            flags.append({v['mm'] for v in checks if v['clear']})
        for q in set.intersection(*flags):
            clear[q].add(i)
        require(i in clear[p],'Lost standing equipment control')
    return clear


def floors(sample,planes,scores):
    base = stance.base
    ref = read(base.OUTPUT)
    checked,frames = base.stance.controls()
    groups = [[base.reframe(f,s,ref['oldDepthMm'],ref['newDepthMm']) for f in fs]
              for s,fs in zip(ref['storedKg'],frames,strict=True)]
    require(len(checked)==len(groups)==4 and all(len(g)==9 for g in groups),'Wrong load cases')
    out = {}
    for p in sorted(set(planes)):
        changed = [dict(r,planeMm=p) for r in sample]
        values = base.evaluate(changed,groups)
        require(all(v==scores[i] for i,v in enumerate(values) if p==planes[i]),
                'Lost original static controls')
        out[p] = {i for i,v in enumerate(values) if v[0]==60}
    return out


def report(folder,ten,paired):
    pin = sources()
    archive = read(prior.OUTPUT)
    inputs,sample,storage,scores,_ = prior.prepare(ten,paired)
    geometry,checks = prior.classifications(folder,inputs,sample)
    baseline = prior.combine(geometry,storage,scores)
    require(all(archive[k]==v for k,v in {**baseline,**checks}.items())
            and archive['baseline']['gear']==0 and prior.HASH==archive['workerHash'],
            'Changed matched cohort')
    kept = {i for i in geometry&storage['trimmed'] if scores['trimmed'][i][0]==60}
    require(len(kept)==archive['rows'][1]['joint60']==99,'Changed matched set')
    planes = [r['planeMm'] for r in sample]
    gear = equipment(sample,inputs[0][1]['layout'],planes)
    floor = floors(sample,planes,scores['trimmed'])
    result = summarize(planes,gear,floor,kept)
    require(pin==sources(),'Changed comparison')
    return dict(sources=pin,wearerKg=archive['wearerKg'],gearKg=archive['gearKg'],**result,
                scope='Original trimmed passes only. Two standing meshes and four static load '
                      'cases on nine templates. Changed settings omit other poses and storage checks.',
                newFullPass=None,physicalFit=None,adjustmentVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('folder','ten','paired','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    data = report(args.folder,args.ten,args.paired)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
