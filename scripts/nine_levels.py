"""Compare the same virtual arm sample across five static load shares."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_radii as r

b,require,d = r.b,r.require,r.replay.d
JS = 'scripts/nine_levels.js'
OUTPUT = 'project/nine-levels.json'
LEVELS = [0,25,50,75,100]
LIMIT = 10


def sources():
    pin = r.sources()
    require(b.read(r.OUTPUT)['sources']==pin,'Changed radius check')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (r.OUTPUT,JS,'scripts/nine_levels.py')}}


def box_distance(a,z,centre,mm):
    # Partition at the six box planes. On each interval the squared
    # distance is a quadratic with a constant set of active coordinates.
    a = np.array(a)-centre
    v = z-centre-a
    half = mm*.5
    cuts = sorted({0.,1.,*(float(t) for i,u in enumerate(v) if u
                  for t in ((-half[i]-a[i])/u,(half[i]-a[i])/u) if 0<t<1)})
    candidates = cuts.copy()
    for lo,hi in zip(cuts,cuts[1:]):
        mid = a+v*((lo+hi)/2)
        active = abs(mid)>half
        w = v*active
        if w@w:
            t = float(w@(np.sign(mid)*half-a)/(w@w))
            if lo<t<hi:
                candidates.append(t)
    return min((float(np.linalg.norm(np.maximum(abs(a+v*t)-half,0))),t) for t in candidates)


def stances(case,req,ends):
    shape,base,old,R,plane,boxes = case
    ref = req['route']
    trial = ref['trial']
    segments = np.array(trial['segments'])
    fixed = np.array([s for j in range(2) for s in
                     [*segments[5*j:5*j+3],*ref['low'][3*j:3*j+3],*ref['high'][2*j:2*j+2]]])
    length,centre = d.centroid(fixed,R)
    info = req['baseline']['geometry']
    require(length==info['lengthMm'] and trial['branch']==1.9,'Changed frame')
    model,delta = d.distribute(base,centre,0.,info['frameKg'])
    routes,checks = [],[]
    choice = b.read(r.replay.OUTPUT)['reports']['sameJunction']
    fraction,offset = r.replay.screen.UP[choice['high']]
    for level in LEVELS:
        q = model.balance(level/100,span=.08)
        f,_ = d.observe(base,model,delta,R,segments,ends,q,level*2)
        low,high = ref['low'][:6],ref['high'][:4]
        for j,sign in enumerate((-1,1)):
            mid = np.array(trial['via'][j])
            start = mid+fraction*(np.array(f['contacts'][j])-mid)
            via = .6*start+.4*np.array(f['contacts'][j+2])+[sign*offset,0,0]
            low.append([mid.tolist(),f['contacts'][j]])
            high.extend([[start.tolist(),via.tolist()],[via.tolist(),f['contacts'][j+2]]])
        route = dict(trial=dict(trial,f=f),low=low,high=high)
        if level==25:
            require(route==ref,'Lost reference stance')
        routes.append(dict(level=level,route=route))
        # Fixed frame only. The projection is an alternate arm clearance convention.
        transform = R.T@d.c.basis(q['lower'])@d.c.basis(q['upper']).T
        gaps = [(*box_distance(a,z,c,size),k,index)
                for k,(a,z) in enumerate(fixed@transform) for index,c,size in boxes]
        gap,t,k,index = min(gaps)
        hits = d.c.check(fixed,R,q,boxes)
        require(bool(hits)==(gap<1e-7),'Box disagreement')
        checks.append(dict(level=level,mode=q['mode'],minBoxMm=gap,fraction=t,span=k,box=index,
                           withinRadius=sum(g[0]<=LIMIT for g in gaps)))
    return routes,checks


def worker(job):
    req,checks = job
    data = json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,timeout=420,
        input=json.dumps(req,allow_nan=False,separators=(',',':')).encode()))
    print(data['shape'],data['kg'],min(c['minBoxMm'] for c in checks),
          sum(len(g['events']) for g in data['results']),flush=True)
    return dict(data,checks=checks)


def landmarks(s,links):
    return {(k['side'],k['name'],k['end']) for h in s['hits']
            if (k:=links[h['i']])['name'].endswith('Tip') and h['landmarkMm'][1] is not None}


def shared_tips(s,links):
    tips = landmarks(s,links)
    return {(side,name) for side,name,end in tips
            if end=='fixed' and (side,name,'projected') in tips}


def counts(groups,links,mode):
    samples = [{s['level']:s for s in e['seen']} for g in groups
               for e in g['events'] if e['mode']==mode and e['seen']]
    out = []
    for level in LEVELS:
        v = dict(level=level,wall=0,arm=0,tip=0,upper=0,lower=0,other=0,
                 fixed=0,projected=0,tipBoth=0,commonArm=0,commonTip=0)
        for sample in samples:
            if level not in sample:
                continue
            s = sample[level]
            if s['wall']:
                v['wall'] += 1
                continue
            hits = s['hits']
            parts = [links[h['i']] for h in hits]
            tips = landmarks(s,links)
            v['arm'] += 1
            v['tip'] += bool(tips)
            v['tipBoth'] += bool(shared_tips(s,links))
            for k,bit in [('upper',4),('lower',8),('other',48)]:
                v[k] += any(p['bit']&bit for p in parts)
            for end in ('fixed','projected'):
                v[end] += any(p['end'] in (end,'shared') for p in parts)
            if not any(x['wall'] for x in sample.values()):
                v['commonArm'] += 1
                v['commonTip'] += bool(tips)
        walls = [w for g in groups for e in g['events'] if e['mode']==mode
                 for w in e['walls'] if w['level']==level]
        require(v['wall']==sum(w['gap']<=0 for w in walls),'Lost wall event')
        v.update(offsetOnly=sum(w['offsetOnly']<=0 for w in walls),
                 angleOnly=sum(w['angleOnly']<=0 for w in walls),
                 deepestMm=max([0.]+[-w['gap'] for w in walls]),
                 aboveFive=sum(w['gap']< -5 for w in walls))
        out.append(v)
    all_clear = [s for s in samples if not any(x['wall'] for x in s.values())]
    return dict(n=sum(g['n'] for g in groups),levels=out,
                lost=len(samples)-len(all_clear),ever=len(all_clear),
                persistent=sum(len(s)==len(LEVELS) for s in all_clear),
                sameSpan=sum(bool(set.intersection(*[{h['i'] for h in v['hits']} for v in s.values()]))
                             for s in all_clear if len(s)==len(LEVELS)),
                sameTip=sum(bool(set.intersection(*[shared_tips(v,links) for v in s.values()]))
                            for s in all_clear if len(s)==len(LEVELS)))


def summary(rows,links):
    groups = r.inputs.study.GROUPS
    return {name:[counts([g for row in rows for g in row['results'] if g['label'] in labels],links,m)
                  for m in range(4)]
            for name,labels in dict(groups,combined=groups['first']+groups['second']).items()}


def report(folder):
    pin = sources()
    ref = b.read(r.OUTPUT)
    medium, = [s for s in ref['studies'] if s['mesh']==64]
    ends = np.array(d.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'])
    jobs = []
    for case,req in zip(d.prepare(),r.requests(folder),strict=True):
        shape,base = case[:2]
        control, = [x for x in medium['rows'] if (x['shape'],x['kg'])==(shape,base.kg)]
        routes,checks = stances(case,req,ends)
        jobs.append((dict(payload=req['payload'],routes=routes,limit=LIMIT,control=control),checks))
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(worker,jobs))
    totals = summary(rows,ref['links'])
    control, = [v for v in medium['values'] if v['radiusMm']==LIMIT]
    for name,group in totals.items():
        for entry,old in zip(group,control[name]['counts'],strict=True):
            v = entry['levels'][1]
            require(entry['n']==control[name]['n'] and v['wall']==old['wall'] and
                    v['arm']+v['wall']==old['union'],'Unmatched replay')
    require(len(rows)==9 and pin==sources(),'Changed inputs')
    return dict(sources=pin,links=ref['links'],radiusMm=LIMIT,rows=rows,totals=totals,
                physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
