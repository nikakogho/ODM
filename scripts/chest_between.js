'use strict';
const fs=require('node:fs');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const {crossingFaces}=require('./rig_audit');
const {profiles}=require('../project/rig-profiles');

function hits(p,q,n=28){
  const g=m.shape(p,q),raw=m.figure(g,n);
  const chest=raw.zones.find(v=>v.name==='Chest');
  const candidates={...raw,zones:[chest],panels:[]};
  const arms=raw.body.filter(v=>v.name.endsWith(' arm'));
  const row={};
  for(const [key,taper] of [['tapered',true],['dip','dip'],['trim','trim']]){
    const part=b.deform(candidates,g,taper).zones[0];
    row[key]=crossingFaces(part,arms).length>0;
  }
  return row;
}

function compare(p,q){
  const base=hits(p,q);
  if(base.dip||base.trim){
    const medium=hits(p,q,56),fine=hits(p,q,84);
    for(const key of ['dip','trim'])base[key+'Persistent']=base[key]&&medium[key]&&fine[key];
  }
  return base;
}
if(require.main===module){
  const frames=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(profiles.map(p=>frames.map(q=>compare(p,q)))));
}
module.exports={hits,compare};
