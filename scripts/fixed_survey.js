'use strict';

// Retain only conflict flags from each drawing. Dimensions stay off disk.
const fs=require('node:fs');
const model=require('../desk/rig-model');
const bands=require('../desk/rig-bands');
const carried=require('../desk/carried');
const {poses}=require('../project/rig-poses.json');
const {profiles}=require('../project/rig-profiles.json');
const middle=profiles.find(p=>p.id==='middle');
const steps=poses.filter(q=>q.id==='right-step');
if(middle.stature!==1728||steps.length!==1)throw Error('Changed reference profile or pose');
const layouts=['pelvis','trunk','sides'];

function flags(scene,g,layout,size){
  const blocks=carried.inspect(scene,g,layout,size,10);
  if(blocks.length!==2)throw Error('Expected two blocks');
  const body=blocks.some(r=>r.body.length>0);
  const harness=blocks.some(r=>r.harness.length>0);
  return {body,harness,any:body||harness};
}

function evaluate(p,q,ref){
  const g=model.shape(p,q);
  const scene=bands.shoulders(bands.simulate(p,q,{},ref),g,-1);
  if(scene.panels.length!==6)throw Error('Unexpected panel count');
  return Object.fromEntries(layouts.map(layout=>[layout,{
    scaled:flags(scene,g,layout,1), fixed:flags(scene,g,layout,1728/p.stature)
  }]));
}

function pair(p){
  if(!Object.values(p).every(v=>Number.isFinite(v)&&v>0))throw Error('Invalid input dimension');
  const ref=bands.reference(p);
  return {standing:evaluate(p,model.standing(),ref),rightStep:evaluate(p,steps[0],ref)};
}

if(require.main===module){
  const cases=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(cases.map(pair)));
}
module.exports={pair};
