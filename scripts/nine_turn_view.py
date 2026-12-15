"""Export three static views of the synthetic middle profile for the dashboard."""
import argparse
from hashlib import sha256
import json
from math import atan2
from pathlib import Path
import subprocess

from scripts import nine_turn_pair_cases as pair

ROOT, read, require = pair.ROOT, pair.read, pair.require
OUTPUT = 'project/nine-turn-view.json'
PROFILES = 'project/rig-profiles.json'

# Share the actual panel deformation and drawing imports with the paired study.
WORKER = pair.WORKER.split('function run(p){')[0] + r"""
const cargo=require('./desk/divided-boxes'), carried=require('./desk/carried');
const panels=require('./desk/rig-panels'), render=require('./desk/fit-render');
const [p]=tasks, grid=28, planeMm=boxes.setting(p)+10, kits=boxes.place(layout,planeMm);
const w=curve.reference(p,grid), ref=belt.reference(p,grid);
const palette={body:'#adbcca',harness:'#21476a',hip:'#eb722d',gear:'#248783'};
function check(test,message){if(!test)throw Error(message)}
check(p.id==='middle'&&kits.length===9&&!boxes.collisionPairs(kits).length,'Wrong layout');

// Six flat faces in the same torso coordinate system as the box checks.
function envelope(box){
 const {index,half}=box, item=kits[index], positions=[], indices=[];
 check(half.every((v,i)=>Math.abs(v*2*p.stature/640-item.mm[i])<1e-7),'Changed box scale');
 for(let axis=0;axis<3;axis++)for(const sign of [-1,1]){
   const offset=positions.length/3;
   for(const v of [-1,1])for(const u of [-1,1]){
     const point=[];
     point[axis]=sign;
     point[(axis+1)%3]=u;
     point[(axis+2)%3]=v*sign;
     positions.push(...carried.world(box,point.map((x,i)=>x*half[i])));
   }
   indices.push(...[0,1,2,2,1,3].map(i=>offset+i));
 }
 return {name:item.key+' '+index,group:'Equipment',positions,indices};
}
const round=v=>Math.round(v*1000)/1000;
function exportMesh(mesh){
 const {name,indices}=mesh,positions=mesh.positions.map(round),normals=mesh.normals.map(round);
 const group=mesh.group==='Body'?'body':mesh.group==='Equipment'?'gear':
             name==='R hip'?'hip':'harness';
 check(positions.length===normals.length&&positions.length%3===0&&indices.length%3===0&&
       indices.every(v=>Number.isInteger(v)&&v>=0&&3*v<positions.length),'Invalid mesh '+name);
 for(let j=0;j<positions.length;j+=3){
   const [x,y,z]=positions.slice(j,j+3);
   check(Math.hypot(x,z)<263.01&&Math.abs(y-162)<326.01,'Bounds '+name);
   check(Math.abs(Math.hypot(...normals.slice(j,j+3))-1)<.001,'Invalid normal '+name);
 }
 for(let j=0;j<indices.length;j+=3){
   const [a,b,c]=indices.slice(j,j+3).map(v=>positions.slice(v*3,v*3+3));
   check(m.len(m.cross(m.sub(b,a),m.sub(c,a)))>1e-8,'Collapsed triangle '+name);
 }
 return {name,group,color:palette[group],positions,normals,indices};
}
function pose({q,...record}){
 const g=m.shape(p,q);
 const scene=chest.change(boxes.drawing(p,q,grid,w,.5),g,10.5).scene;
 const {after:s,error}=together.variants(scene,g,ref);
 check(error<1e-8,'Mismatched joins');
 const changed=s.panels.map(part=>part.name==='R hip'?compare(part,.5).next:part);
 check(changed.filter((v,i)=>v!==s.panels[i]).length===1&&
       find(changed,'L hip')===find(s.panels,'L hip'),'Expected only the right hip change');
 const gear=cargo.boxes(p,q,kits).map(envelope);
 const zones=[...s.zones.filter(bands.primary),...gear];
 const meshes=panels.view({...s,panels:changed,zones,scores:[]}).map(exportMesh);
 check(meshes.filter(v=>v.group==='gear').length===9,'Lost boxes');
 check(meshes.filter(v=>v.color===palette.hip).length===2&&
       meshes.every(v=>(v.color===palette.hip)===(v.name==='R hip')),'Wrong highlight');
 for(const yaw of [0,Math.PI/2,Math.PI]){
   const pixels=render.draw(meshes,240,300,yaw,0);
   check(pixels.filter((v,i)=>i%4===3&&v===255).length>2000,'Missing silhouette');
 }
 return {...record,meshes};
}
const poses=[{id:'stand',label:'Standing',q:m.standing()},...turns].map(pose);
process.stdout.write(JSON.stringify({profile:p.id,grid,planeMm,palette,poses}));
"""


def sources():
    pin = pair.sources()
    for name in (PROFILES,'scripts/nine_turn_view.py','desk/rig-panels.js','desk/fit-render.js',
                 'desk/carried.js','desk/divided-boxes.js'):
        digest = sha256((ROOT/name).read_bytes()).hexdigest()
        require(pin.setdefault(name,digest)==digest,'Changed input '+name)
    return pin


def report():
    pin = sources()
    profile, = [p for p in read(PROFILES)['profiles'] if p['id']=='middle']
    turns = []
    for side,group in zip(('left','right'),pair.scheduled(),strict=True):
        def yaw(row):
            x,_,z = row['pose']['torsoRight']
            return atan2(z,x)
        index,record = max(enumerate(group),key=lambda item:abs(yaw(item[1])))
        require(record['scheduled'] and record['group']==side+'-turn','Unscheduled pose')
        turns.append(dict(id=record['group'],label=side.title()+' turn',q=record['pose'],
                          clip=record['clip'],scheduledIndex=index))
    inputs = dict(tasks=[profile],turns=turns,layout=pair.prior.rows.geometry('LBD',10))
    data = json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,timeout=60,
                       input=json.dumps(inputs,allow_nan=False),text=True))
    require(pin==sources(),'Changed view inputs')
    return dict(sources=pin,order='LBD',stepMm=10,**data,
                scope='Static synthetic middle drawing with only the right hip panel curved. Each turn '
                      'uses the scheduled pose with largest absolute horizontal torso rotation '
                      'in that direction. Indices start at zero within each direction. '
                      'Centred display coordinates only. No inference of fit or strength.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
