'use strict';
// Full-scene replay and direct surface attribution for the newly flagged cases.
const fs=require('node:fs'),{profiles}=require('../project/rig-profiles');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),h=require('../desk/hand');
const {score}=require('./rig_bands'),{audit}=require('./rig_audit');
function detail(profile,pose,resolution){
  const g=m.shape(profile,pose),scene=b.shoulders(b.simulate(profile,pose,{resolution}),g,-1);
  const result=score(scene);
  const surfaces=[...scene.panels,...scene.zones.filter(b.primary)].filter(x=>result.hits.includes(x.name));
  const crossings=[];
  for(const item of surfaces){
    for(const target of scene.body){
      if(audit([item],[target]).body.length)crossings.push([item.name,target.name]);
    }
  }
  return {any:result.flags.any,crossings,other:Object.entries(result.flags)
    .filter(([k,v])=>v&&!['body','band','any'].includes(k)).map(([k])=>k)};
}
function compare(row){
  const {build,pose,arms}=row,p=profiles.find(q=>q.id===build);
  const mid=h.centered(pose,arms);
  return Object.fromEntries([28,56,84].map(n=>[n,{
    original:detail(p,pose,n),midpoint:detail(p,mid,n)
  }]));
}
if(require.main===module){
  const rows=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(rows.map(compare)));
}
module.exports={compare,detail};
