"""A single forbidden interior point bounds every axis-aligned subbox."""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import subprocess

from scripts import nine_offset_guard as guard, nine_offset_space as space

ROOT,read,require = guard.ROOT,guard.read,guard.require
OUTPUT = 'project/nine-offset-cut.json'
FRAMES = [1292,1312,1313,1314,1315,1318,1319]
# Retain the original intersection test. Recover the individual intersected
# triangles in coordinates relative to the left box centre, in drawing mm.
WORKER = guard.WORKER.replace('r.events.push([i,side,v.name]);',r"""{
  const triangles=[];
  for(let t=0;t<v.indices.length;t+=3){
    const points=v.indices.slice(t,t+3).map(j=>carried.local(b,position(v,j)));
    if(carried.enters(points,b.half))
      triangles.push({triangle:t/3,verticesMm:points.map(x=>m.mul(x,mm))});
  }
  if(!triangles.length)throw Error('No intersected triangle');
  r.events.push({i,side,part:v.name,triangles});
}""")


def sources():
    pins = {}
    for study in (guard,space):
        src = study.sources()
        require(read(study.OUTPUT)['sources']==src,'Changed upstream report')
        for k,v in src.items():
            require(pins.setdefault(k,v)==v,'Conflicting pins')
        pins[study.OUTPUT] = sha256((ROOT/study.OUTPUT).read_bytes()).hexdigest()
    pins['scripts/nine_offset_cut.py'] = sha256((ROOT/'scripts/nine_offset_cut.py').read_bytes()).hexdigest()
    return pins


def clip(vertices,dims,loss):
    """Return barycentric polygon vertices inside the fractional inset."""
    polygon = [[float(i==j) for j in range(3)] for i in range(3)]
    for axis,edge in enumerate(dims):
        for sign in (-1,1):
            def gap(weights):
                return edge*(.5-loss)-sign*sum(w*v[axis] for w,v in zip(weights,vertices,strict=True))
            out = []
            a = polygon[-1]
            da = gap(a)
            for b in polygon:
                db = gap(b)
                if (da<0)!=(db<0):
                    out.append([p+(q-p)*da/(da-db) for p,q in zip(a,b,strict=True)])
                if db>=0:
                    out.append(b)
                a,da = b,db
            if not out:
                return []
            polygon = out
    return polygon


def point_bound(triangle,dims,ml):
    vertices = triangle['verticesMm']
    lo,hi = 0.,.5
    for _ in range(24):
        mid = (lo+hi)/2
        if clip(vertices,dims,mid):
            lo = mid
        else:
            hi = mid
    poly = clip(vertices,dims,lo)
    require(poly,'Missing polygon')
    # Bisection only selects a witness. Recheck a rational convex combination
    # of the archived triangle vertices. Round the loss down, never up.
    scale = 10**9
    parts = [int(scale*sum(pt[i] for pt in poly)/len(poly)) for i in (0,1)]
    parts.append(scale-sum(parts))
    require(min(parts)>=0,'Nonconvex witness')
    weights = [Fraction(k,scale) for k in parts]
    point = [sum(w*Fraction(v[j]) for w,v in zip(weights,vertices,strict=True)) for j in range(3)]
    depth = min(Fraction(1,2)-abs(x)/Fraction(d) for x,d in zip(point,dims,strict=True))
    loss = int(depth*10**7)/10**7
    return dict(**triangle,weights=[float(w) for w in weights],pointMm=[float(v) for v in point],
                lossFraction=loss,upperMl=ml*(1-loss))


def report():
    pin = sources()
    old = read(guard.OUTPUT)
    inventory = read(space.OUTPUT)
    dims,ml = inventory['representativeMm'],inventory['representativeMl']
    require(ml==950 and abs(prod(dims)/1000-ml)<1e-9 and len(old['pair'])==2,'Different volume')
    require(all([2*x for x in v['halfMm']]==dims for v in old['pair']),'Different dimensions')
    selected = [r for r in guard.prior.records() if r['clip']=='01_02' and r['frame'] in FRAMES]
    require([r['frame'] for r in selected]==FRAMES,'Missing recorded frames')
    args = guard.inputs(selected)
    require(args['tests']['pair']==old['pair'],'Changed comparison boxes')
    args['tasks'] = [p for p in args['tasks'] if p['id']=='tall']
    replay, = json.loads(subprocess.check_output(['node','-e',WORKER],input=json.dumps(args,allow_nan=False),
                                                 text=True,cwd=ROOT,timeout=40))
    previous, = [s for s in old['rows'] if s['shape']=='tall']
    require(replay['shape']=='tall' and [r['mesh'] for r in replay['rows']]==[28,56],'Missing drawing')
    rows = []
    for row,ref in zip(replay['rows'],previous['rows'],strict=True):
        mapped = [dict(clip='01_02',frame=FRAMES[e['i']],side='LR'[e['side']],target=e['part'])
                  for e in row['events']]
        require(row['mesh']==ref['mesh'] and mapped==ref['events'] and mapped==[
            dict(clip='01_02',frame=i,side='L',target='L thigh band') for i in FRAMES],'Changed contacts')
        events = []
        for hit,d in zip(row['events'],ref['shrinkMm'],strict=True):
            point = max((point_bound(t,dims,ml) for t in hit['triangles']),key=lambda p:p['lossFraction'])
            require(point['lossFraction']>0 and point['lossFraction']+1e-6>=d/max(dims),'Missing depth')
            events.append(dict(frame=FRAMES[hit['i']],**point))
        best = min(events,key=lambda p:p['upperMl'])
        rows.append(dict(mesh=row['mesh'],frame=best['frame'],upperMl=best['upperMl'],events=events))
    # Keep the more permissive ceiling so that either mesh independently suffices.
    left = max(r['upperMl'] for r in rows)
    comparisons = [dict(basis=r['basis'],**{k+'Ml':r[k+'Ml'] for k in ('sampled','lighter','covered')},
                         **{k+'RoomMl':left-r[k+'Ml'] for k in ('sampled','lighter','covered')})
                   for r in inventory['rows']]
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,dimsMm=dims,originalMl=ml,rows=rows,leftUpperMl=left,
                rightUpperMl=ml,totalUpperMl=left+ml,comparisons=comparisons,clip='01_02',
                scope='One axis-aligned subbox inside each original volume. The upper bounds ignore all '
                      'other contacts and allow the entire right box. A positive difference is inconclusive.',
                actualPacking=None,continuousClearance=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
