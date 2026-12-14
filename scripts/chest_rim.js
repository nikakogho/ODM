'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {height}=require('../project/belt-joint'),rig=require('../desk/chest-rim'),b=require('../desk/rig-bands');
const gear=require('../desk/fixed'),carried=require('../desk/carried'),source=require('./shoulder_map');
const {vector}=require('./path_axis'),{scores}=require('./share_grid'),{inspect}=require('./relax_panels');
const {trace}=require('./belt_map'),{audit}=require('./rig_audit');
const keys=['original','remesh','shift','direct'];
function scenes(p,q,n,w){
  const g=m.shape(p,q),original=curve.build(p,q,w,height,n),remesh=rig.build(original,g);
  return {original,remesh,shift:rig.join(remesh,g,'shift'),direct:rig.join(remesh,g,'direct')};
}
function check(p,scene,ref,boxesRef){
  const boxes=gear.follow(boxesRef,gear.sample(scene),gear.scale(p),true);
  const body=source.targets(scene.body);
  const band=rig.chest(scene);
  const {hits,ends}=inspect(scene,boxes,body.concat(source.targets(scene.zones.filter(b.primary))));
  const chest=Object.keys(trace(band,body)).map(v=>'Chest / '+v);
  const test=audit([band],[]);
  if(test.degenerate.length)throw Error('Degenerate chest');
  if(test.self.length)chest.push('Chest / fold');
  const equipment=[];
  for(const [i,box] of boxes.entries()){
    for(const part of [...scene.body,...scene.zones.filter(b.primary),...scene.panels])
      if(carried.crosses(box,part))equipment.push('box '+(i+1)+' / '+part.name);
  }
  const crossing=hits.filter(k=>k.endsWith(' / Chest'));
  return {chest,equipment,ends,crossing,hits:hits.filter(k=>!k.endsWith(' / Chest')&&!k.includes(' / box ')),
    ...scores(vector(p,scene.panels),ref)};
}
function run(p,frames,n){
  const w=curve.reference(p,n),standing=scenes(p,m.standing(),n,w),refs={};
  for(const key of keys)refs[key]=[vector(p,standing[key].panels),gear.reference(p,standing[key])];
  return frames.map(q=>{
    const versions=q.id==='stand'?standing:scenes(p,q,n,w);
    return Object.fromEntries(keys.map(k=>[k,check(p,versions[k],...refs[k])]));
  });
}
if(require.main===module){
  const {tasks,frames,n,mode}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(t=>mode==='recorded'?
    run(profiles.find(p=>p.id===t.id),frames.slice(t.start,t.end),n):
    run(t,[m.standing(),poses.find(q=>q.id==='right-step')],n||28))));
}
module.exports={scenes,run,check,keys};
