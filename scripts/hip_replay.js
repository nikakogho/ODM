'use strict';
// Alter only the recorded upper-leg directions. Keep hip locations in the drawing fixed.
const fs=require('node:fs'),m=require('../desk/rig-model'),{inspect}=require('../desk/leg-audit');
const {profiles}=require('../project/rig-profiles');
const heights={original:0,lower:.25,lowest:.5};
function check(p,q,n){
  const g=m.shape(p,q);
  const result={};
  for(const [name,drop] of Object.entries(heights)){
    const {thighs,bands,left,right}=inspect(m.figure(g,n,drop,true));
    const body=!!(left.length||right.length);
    const any=body||bands;
    result[name]={thighs,bands,body,any,alone:any&&!thighs,
      pelvis:left.includes('Pelvis')||right.includes('Pelvis'),
      otherLeg:left.includes('R thigh')||right.includes('L thigh'),
      left:!!left.length,right:!!right.length};
  }
  return result;
}
function run(frames){
  return frames.flatMap(poses=>profiles.map(p=>Object.fromEntries([28,56].map(n=>[n,
    Object.fromEntries(Object.entries(poses).map(([k,q])=>[k,check(p,q,n)]))]))));
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={check,run};
