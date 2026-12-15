"""Match previously tested pelvis-fixed storage drawings to the line mass proxy."""
import argparse
from hashlib import sha256
import json
from math import cos, dist, prod, sin
from pathlib import Path
import subprocess

from scripts.nine_inventory_runs import ROOT, read, require

OUTPUT = 'project/nine-lower-match.json'
PLACE,FOLLOW,ELEVATION,MOMENTS = ['project/nine-'+k+'.json' for k in
                                  ('place','follow','elevation','stock-moments')]


def sources():
    files = [PLACE,FOLLOW,ELEVATION,MOMENTS,'project/posture-path.json','project/rig-profiles.json',
             'project/nine-reserve.json','scripts/nine_inventory_runs.py','scripts/nine_lower_match.py',
             'scripts/nine_follow.js','scripts/nine_place.js','desk/rig-model.js','desk/carried.js',
             'scripts/sole_mesh.js','scripts/foot_response.py','scripts/nine_stock_moments.py']
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}


def drawings():
    # The 15 L comparison stores poses but no boxes. Recreate only its static
    # drawing from the original transform, alongside the existing controls.
    js = """
    const m=require('./desk/rig-model'),f=require('./scripts/nine_follow');
    const ps=require('./project/rig-profiles.json').profiles, q=m.standing();
    console.log(JSON.stringify(Object.fromEntries(ps.filter(p=>
      ['short','middle','tall'].includes(p.id)).map(p=>[p.id,{
      h:p.stature,origin:m.shape(p,q).spine.o,
      large:Object.fromEntries(['front-compact','front-wide'].map(v=>
       [v,f.boxes(p,v,15,q,'pelvis')]))}]))));
    """
    return json.loads(subprocess.check_output(['node','-e',js],cwd=ROOT))


def boxes(shape,d):
    old = read(PLACE)
    entries = [(r,'original',old['reserveL'],r['boxes']) for r in old['rows'] if r['shape']==shape]
    for r in read(ELEVATION)['rows']:
        if r['shape']==shape and r['frame']=='pelvis':
            if r['level']=='original':
                pair, = [t for t in entries if t[0]['variant']==r['variant'] and t[1]=='original']
                require(pair[3]==[r['standingBox']],'Different height control')
            else:
                entries.append((r,r['level'],r['litres'],[r['standingBox']]))
    for r in read(FOLLOW)['rows']:
        if r['shape']==shape and r['frame']=='pelvis' and r['litres']==15:
            entries.append((r,'original',15,d['large'][r['variant']]))
    require(len(entries)==15,'Changed storage grid')
    scale = d['h']/640
    for r,level,litres,parts in entries:
        centres,low = [],[]
        volumes = []
        for p in parts:
            y,z = [(p['center'][j]-d['origin'][j])*scale for j in (1,2)]
            centres.append((y,z))
            low.append(y-scale*sum(abs(a[1])*b for a,b in zip(p['axes'],p['half'],strict=True)))
            volumes.append(prod(2*v*scale for v in p['half'])/1e6)
        require(len(set(centres))==1 and abs(sum(volumes)-litres)<1e-9,'Different nominal box')
        yield dict(variant=r['variant'],level=level,litres=litres,centreMm=centres[0],
                   lowestMm=min(low),hits=r['byMesh']['either']['poses'])


def report():
    pin = sources()
    cases = {s:list(boxes(s,d)) for s,d in drawings().items()}
    archive = read(MOMENTS)
    rows = []
    for entry in read('project/posture-path.json')['cases']:
        shape,m = entry['profile'],entry['model']
        y,z = m['lower']
        a = m['flat']
        pre = [-1000*(y*cos(a)-z*sin(a)),-1000*(y*sin(a)+z*cos(a))]
        matched = [r for r in archive['rows'] if (r['shape'],r['kg'])==(shape,m['kg'])]
        for r in matched:
            before,after = r['original'],r['lighter']
            for j,v in enumerate((y,z),1):
                removed = before['lowerKg']*before['lowerCentre'][j]-after['lowerKg']*after['lowerCentre'][j]
                require(abs(removed-archive['removedKg']*v)<1e-9,'Changed removed mass centre')
        details = [dict(c,deltaMm=[v-p for v,p in zip(c['centreMm'],pre,strict=True)],
                        distanceMm=dist(c['centreMm'],pre)) for c in cases[shape]]
        rows.append(dict(shape=shape,kg=m['kg'],preMm=pre,cases=details,recordings=len(matched),
                         minVerticalGapMm=min(c['lowestMm'] for c in details)-pre[0]))
    require(len(rows)==9 and sum(r['recordings'] for r in rows)==10 and pin==sources(),
            'Changed frame or motion set')
    return dict(sources=pin,rows=rows,physicalFit=None,loadedMotion=None,
                scope='Joint-relative standing height and forward depth in mm. '
                      'Only prior pelvis-fixed line-volume controls. Wearer masses share pose counts.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
