"""Check if omitted tube caps, full containment or static planes change the storage screen."""
import argparse
from hashlib import sha256
import json
from math import cos, sin, prod
from pathlib import Path
import subprocess

from scripts import nine_reserve as reserve, nine_tall as tall

ROOT, read, require = reserve.ROOT, reserve.read, reserve.require
OUTPUT = 'project/nine-space-audit.json'
WORKER = r"""
const m=require('./desk/rig-model'),c=require('./desk/carried'),p=require('./scripts/nine_place');
const {profiles,poses}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
function cap(part,n){
 const a=part.positions.slice(0,3*n),b=part.positions.slice(-3*n),indices=[];
 if(part.positions.length%(3*n)||part.indices.length!==6*(part.positions.length/3-n))
   throw Error('Unexpected tube topology');
 for(const j of [0,n])for(let i=1;i<n-1;i++)indices.push(j,j+i,j+i+1);
 return {positions:[...a,...b],indices};
}
function range(a){
 return [0,1,2].map(k=>{
  const s=a.filter((_,i)=>i%3===k);
  return [Math.min(...s),Math.max(...s)];
 });
}
function run(profile){
 const origin=m.shape(profile,m.standing()).spine.o,mm=profile.stature/640;
 const models=p.variants.map(variant=>{
  const volumes=p.boxes(profile,variant);
  return {variant,volumes,boxes:volumes.map(v=>{
   const corners=Array.from({length:8},(_,i)=>c.world(v,v.half.map((x,j)=>i&(1<<j)?x:-x)));
   const bounds=range(corners.flat());
   const local=bounds.map(([a,b],k)=>[(a-origin[k])*mm,(b-origin[k])*mm]);
   return {bounds,local};
  }),checks:[]};
 });
 const reach=[];
 for(const n of [28,56]){
  const byPose=[];
  const results=models.map(()=>({mesh:n,poses:0,parts:0,bodyHits:0,legHits:0,
                                   extraCapHits:0,possibleContainment:0}));
  for(const q of [m.standing(),...poses]){
   const shape=m.shape(profile,q),body=m.figure(shape,n,.5,true).body;
   if(m.len(m.sub(shape.spine.o,origin))>1e-9)throw Error('Moving joint origin');
   const parts=body.map(v=>({v,end:cap(v,n),box:range(v.positions)}));
   byPose.push(parts.map(({v,box})=>[v.name,(box[2][1]-origin[2])*mm]));
   models.forEach(({volumes,boxes},k)=>{
    const result=results[k];
    let hit=false,leg=false,extra=false,possible=false;
    volumes.forEach((block,i)=>{
     for(const {v,end,box} of parts){
      result.parts++;
      if(c.crosses(block,v)){
       hit=true;
       if(/thigh|shin|foot/.test(v.name))leg=true;
      } else if(c.crosses(block,end))extra=true;
      else if(box.every(([a,b],j)=>a<=boxes[i].bounds[j][0]+1e-7 &&
                     b>=boxes[i].bounds[j][1]-1e-7))possible=true;
     }
    });
    result.poses++;
    result.bodyHits+=Number(hit);
    result.legHits+=Number(leg);
    result.extraCapHits+=Number(!hit&&extra);
    result.possibleContainment+=Number(!hit&&!extra&&possible);
   });
  }
  models.forEach((r,k)=>r.checks.push(results[k]));
  reach.push({mesh:n,byPose});
 }
 return {shape:profile.id,reach,rows:models.map(r=>({shape:profile.id,variant:r.variant,
         checks:r.checks,boundsMm:r.boxes.map(b=>b.local)}))};
}
process.stdout.write(JSON.stringify(profiles.map(run)));
"""


