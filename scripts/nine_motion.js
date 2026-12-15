'use strict';
// Both box arrangements move with the torso. No pose-dependent equipment adjustment.
const fs=require('node:fs'),assert=require('node:assert/strict'),trial=require('./nine_boxes');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {standing}=require('../desk/thigh-choice'),curve=require('../desk/belt-curve');
const old=require('./pack_frames'),saved=require('../project/nine-boxes');
const modes=['flat','stack'];
function prepare(p,n){
  const plane=trial.setting(p),w=curve.reference(p,n);
  assert.equal(plane,saved.planesMm[p.id]);
  const boxes=modes.map(k=>{
    const items=trial.layout(k);
    assert.deepEqual(items,saved.layouts[k].items);
    return trial.place(items,plane);
  });
  return (q,drop)=>{
    const scene=trial.drawing(p,q,n,w,drop);
    return boxes.map(items=>trial.check(p,q,scene,items));
  };
}
function controls(p,n,frames){
  const inspect=prepare(p,n),q=poses.find(v=>v.id==='left-turn');
  const expected={body:[],harness:p.id==='heavy'?[[1,'Waist']]:[]};
  for(const drop of [.25,.5])assert.deepEqual(inspect(q,drop),[expected,expected]);
  return old.run(p,frames,n).map(v=>({pivot:v.pivot[2],trunk:v.trunk[2]}));
}
function run(p,n,frames,paired){
  const inspect=prepare(p,n),drop=standing(p).change ? .5 : .25;
  return frames.map(q=>{
    const result=inspect(q,.5);
    if(paired&&drop!==.5)assert.deepEqual(result,inspect(q,drop));
    return result;
  });
}
if(require.main===module){
  const {id,n,frames,history,paired}=JSON.parse(fs.readFileSync(0,'utf8'));
  const p=profiles.find(v=>v.id===id);
  process.stdout.write(JSON.stringify(history?controls(p,n,frames):run(p,n,frames,paired)));
}
module.exports={prepare,controls,run};
