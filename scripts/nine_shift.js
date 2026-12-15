'use strict';
// Translate a whole arrangement in the torso frame. Freeze the standing plane per shape.
const fs=require('node:fs'),assert=require('node:assert/strict');
const trial=require('./nine_boxes'),curve=require('../desk/belt-curve'),m=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const saved=require('../project/nine-boxes');
const modes=['flat','stack'];
function moved(key,plane,{up,back}){
  assert.ok([up,back,plane].every(Number.isFinite));
  const items=trial.layout(key);
  assert.deepEqual(items,saved.layouts[key].items);
  const result=trial.place(items,plane+back);
  for(const item of result)item.centre[1]+=up;
  assert.deepEqual(trial.collisionPairs(result),[]);
  return result;
}
function run({id,n,frames,shifts,reference}){
  const p=profiles.find(v=>v.id===id),plane=trial.setting(p),w=curve.reference(p,n);
  assert.equal(plane,saved.planesMm[id]);
  const variants=shifts.map(s=>modes.map(key=>moved(key,plane,s)));
  const actions=reference?[m.standing(),...poses,...frames]:frames;
  return actions.map(q=>{
    const scene=trial.drawing(p,q,n,w,.5);
    return variants.map(layouts=>layouts.map(items=>trial.check(p,q,scene,items)));
  });
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={moved,run};
