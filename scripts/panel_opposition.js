'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {plans}=require('../desk/panel-opposition'),{reference}=require('../desk/panel-lengths');
const {vector,panels}=require('./path_axis'),{scores}=require('./share_grid');
function score(p,rest,base,posed){
  const actual=vector(p,posed),v=plans(rest,posed);
  const results={fixed:scores(actual,base)};
  const cache=new Map([['0,0',results.fixed]]);
  for(const [name,delta] of Object.entries(v)){
    const transfers=[delta['L front'],delta['R front']],key=transfers.join();
    if(!cache.has(key))cache.set(key,scores(actual,vector(p,reference(rest,delta))));
    results[name]={...cache.get(key),active:transfers.filter(x=>Math.abs(x)>1e-10).length};
  }
  return results;
}
function run(p,actions,n=28){
  const w=curve.reference(p,n),read=q=>panels(p,q,w,n),rest=read(m.standing()),base=vector(p,rest);
  return actions.map(q=>score(p,rest,base,read(q)));
}
function cases(p,frames,n){
  const actions=frames.flatMap(r=>['shoulders','chest','adjusted'].map(k=>r[2][k]));
  const rows=run(p,actions,n);
  return frames.map((_,i)=>({shoulders:rows[3*i],chest:rows[3*i+1],adjusted:rows[3*i+2]}));
}
if(require.main===module){
  const {method,tasks,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  const evaluate=p=>method==='recorded'?cases(profiles.find(v=>v.id===p),frames,28):{
    survey:run(p,poses),turn:{28:cases(p,frames,28)[0],56:cases(p,frames,56)[0]}};
  process.stdout.write(JSON.stringify(tasks.map(evaluate)));
}
module.exports={score,run,cases};
