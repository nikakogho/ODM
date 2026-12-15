'use strict';
// Check the provisional front/rear arrangement directly against each full scene.
const fs=require('node:fs'),assert=require('node:assert/strict'),around=require('./nine_around');
const trial=require('./nine_boxes'),curve=require('../desk/belt-curve'),model=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
function layout(p,extra){
  const {B,F}=around.positions(p,'flat');
  const items=B.map((v,i)=>{
    if(!['brake','power'].includes(v.key))return v;
    const [x,y,z]=F[i].centre;
    return {...v,centre:[x,y,z+extra]};
  });
  assert.deepEqual(trial.collisionPairs(items),[]);
  return items;
}
function run(p,extra){
  const groups=[0,extra].map(mm=>layout(p,mm));
  const rows=[];
  for(const n of [28,56]){
    const w=curve.reference(p,n);
    for(const q of [model.standing(),...poses]){
      const scene=trial.drawing(p,q,n,w,.5);
      rows.push({n,pose:q.id,checks:groups.map(items=>trial.check(p,q,scene,items))});
    }
  }
  return {groups,rows};
}
if(require.main===module){
  const {id,extra}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(run(profiles.find(p=>p.id===id),extra)));
}
module.exports={layout,run};
