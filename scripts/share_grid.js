'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const {poses}=require('../project/rig-poses'),{profiles}=require('../project/rig-profiles');
const {panels,vector}=require('./path_axis'),{offsets,reference}=require('../desk/panel-lengths');
const variants={fixed:null,sides:['sides',1],diagonal:['diagonal',1],partial:['diagonal',.5]};
function scores(observed,target){
  const result={};
  for(const k of ['path','edge']){
    let upper=0,lower=0;
    const size=k==='path'?5:140;
    for(let i=0;i<observed[k].length;i++){
      const d=100*Math.abs(observed[k][i]/target[k][i]-1);
      if(Math.floor(i/size)%3===2)lower=Math.max(lower,d);
      else upper=Math.max(upper,d);
    }
    result[k]=upper;
    result[k+'All']=Math.max(lower,upper);
  }
  return result;
}
function evaluate(p,rest,base,moving){
  const actual=vector(p,moving),result={fixed:scores(actual,base)};
  for(const key of ['sides','diagonal']){
    const delta=offsets(rest,moving,key);
    for(const [id,method] of Object.entries(variants)){
      if(method?.[0]!==key)continue;
      result[id]=scores(actual,vector(p,reference(rest,delta,method[1])));
    }
  }
  return result;
}
function run(p,actions,n=28){
  const w=curve.reference(p,n),read=q=>panels(p,q,w,n),rest=read(m.standing()),base=vector(p,rest);
  if(rest.map(v=>v.name).join()!=='L front,L back,L hip,R front,R back,R hip')throw Error('Panel order changed');
  return actions.map(q=>evaluate(p,rest,base,read(q)));
}
if(require.main===module){
  const {method,tasks,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(task=>method==='survey'?run(task,poses):
    run(profiles.find(p=>p.id===task),frames.map(r=>r[2].shoulders)))));
}
module.exports={variants,scores,evaluate,run};
