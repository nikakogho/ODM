'use strict';
// Lower bound on intersections with the filled cylinder proxy, using an inscribed square.
const fs=require('node:fs'),assert=require('node:assert/strict'),front=require('./nine_front');
const trial=require('./nine_boxes'),curve=require('../desk/belt-curve');
const {profiles}=require('../project/rig-profiles');
function inner(items){
  const result=items.map(v=>{
    if(v.key!=='brake')return v;
    assert.deepEqual(v.mm,[150,150,54.9]);
    const side=v.mm[0]/Math.SQRT2;
    return {...v,mm:[side,side,v.mm[2]]};
  });
  assert.deepEqual(result.filter(v=>v.key==='brake').map(v=>v.index),[7,8]);
  return result;
}
function run({id,n,frames}){
  const p=profiles.find(v=>v.id===id),w=curve.reference(p,n);
  const base=front.layout(p,0),small=inner(base);
  return frames.map(q=>{
    const scene=trial.drawing(p,q,n,w,.5);
    return [base,small].map(items=>trial.check(p,q,scene,items));
  });
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={inner,run};
