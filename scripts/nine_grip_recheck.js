'use strict';
// Hold the reconstructed hands fixed while varying only the left elbow.
const fs=require('node:fs'),assert=require('node:assert/strict');
const {profiles}=require('../project/rig-profiles'),{shape}=require('./guided_fit');
const {prepare}=require('./nine_branch'),{arms}=require('./nine_ends');
const {turned,inspect}=require('./nine_grip_cases'),{swivel}=require('./nine_elbow');
const hand=require('../desk/hand');

function run({chosen,radius,rows}){
  const profile=profiles.find(x=>x.id==='short'),model=shape(profile,64);
  const check=prepare(chosen[0],radius);
  function angle(items){
    const code=inspect(items,check);
    if(code<0)return {code,deg:null};
    if(!code)return {code,deg:0};
    if(code&1)return {code,deg:null};
    const left=items.filter(x=>x.p.name[0]==='L'),right=items.filter(x=>x.p.name[0]==='R');
    for(let i=1;i<=180;i++)for(const a of i===180?[180]:[i,-i]){
      const moved=swivel(left,profile.stature/640,a,true);
      if(check([...moved,...right])?.any===false)return {code,deg:a};
    }
    return {code,deg:null};
  }
  return rows.map(({index,fore,pose,rays})=>{
    const mid=hand.centered(pose,fore),base=arms(model,profile,mid);
    return {index,midpoint:angle(base),both:angle(turned(profile,mid,base,rays))};
  });
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={run};
