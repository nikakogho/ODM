'use strict';
// Four reconstructions of each arm pair. Preserve wall exclusions for each layout.
const fs=require('node:fs'),assert=require('node:assert/strict');
const {profiles}=require('../project/rig-profiles');
const m=require('../desk/rig-model'),hand=require('../desk/hand');
const {shape}=require('./guided_fit'),{frames}=require('./reach_paths');
const {arms}=require('./nine_ends'),{prepare}=require('./nine_branch');
const axis=(v,M)=>M.map(a=>m.dot(v,a));
const same=(a,b)=>assert.ok(m.len(m.sub(a,b))<1e-7);

function turned(profile,pose,base,rays){
  const body=m.shape(profile,pose),u=body.spine,T=[u.x,u.y,u.z],axes=frames(body,rays);
  const scale=profile.stature/640;
  return base.map(item=>{
    if(!hand.distal(item.p))return item;
    const f=axes[item.p.name],o=axis(m.mul(m.sub(f.o,u.o),scale),T);
    const M=[f.x,f.y,f.z].map(v=>axis(v,T));
    same(m.mul(M[1],-1),axis(rays[item.p.name[0]],T));
    const wrist=(x,A)=>m.add(x,m.mul(A[1],-104*scale));
    same(wrist(item.o,item.axes),wrist(o,M));
    return {p:item.p,o,axes:M};
  });
}

function inspect(items,check){
  const hit=check(items);
  if(!hit)return -1;
  if(!hit.any)return 0;
  const fingers=check(items.filter(x=>hand.distal(x.p)));
  const limbs=check(items.filter(x=>!hand.distal(x.p)));
  assert.ok(fingers.any||limbs.any);
  return (fingers.any?1:0)|(limbs.any?2:0)|(hit.high?4:0)|(hit.low?8:0)|
         (hit.back?16:0)|(hit.line?32:0)|(hit.projected?64:0)|(hit.fixed?128:0);
}

function run({shape:id,trials,groups,radius}){
  const profile=profiles.find(x=>x.id===id),model=shape(profile,64);
  const checks=trials.map(t=>prepare(t,radius));
  return groups.map(({label,rows})=>{
    const data=rows.map(({pose,fore,rays,index,flag})=>{
      const mid=hand.centered(pose,fore);
      const original=arms(model,profile,pose),centered=arms(model,profile,mid);
      const variants=[original,turned(profile,pose,original,rays),centered,turned(profile,mid,centered,rays)];
      const hits=variants.map(items=>checks.map(check=>inspect(items,check)));
      return {index,flag,hits};
    });
    return {label,data};
  });
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={turned,inspect,run};
