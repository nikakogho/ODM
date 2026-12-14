'use strict';
const fs=require('node:fs'),{compare}=require('./leg_drop'),{assess}=require('./thigh_choice');
const {standing}=require('../desk/thigh-choice'),hand=require('../desk/hand');
const {profiles}=require('../project/rig-profiles');
function recover(frames){
  // Repeat the full historical comparison, including the original wrist and mesh controls.
  return profiles.flatMap(p=>compare(p,frames).flatMap((r,index)=>r.recheck?
    [{build:p.id,index,checks:r.recheck}]:[]));
}
function run(p,frames){
  return Object.fromEntries([28,56].map(n=>[n,Object.fromEntries(['original','midpoint'].map(mode=>{
    const poses=frames.map(({pose,arms},i)=>({...modePose(pose,arms,mode),id:String(i)}));
    const before=assess(p,n,.25,poses),after=assess(p,n,.5,poses);
    return [mode,poses.map(q=>[before[q.id],after[q.id]])];
  }))]));
}
function modePose(pose,arms,mode){
  return mode==='midpoint'?hand.centered(pose,arms):pose;
}
if(require.main===module){
  const {method,frames,tasks}=JSON.parse(fs.readFileSync(0,'utf8'));
  const result=method==='recover'?recover(frames):method==='select'?tasks.map(p=>standing(p)):
    tasks.map(p=>run(p,frames));
  process.stdout.write(JSON.stringify(result));
}
module.exports={recover,run,modePose};