def sources():
    pins = reserve.sources()
    require(read(reserve.OUTPUT)['sources']==pins,'Changed reserve')
    for k,v in tall.sources().items():
        require(pins.setdefault(k,v)==v,'Inconsistent input '+k)
    for k in ('scripts/nine_space_audit.py','scripts/nine_place.js',reserve.OUTPUT,'project/nine-place.json'):
        pins[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pins


def clearances(model,q,bounds):
    # Standing drawing axes coincide with the world axes at model.flat.
    # Rotate forward about the lower segment's x axis, relative to the joint.
    a = q['lower']
    y,z = model.lower
    joint_y = 1000*(q['y']+y*cos(a)-z*sin(a))
    joint_z = 1000*(q['z']+y*sin(a)+z*cos(a))
    b = a-model.flat
    corners = [(u,v) for _,ys,zs in bounds for u in ys for v in zs]
    wall = 1000*model.wall-joint_z-max(u*sin(b)+v*cos(b) for u,v in corners)
    floor = joint_y+min(u*cos(b)-v*sin(b) for u,v in corners)
    return wall,floor


def report():
    pin = sources()
    profiles = read('project/rig-profiles.json')['profiles']
    left,right = reserve.pair.cases.scheduled()
    step, = [p for p in read('project/rig-poses.json')['poses'] if p['id']=='right-step']
    inputs = dict(profiles=[p for p in profiles if p['id'] in reserve.SHAPES],
                  poses=[step,*[p['pose'] for p in left+right]])
    audit = json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,
                      input=json.dumps(inputs),text=True,timeout=90))
    reach = {d['shape']:d['reach'] for d in audit}
    rows = [r for d in audit for r in d['rows']]
    require(len(rows)==15 and all(c['poses']==51 for r in rows for c in r['checks']),
            'Missing drawings or poses')
    controls = read('project/nine-place.json')
    for r in rows:
        ref, = [v for v in controls['rows'] if (v['shape'],v['variant'])==(r['shape'],r['variant'])]
        require(all(ref['byMesh'][str(c['mesh'])]['body']==c['bodyHits'] for c in r['checks']),
                'Changed open body check')
        litres = sum(prod(b-a for a,b in box) for box in r['boundsMm'])/1e6
        require(abs(litres-controls['reserveL'])<1e-9,'Different volume or orientation')
        r['planes'] = []
    standing = []
    for kg in (60,120):
        for shape in ('short','tall'):
            if shape=='tall':
                setup = tall.prepare(kg)
            else:
                setup = (tall.model.motion if kg==60 else tall.model).prepare('revised')
            cfg,model,_,_ = setup
            drive = tall.model.drive
            start,_ = drive.standing(model,cfg,cfg['drive']['tail_tension_n'])
            path = list(drive.slip.solve(model,.3,200))
            require(len(path)==201 and model.wall==cfg['geometry']['wall_plane_z_m']
                    and abs(start['lower']-model.flat)<1e-10,'Changed reference poses')
            # Separate counterfactual: place the 51 drawing poses at the
            # *initial* joint without projecting a turn into moving states.
            depth,_ = clearances(model,start,[[[0.,0.]]*3])
            for sample in reach[shape]:
                maxima = [max(z for _,z in body) for body in sample['byPose']]
                names = {k for body in sample['byPose'] for k,z in body if z>depth}
                past = {i for i,z in enumerate(maxima) if z>depth}
                front = {}
                for ref in controls['rows']:
                    if ref['shape']==shape and ref['variant'].startswith('front-'):
                        hits = set(ref['hitPoseIndices'][str(sample['mesh'])])
                        front[ref['variant']] = dict(total=len(hits),within=len(hits-past),
                                                    past=len(hits&past))
                standing.append(dict(shape=shape,kg=kg,mesh=sample['mesh'],
                    wallFromJointMm=depth,standingGapMm=depth-maxima[0],maxReachMm=max(maxima),
                    posesPastWall=len(past),pastIndices=sorted(past),parts=sorted(names),
                    frontConflicts=front))
            for r in rows:
                if r['shape']!=shape:
                    continue
                values = [clearances(model,q,r['boundsMm']) for q in [start,*path]]
                r['planes'].append(dict(kg=kg,poses=len(values),minWallMm=min(v[0] for v in values),
                                        minFloorMm=min(v[1] for v in values)))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,volumeL=read(reserve.OUTPUT)['reserveL'],rows=rows,standing=standing,
                loadedMotion=None,continuousClearance=None,physicalFit=None)


if __name__=='__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--output',type=Path,required=True)
    path = args.parse_args().output
    result = report()
    with path.open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,allow_nan=False,indent=2)
        out.write('\n')
