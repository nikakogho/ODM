'use strict';
// Replay the common sample mask before selecting the two endpoint layouts.
const fs=require('node:fs'),assert=require('node:assert/strict');
const {profiles}=require('../project/rig-profiles');
const g=require('./guided_fit'),{prepare}=require('./nine_branch'),{arms}=require('./nine_ends');

function run({shape,mesh,radius,trials,groups}){
  const profile=profiles.find(x=>x.id===shape),model=g.shape(profile,mesh);
  const chosen=[trials[0],trials.at(-1)];
  assert.deepEqual(chosen.map(t=>t.branch),[0,1.9]);
  const check=chosen.map(t=>prepare(t,radius));
  const selected=groups.map(({label,times,poses})=>{
    let eligible=0;
    const blocked=[];
    for(const [i,pose] of poses.entries()){
      const items=arms(model,profile,pose);
      if(trials.some(({f})=>g.inspect(items,f,[],[0,0,0],f.upper,g.init())&64))continue;
      eligible++;
      const hits=check.map(test=>test(items));
      assert.ok(hits.every(Boolean));
      if(hits.some(x=>x.any))blocked.push({index:times[i],pose,hits});
    }
    return {label,eligible,blocked};
  });
  return {shape,mesh,radius,chosen,selected};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={run};
