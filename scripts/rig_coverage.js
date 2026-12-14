'use strict';

// Receives dimension-only records on stdin. No record data are written to disk.
const fs=require('node:fs');
const model=require('../desk/rig-model');
const bands=require('../desk/rig-bands');
const {score}=require('./rig_bands');
const {poses}=require('../project/rig-poses.json');
const right=poses.filter(p=>p.id==='right-step');
if(right.length!==1)throw Error('Expected one right-step pose');
const standing=model.standing();
const rightStep=right[0];

function measure(p,q,ref){
  const scene=bands.simulate(p,q,{},ref);
  const adjusted=bands.shoulders(scene,model.shape(p,q),-1);
  if(adjusted.scores.length!==6||adjusted.panels.length!==6)throw Error('Unexpected panel count');
  const result=score(adjusted);  // Full inspect, including band folds and opposite thigh bands.
  if(![result.growth,result.shortening,result.drift].every(Number.isFinite))
    throw Error('Invalid panel metric');
  return result;
}

function pair(p){
  if(!Object.values(p).every(value=>Number.isFinite(value)&&value>0))
    throw Error('Expected positive dimensions only');
  const ref=bands.reference(p);
  return {standing:measure(p,standing,ref),rightStep:measure(p,rightStep,ref)};
}

if(require.main===module){
  const cases=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(cases.map(pair)));
}
module.exports={pair};
